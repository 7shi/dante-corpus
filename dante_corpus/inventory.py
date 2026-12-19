"""Read-only reconstruction measurements for the Dante redesign inventory."""

import argparse
import json
from collections import Counter, defaultdict

from . import api, case, dep, morph, np, skel
from .skel.derive import derive_unit


def _analysis(row: morph.MorphRow) -> tuple[str, ...]:
    return (row.lemma, row.pos, row.gender, row.number, row.person, row.tense, row.mood)


def _lexicon():
    """Freeze the dictionary before evaluating either held-out canticle."""
    forms = defaultdict(set)
    tokens = 0
    for number in api.cantos("inferno"):
        for rows in morph.load_morph("inferno", number).values():
            for row in rows:
                forms[row.word].add(_analysis(row))
                tokens += 1
    return tokens, {word: next(iter(values)) for word, values in forms.items() if len(values) == 1}


def _predicates(rows, unit):
    result = defaultdict(list)
    for line in unit:
        for row in rows.get(line, ()):
            if row.token:
                result[line, row.token].append((row.word, row.role, row.arg_line, row.arg_token))
    return result


def _difference(stored, derived):
    """Compare payloads in order, then classify the multiset difference by role."""
    if stored == derived:
        return "equal"
    if not stored:
        return "derived_only"
    if not derived:
        return "stored_only"
    left, right = Counter(stored), Counter(derived)
    if left == right:
        return "order_only"
    removed = [r[1] for r in (left - right).elements()]
    added = [r[1] for r in (right - left).elements()]
    if removed == ["subj"]:
        if not added:
            return "extra_stored_subject"
        if added == ["subj"]:
            return "subject_replaced"
        if added == [""]:
            return "subject_vs_empty_role"
    return "other_content"


def _mentions(spans):
    return Counter((s.start, s.end, s.head, s.text) for s in spans if s.text.startswith("+"))


def _score_forms(rows, address, lexicon, scores, differences):
    scores["tokens"] += len(rows)
    for token, row in enumerate(rows, 1):
        proposal = lexicon.get(row.word)
        if proposal is None:
            continue
        actual = _analysis(row)
        scores["proposed"] += 1
        scores["lemma_pos_equal"] += proposal[:2] == actual[:2]
        scores["all_equal"] += proposal == actual
        if differences is not None and actual != proposal:
            differences.append(dict(layer="morph", at=address + (token,),
                                    word=row.word, stored=actual, proposed=proposal))


def _compare_cases(rows, stored, address, cases, differences):
    no = address[-1]
    positions = [r.token for r in stored]
    targets = [r.token for r in case.targets(no, rows)]
    cases.update(stored=len(positions), generated=len(targets))
    if positions != targets:
        cases["differing_lines"] += 1
        if differences is not None:
            differences.append(dict(layer="case", at=address, stored=positions,
                                    generated=targets))


def _compare_clitics(line, rows, stored, address, clitics, differences):
    no = line.no
    saved = _mentions(stored)
    generated = _mentions(np.clitic_mentions(no, list(line.tokens), list(rows)))
    clitics.update(stored=saved.total(), generated=generated.total())
    if saved != generated:
        extra, missing = saved - generated, generated - saved
        clitics.update(differing_lines=1, extra=extra.total(), missing=missing.total())
        if differences is not None:
            differences.append(dict(layer="np", at=address, extra=sorted(extra.elements()),
                                    missing=sorted(missing.elements())))


def _compare_skeleton(name, number, lines, d, m, c, s, predicates, differences):
    units = dep.sentence_groups([line.no for line in lines], [line.text for line in lines],
                                dep.MAX_UNIT_LINES)
    for unit in units:
        derived = derive_unit(unit, {i: d[i] for i in unit}, {i: m[i] for i in unit},
                              {i: c[i] for i in unit if i in c})
        left, right = _predicates(s, unit), _predicates(derived, unit)
        predicates.update(units=1, stored=len(left), derived=len(right))
        for key in sorted(left.keys() | right.keys()):
            kind = _difference(left[key], right[key])
            predicates[kind] += 1
            if differences is not None and kind != "equal":
                differences.append(dict(layer="skel", at=(name, number, *key), kind=kind,
                                        stored=left[key], derived=right[key]))


def _complete_corpus():
    # A partial source checkout would silently change both training and evaluation.
    corpus = {"inferno": 34, "purgatorio": 33, "paradiso": 33}
    for name, count in corpus.items():
        if api.cantos(name) != tuple(range(1, count + 1)):
            raise ValueError(f"Expected cantos 1 through {count} for {name}")
    return corpus


def _load_canto(name, number):
    lines = api.canto(name, number).lines()
    m = morph.load_morph(name, number)
    c = case.load_case(name, number)
    spans = np.load_np(name, number)
    d = dep.load_dep(name, number)
    s = skel.load_skel(name, number)
    numbers = {line.no for line in lines}
    for layer, data in (("morph", m), ("np", spans), ("dep", d), ("skel", s)):
        if data.keys() != numbers:
            raise ValueError(f"Incomplete or unexpected {layer} lines in {name} {number}")
    if not c.keys() <= numbers:
        raise ValueError(f"Unexpected case lines in {name} {number}")
    for line in lines:
        if len(m[line.no]) != len(line.tokens):
            raise ValueError(f"Token count mismatch at {(name, number, line.no)}")
    return lines, m, c, spans, d, s


def measure(details=False):
    """Return JSON-compatible counts and optional discrepancies grouped by canto."""
    corpus = _complete_corpus()
    training_tokens, lexicon = _lexicon()
    morphology = {}
    cases = Counter(stored=0, generated=0, differing_lines=0)
    clitics = Counter(stored=0, generated=0, differing_lines=0, extra=0, missing=0)
    predicates = Counter(units=0, stored=0, derived=0, equal=0, order_only=0,
                         stored_only=0, derived_only=0, extra_stored_subject=0,
                         subject_replaced=0, subject_vs_empty_role=0, other_content=0)
    differences = [] if details else None
    report = {"inferno_tokens": training_tokens, "morphology": morphology,
              "case_positions": cases, "clitics": clitics, "skeleton": predicates}
    if details:
        report["differences"] = differences

    for name in corpus:
        scores = Counter(tokens=0, proposed=0, lemma_pos_equal=0, all_equal=0)
        if name != "inferno":
            morphology[name] = scores
        for number in api.cantos(name):
            lines, m, c, spans, d, s = _load_canto(name, number)
            for line in lines:
                no = line.no
                rows = m[no]
                address = (name, number, no)
                if name != "inferno":
                    _score_forms(rows, address, lexicon, scores, differences)
                _compare_cases(rows, c.get(no, ()), address, cases, differences)
                _compare_clitics(line, rows, spans[no], address, clitics, differences)

            _compare_skeleton(name, number, lines, d, m, c, s, predicates, differences)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true", help="Include coordinate-level differences")
    args = parser.parse_args()
    print(json.dumps(measure(args.details), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
