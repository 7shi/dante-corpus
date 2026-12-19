"""Read-only reconstruction experiments and retrospective difference classification."""

import argparse
import json
from collections import Counter, defaultdict

from . import api, case, dep, inventory, morph, np
from .skel.derive import (
    _control_subject_candidates, _coordination_head, _inherited_subject,
    _np_head_equivalent, derive_unit,
)

ZERO = (0, 0)


def _case_key(row):
    return row.word, row.lemma, row.pos


def _case_lexicon():
    readings = defaultdict(set)
    for n in api.cantos("inferno"):
        forms = morph.load_morph("inferno", n)
        for line, rows in case.load_case("inferno", n).items():
            for row in rows:
                readings[_case_key(forms[line][row.token - 1])].add(row.case)
    return readings


def _nominals(rows, edges):
    """Propose bare nominal heads and contiguous, line-local modifier spans."""
    children = defaultdict(list)
    for edge in edges:
        if edge.head_line == edge.line and edge.deprel in {
            "amod", "det", "det:poss", "nummod", "flat", "compound", "nmod"
        }:
            children[edge.head_token].append(edge.token)
    result = set()
    for token, row in enumerate(rows, 1):
        if row.pos not in {"noun", "proper noun", "pronoun", "relative pronoun"}:
            continue
        result.add((token, token, token))
        members = set()
        stack = [token]
        while stack:
            child = stack.pop()
            if child not in members:
                members.add(child)
                stack.extend(children[child])
        if max(members) - min(members) + 1 == len(members):
            result.add((min(members), max(members), token))
    return result


def _subject_evidence(pos, stored, derived, index, choices, unresolved, spans):
    """Explain subject differences with structural evidence, never inferring a unique reading."""
    old = next((r[2:] for r in stored if r[1] == "subj"), None)
    new = next((r[2:] for r in derived if r[1] == "subj"), None)
    if new == ZERO:
        return "implicit_to_explicit", []
    if new is not None:
        return ("coordination" if _inherited_subject(pos, index) else "other_replacement"), []
    if old == ZERO:
        kind = "stored_implicit"
    elif unresolved:
        kind = "unresolved_controller"
    elif old not in choices:
        if _coordination_head(old, index) in choices:
            kind = "controller_conjunct"
        elif any(_np_head_equivalent(old, candidate, spans) for candidate in choices):
            kind = "controller_np"
        else:
            kind = "outside_candidates"
    elif len(choices) == 1:
        kind = "single_candidate"
    else:
        kind = "multiple_candidates"
    return kind, sorted(choices)


def _skeleton(unit, edges, forms, cases, stored, spans, record):
    index = {(row.line, row.token): row for i in unit for row in edges[i]}
    derived = derive_unit(unit, {i: edges[i] for i in unit}, {i: forms[i] for i in unit},
                          {i: cases[i] for i in unit if i in cases})
    by_pred = defaultdict(list)
    for line in derived.values():
        for row in line:
            by_pred[row.line, row.token].append(row)
    left = inventory._predicates(stored, unit)
    right = inventory._predicates(derived, unit)
    for pos in sorted(left.keys() | right.keys()):
        a, b = left[pos], right[pos]
        kind = inventory._difference(a, b)
        # Test the singleton heuristic on every eligible derived predicate,
        # including ones with no stored subject or no stored tuple at all.
        choices, unresolved = set(), False
        if b and not any(r[1] == "subj" for r in b):
            choices, unresolved = _control_subject_candidates(pos, by_pred, index, forms)
            if len(choices) == 1 and not unresolved:
                proposal = next(iter(choices))
                subjects = [r[2:] for r in a if r[1] == "subj"]
                verdict = "matched" if subjects == [proposal] else "conflict" if subjects else "absent"
                record("singleton_trial", verdict, pos, proposed=proposal, stored=subjects)
        if kind == "equal":
            continue
        evidence = kind
        candidates = []
        if kind in {"extra_stored_subject", "subject_replaced", "subject_vs_empty_role"}:
            evidence, candidates = _subject_evidence(pos, a, b, index, choices, unresolved, spans)
        elif kind == "derived_only" and all(not r[1] for r in b):
            evidence = "omitted_empty_predicate"
        elif kind == "other_content":
            removed = list((Counter(a) - Counter(b)).elements())
            if len(removed) == 1 and not removed[0][1] and not (Counter(b) - Counter(a)):
                evidence = "redundant_empty_row"
        record("skeleton", evidence, pos, difference=kind, stored=a, derived=b,
               candidates=candidates, relation=index[pos].deprel)


