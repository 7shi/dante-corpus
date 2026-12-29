"""Review incremental annotation updates and persist one validated canto."""

from __future__ import annotations

from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, replace
from difflib import unified_diff
from pathlib import Path

from . import _transaction, analysis, api, case, dep, entity, hashes, morph, np, skel, token_storage
from .annotations import AnnotationStore, relative_path
from ._transaction import Conflict, recover
from .skel.models import _row_sort_key

__all__ = ["Conflict", "EditSession", "Preview", "Review", "recover"]


@dataclass(frozen=True)
class Review:
    layer: str
    line: int
    token: int
    proposed: tuple


@dataclass(frozen=True)
class Preview:
    diff: str
    changed: tuple[str, ...]
    reviews: tuple[Review, ...]
    violations: tuple[str, ...]


def _group(rows, key):
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    return groups


def _merge(layer, no, accepted, pending, old, new, key, reviews):
    """Update whole groups only where the accepted and mechanical baselines agree."""
    original, current, before, after = (_group(rows, key) for rows in (accepted, pending, old, new))
    for token in sorted(before.keys() | after.keys()):
        if before[token] == after[token] or current[token] == after[token]:
            continue
        if original[token] != before[token] or current[token] != original[token]:
            reviews.append(Review(layer, no, token, tuple(after[token])))
            continue
        indices = [i for i, row in enumerate(pending) if key(row) == token]
        if indices:
            at = indices[0]
            pending[:] = [row for row in pending if key(row) != token]
        else:
            at = next((i for i, row in enumerate(pending) if key(row) > token), len(pending))
        pending[at:at] = after[token]


def _refresh(original, pending, reviews):
    before, after = original.derive(), pending.derive()
    for left, right in zip(original.lines, pending.lines, strict=True):
        no = left.source.no
        _merge("skel", no, left.predicates, right.predicates,
               sorted(before.get(no, ()), key=_row_sort_key),
               sorted(after.get(no, ()), key=_row_sort_key), lambda row: row.token, reviews)

        # Ordinary NPs and historical simple-host mentions are independently editable.
        def clitics(line):
            return np.clitic_mentions(no, list(line.source.tokens), [t.form for t in line.tokens])

        def mention_key(span):
            return span.head if span.text.startswith("+") else -1

        _merge("np", no, left.spans, right.spans, clitics(left), clitics(right), mention_key, reviews)


def _check(model, original, full, *, coref=True):
    """`coref=False` is for the stages that build the grammar, one unit at a time."""
    issues, reviews = [], []
    forms, edges, cases, spans, texts = {}, {}, {}, {}, {}
    mentions = []

    def check(layer, errors):
        issues.extend(f"{layer} {e.line} [{e.kind}] {e.detail}" for e in errors)

    for previous, unit in zip(original.units, model.units, strict=True):
        start = len(issues)
        nos = []
        for line in unit.lines:
            no, text = line.source.no, line.source.text
            nos.append(no)
            texts[no] = text
            forms[no] = [t.form for t in line.tokens]
            edges[no] = [t.edge for t in line.tokens]
            cases[no] = [t.pronoun for t in line.tokens if t.pronoun]
            spans[no] = line.spans
            mentions.extend(line.mentions)
            check("morph", morph.validate_line(no, text, forms[no]))
            check("case", case.validate_line(no, text, forms[no], cases[no]))

        def subset(data):
            return {n: data[n] for n in nos}

        sources = [texts[n] for n in nos]
        check("dep", dep.validate_unit(nos, sources, subset(edges), subset(forms)))
        # Never walk a malformed dependency graph during derivation.
        if len(issues) != start:
            continue
        if full or any(a.tokens != b.tokens for a, b in zip(previous.lines, unit.lines)):
            _refresh(previous, unit, reviews)
        for n in nos:
            check("np", np.validate_line(n, texts[n], spans[n], forms[n]))
        check("dep", dep.np_head_violations(subset(spans), subset(edges), subset(forms)))
        predicates = {line.source.no: line.predicates for line in unit.lines}
        # A zero token is reserved for the writer's empty-line sentinel.
        positions = {(row.line, row.token) for rows in predicates.values() for row in rows}
        for rows in predicates.values():
            for row in rows:
                if row.token == 0:
                    issues.append(f"skel {row.line} [sentinel] explicit zero-token row")
                target = row.arg_line, row.arg_token
                if row.role == "attr" and target in positions and row.arg_token > 0:
                    head = forms[row.line][row.token - 1] if 1 <= row.token <= len(forms[row.line]) else None
                    if (head and skel.is_verb_pos(head.pos)
                            and row.arg_token <= len(forms[row.arg_line])
                            and not skel.is_verb_pos(forms[row.arg_line][row.arg_token - 1].pos)):
                        issues.append(f"skel {row.line} [tag] duplicate nominal predicate {target}")
        check("skel", skel.validate_unit(nos, sources, predicates, subset(forms),
                                         subset(spans), subset(edges), subset(cases),
                                         skel.coref_subjects(
                                             row for line in unit.lines for token in line.tokens for row in token.coref)))
    check("entity", entity.validate_entities(list(texts), list(texts.values()), mentions, forms, edges))
    # A draft of the grammar has no coreference yet. Positions depend on every other view, so
    # they are only looked at once the rest is sound.
    if coref and not issues and (model.has_coref or original.has_coref):
        from .coref.layer import validate as coref_errors
        source = model.source
        issues.extend(f"coref {error}" for error in coref_errors(
            api.Canto(source.canticle, source.number, source.lines(), model)))
    return tuple(issues), tuple(reviews)


