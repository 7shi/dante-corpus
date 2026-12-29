"""Editable, in-memory views of a frozen canto. Export returns bytes only."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field, replace

from . import api, case, dep, entity, morph, np, quotes, skel
from .coref import rows as coref


@dataclass
class TokenAnalysis:
    """One aligned token. A fused form has one case row with ordered slots."""

    form: morph.MorphRow
    edge: dep.DepRow
    pronoun: case.CaseRow | None = None
    coref: tuple[coref.Row, ...] = ()       # its own rows, after those of the quote it opens

    def attach(self, relation: str, head: tuple[int, int]) -> None:
        self.edge = replace(self.edge, deprel=relation, head_line=head[0], head_token=head[1])

    def set_case(self, value: str | None) -> None:
        self.pronoun = (None if value is None else
                        case.CaseRow(self.edge.line, self.edge.token, self.form.word, value))


@dataclass
class AnalysisLine:
    source: api.Line
    tokens: tuple[TokenAnalysis, ...]
    spans: list[np.NPSpan]
    predicates: list[skel.SkelRow]
    mentions: list[entity.EntityMention] = field(default_factory=list)
    entity_checkpoint: bool = False


@dataclass(frozen=True)
class AnalysisUnit:
    """A dependency parse unit sharing its lines with the owning canto."""

    canticle: str
    number: int
    lines: tuple[AnalysisLine, ...]

    def token(self, line: int, token: int) -> TokenAnalysis:
        for item in self.lines:
            if item.source.no == line and 1 <= token <= len(item.tokens):
                return item.tokens[token - 1]
        raise KeyError((line, token))

    def derive(self) -> dict[int, list[skel.SkelRow]]:
        """Preview the mechanical skeleton without replacing accepted arguments."""
        by_line = {line.source.no: line.tokens for line in self.lines}
        return skel.derive_unit(
            list(by_line),
            {n: [t.edge for t in tokens] for n, tokens in by_line.items()},
            {n: [t.form for t in tokens] for n, tokens in by_line.items()},
            {n: [t.pronoun for t in tokens if t.pronoun] for n, tokens in by_line.items()},
        )


_HEADERS = {name: module._TSV_HEADER for name, module in (
    ("morph", morph), ("case", case), ("dep", dep), ("np", np), ("skel", skel),
    ("entity", entity),
)}
_HEADERS["coref"] = coref.FIELDS


def _tsv(values) -> str:
    cells = [str(value) for value in values]
    if any("\t" in s or "\n" in s or "\r" in s for s in cells):
        raise ValueError("TSV cells must not contain tabs or line breaks")
    return "\t".join(cells)


@dataclass(frozen=True)
class CantoAnalysis:
    source: api.Canto
    units: tuple[AnalysisUnit, ...]
    # Only short morphology rows require layout metadata.
    _widths: dict[tuple[int, int], int] = field(repr=False)

    def unit(self, line: int) -> AnalysisUnit:
        for unit in self.units:
            if unit.lines[0].source.no <= line <= unit.lines[-1].source.no:
                return unit
        raise KeyError(line)

    def mentions_at(self, line: int) -> tuple[entity.EntityMention, ...]:
        """Include mentions that start in an earlier unit, without copying ownership."""
        self.source.line(line)
        return tuple(mention for unit in self.units for item in unit.lines
                     for mention in item.mentions if mention.start_line <= line <= mention.end_line)

    @property
    def has_coref(self) -> bool:
        """Every canto has positions that need a row, so a canto without rows is not annotated yet."""
        return any(token.coref for unit in self.units for line in unit.lines for token in line.tokens)

    def coref_rows(self) -> tuple[coref.Row, ...]:
        return tuple(row for unit in self.units for line in unit.lines for token in line.tokens
                     for row in token.coref)

    def without_coref(self) -> CantoAnalysis:
        """A copy that holds the grammar and the entities alone."""
        model = deepcopy(self)
        for unit in model.units:
            for line in unit.lines:
                for token in line.tokens:
                    token.coref = ()
        return model

    def set_coref(self, coord: str, target: str | None, name: str = "") -> None:
        """Set the row of a position (`13.7`, `7.2:subj`, `speaker:5:88`), or remove it with `None`."""
        place, _ = coref.split_coord(coord)
        if place is None:
            quote = coord.partition(":")[2]
            place = next((self.source.quote_tokens(span)[0] for span, _ in quotes.walk_quotes(self.source.quotes())
                          if span.quote_id == quote), None)
            if place is None:
                raise KeyError(coord)
        token = self.unit(place[0]).token(*place)
        rows = [row for row in token.coref if row.coord != coord]
        if target is not None:
            rows.append(coref.Row(coord, token.form.word, target, name))
        token.coref = tuple(sorted(rows, key=lambda row: coref.order_key(row.coord)))

    def export(self) -> dict[str, bytes]:
        """Serialize pending edits without sorting arguments or writing the checkout."""
        output = {name: [_tsv(header)] for name, header in _HEADERS.items()}
        for unit in self.units:
            for line in unit.lines:
                no = line.source.no
                for i, token in enumerate(line.tokens, 1):
                    edge, form, pronoun = token.edge, token.form, token.pronoun
                    if (edge.line, edge.token, edge.word) != (no, i, form.word):
                        raise ValueError(f"Misaligned dependency at {no}.{i}")
                    cells = [no, *(getattr(form, key) for key in morph.COLUMNS)]
                    width = self._widths.get((no, i), len(cells))
                    if any(cells[width:]):
                        width = len(cells)
                    output["morph"].append(_tsv(cells[:width]))
                    output["dep"].append(_tsv(getattr(edge, k) for k in _HEADERS["dep"]))
                    if pronoun:
                        if (pronoun.line, pronoun.token, pronoun.word) != (no, i, form.word):
                            raise ValueError(f"Misaligned case at {no}.{i}")
                        output["case"].append(_tsv((no, i, pronoun.word, pronoun.case)))
                    for row in token.coref:
                        if coref.split_coord(row.coord)[0] not in (None, (no, i)) or row.word != form.word:
                            raise ValueError(f"Misaligned coreference at {no}.{i}")
                        output["coref"].append(_tsv(getattr(row, key) for key in coref.FIELDS))

                if not line.spans:
                    output["np"].append(_tsv((no, 0, 0, 0, "")))
                if not line.predicates:
                    output["skel"].append(_tsv((no, 0, "", "", 0, 0)))
                if line.entity_checkpoint and not line.mentions:
                    output["entity"].append(_tsv((no, 0, no, 0, "", "", "", "")))
                for name, rows in (("np", line.spans), ("skel", line.predicates),
                                   ("entity", line.mentions)):
                    header = _HEADERS[name]
                    for row in rows:
                        if getattr(row, header[0]) != no:
                            raise ValueError(f"Misaligned {name} row at line {no}")
                        output[name].append(_tsv(getattr(row, key) for key in header))
        return {name: ("\n".join(rows) + "\n").encode("utf-8") for name, rows in output.items()}


def load(canticle: str, number: int) -> CantoAnalysis:
    from .annotations import AnnotationStore
    return AnnotationStore().read(canticle, number).model