def _spans(line, rows, edges, spans, record):
    no = line.no
    expected = inventory._mentions(np.clitic_mentions(no, list(line.tokens), list(rows)))
    actual = inventory._mentions(spans)
    plain = Counter((r.start, r.end, r.head) for r in spans if not r.text.startswith("+"))
    for start, end, head, text in sorted((actual - expected).elements()):
        row = rows[head - 1]
        legacy = "+" not in row.pos and text == "+" + row.lemma
        kind = "simple_host" if legacy else "other_extra"
        if legacy and plain[start, end, head]:
            kind = "simple_host_with_plain_span"
        record("clitics", kind, (no, head), text=text, part_of_speech=row.pos, word=row.word)
    for start, end, head, text in sorted((expected - actual).elements()):
        record("clitics", "missing", (no, head), text=text)

    proposed = Counter(_nominals(rows, edges))
    # Measure boundary recovery separately to expose head-only disagreements.
    stored_bounds = Counter(span[:2] for span in plain.elements())
    predicted_bounds = Counter(span[:2] for span in proposed.elements())
    for kind, bounds in (("matched", stored_bounds & predicted_bounds),
                         ("stored_only", stored_bounds - predicted_bounds),
                         ("proposed_only", predicted_bounds - stored_bounds)):
        for start, end in sorted(bounds.elements()):
            record("np_boundaries", kind, (no,), start=start, end=end)
    for span in sorted(plain.keys() | proposed.keys()):
        for i in range(max(plain[span], proposed[span])):
            if i < min(plain[span], proposed[span]):
                kind = "matched"
            elif i < plain[span]:
                kind = "stored_only"
            else:
                kind = "proposed_only"
            record("ordinary_np", kind, (no, span[2]), start=span[0], end=span[1])


def _disposition(layer, kind):
    """Conservative review routing. Each label describes a difference, never a correction."""
    if layer == "clitics" and kind.startswith("simple_host"):
        return "source_review"
    if layer == "skeleton":
        if kind in {"redundant_empty_row", "order_only"}:
            return "source_review"
        if kind in {"omitted_empty_predicate", "controller_np", "controller_conjunct"}:
            return "rule_gap"
        if kind in {"stored_implicit", "implicit_to_explicit", "coordination",
                    "multiple_candidates", "single_candidate"}:
            return "independent_decision"
    if layer == "case" and kind == "ambiguous":
        return "independent_decision"
    return "unresolved"


def measure(details=False):
    corpus = inventory._complete_corpus()
    counts = defaultdict(Counter)
    differences = []
    readings = _case_lexicon()
    _, lexicon = inventory._lexicon()

    def record(layer, kind, pos, **evidence):
        counts[layer][kind] += 1
        if details and kind != "matched":
            differences.append(dict(layer=layer, kind=kind, at=(name, number, *pos),
                                    disposition=_disposition(layer, kind), **evidence))

    for name in corpus:
        for number in api.cantos(name):
            lines, forms, cases, spans, edges, stored = inventory._load_canto(name, number)
            for line in lines:
                no = line.no
                rows = forms[no]
                _spans(line, rows, edges[no], spans[no], record)
                if name == "inferno":
                    continue
                for row in cases.get(no, ()):
                    key = _case_key(rows[row.token - 1])
                    values = readings.get(key, set())
                    if len(values) == 1:
                        kind = "matched" if row.case in values else "conflict"
                    else:
                        kind = "ambiguous" if values else "unseen"
                    record("case", kind, (no, row.token), stored=row.case, options=sorted(values))
                for token, row in enumerate(rows, 1):
                    proposal = lexicon.get(row.word)
                    if proposal is None:
                        continue
                    actual = inventory._analysis(row)
                    if actual == proposal:
                        kind = "matched"
                    elif actual[1] != proposal[1]:
                        kind = "pos"
                    elif actual[0] != proposal[0]:
                        kind = "lemma"
                    else:
                        kind = "inflection"
                    record("morph", kind, (no, token), word=row.word, stored=actual, proposed=proposal)
            for unit in dep.sentence_groups([line.no for line in lines], [line.text for line in lines],
                                            dep.MAX_UNIT_LINES):
                _skeleton(unit, edges, forms, cases, stored, spans, record)
    report = {"counts": counts}
    if details:
        report["differences"] = differences
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true", help="Include individual differences")
    print(json.dumps(measure(parser.parse_args().details), ensure_ascii=False, indent=2, sort_keys=True))