def validate(model: analysis.CantoAnalysis) -> tuple[str, ...]:
    """Run the full preview checks on an existing integrated canto."""
    issues, reviews = _check(model, model, True)
    return issues + tuple(map(str, reviews))


class EditSession:
    """A single-canto edit. Preview is pure and save requires the reviewed preview."""

    def __init__(self, canticle: str, number: int, *, annotation_root: Path | None = None):
        self._root = Path(annotation_root).resolve() if annotation_root is not None else None
        self._reload(canticle, number)

    def _reload(self, canticle, number):
        with _transaction._locked(canticle, number, annotation_root=self._root) as (_, journal):
            if journal.exists():
                raise Conflict(f"Unfinished save. Recover {journal} before editing")
            self._source = hashes.artifact_bytes("text", canticle, number)
            snapshot = AnnotationStore(self._root).read(canticle, number)
            self._raw = snapshot.data
            self._original = snapshot.model
            self._before = self._original.export()
            self.model = deepcopy(self._original)
            source = replace(self.model.source, _analysis=self._original)
            self.model = replace(self.model, source=source)

    def _plan(self, full):
        if any(not skel.RULES.is_enabled(rule.id) for rule in skel.RULES.all_rules()):
            raise RuntimeError("Cannot edit with disabled skeleton rules")
        candidate = deepcopy(replace(self.model, source=replace(self.model.source, _analysis=None)))
        if (candidate.source != self._original.source or
                tuple(line.source for unit in candidate.units for line in unit.lines) != self._original.source.lines()):
            raise ValueError("Source edits require token realignment")
        candidate.export()  # Check row ownership before running the linguistic checks.
        issues, reviews = _check(candidate, self._original, full)
        output = candidate.export()
        changed = tuple(layer for layer in output if output[layer] != self._before[layer])
        source = candidate.source
        data = token_storage.encode(candidate) if changed else self._raw
        filename = "annotations/" + relative_path(source.canticle, source.number).as_posix()
        diff = unified_diff(self._raw.decode().splitlines(True), data.decode().splitlines(True),
                            "a/" + filename, "b/" + filename)
        return Preview("".join(diff), changed, reviews, issues), output, data

    def preview(self, *, full=False) -> Preview:
        """Compare the proposed JSONL with the accepted snapshot. Full mode refreshes every unit."""
        return self._plan(full)[0]

    def save(self, reviewed: Preview, *, keep: tuple[Review, ...] = ()) -> None:
        """Revalidate and commit the reviewed changes. Explicitly keep any protected choices."""
        plan, output, data = self._plan(False)
        if plan != reviewed:
            raise Conflict("Pending edits changed after preview")
        if plan.violations:
            raise ValueError("\n".join(plan.violations))
        if plan.reviews != keep:
            raise Conflict("Resolve protected choices or specify the reviewed items to keep")
        source = self._original.source
        if token_storage.decode(source, data).export() != output:
            raise ValueError("JSONL does not reproduce the reviewed view changes")
        _transaction.commit(source.canticle, source.number, {"jsonl": self._raw},
                            {"jsonl": data}, self._source, annotation_root=self._root)
        if plan.changed:
            self._reload(source.canticle, source.number)
