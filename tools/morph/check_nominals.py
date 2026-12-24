"""Compare nouns, adjectives and closed-class words with `dante_corpus.declension`.

A line is a wrong annotation or a gap in the rules; a person has to say which.

    uv run tools/morph/check_nominals.py                 summary and all findings
    uv run tools/morph/check_nominals.py --only form     one kind: form, agreement, tag
    uv run tools/morph/check_nominals.py --missing       also features the form decides but the row lacks
    uv run tools/morph/check_nominals.py --gender        how much evidence each noun gender has
    uv run tools/morph/check_nominals.py --reverse       how much the form alone decides
"""

import argparse
from collections import Counter, defaultdict, namedtuple

from dante_corpus import api
from dante_corpus import dep as dep_view
from dante_corpus import skel
from dante_corpus.declension import (
    CLOSED, OPEN, Analyzer, attested_lemmas, contraction, paradigm, word_class)
from dante_corpus.inflection import normalize

Token = namedtuple("Token", "ref pos word tag lemma gender number person note")
FOREIGN = ("Latin", "FOREIGN", "Proven")
LETTER = {"inferno": "Inf.", "purgatorio": "Purg.", "paradiso": "Par."}
AGREEING = ("det", "amod")
NO_FEATURES = ("conjunction", "adverb", "preposition", "interjection")


def cantos():
    for canticle, count in (("inferno", 34), ("purgatorio", 33), ("paradiso", 33)):
        for number in range(1, count + 1):
            canto = api.canto(canticle, number)
            foreign = {(g.line, t) for g in canto.glossary().foreign() for t in range(g.start_token, g.end_token + 1)}
            rows = {}
            for (line, i), r in skel.morph_index(canto.morph()).items():
                if (line, i) in foreign or any(x in (r.note or "") for x in FOREIGN):
                    continue
                rows[line, i] = Token(f"{LETTER[canticle]} {number}:{line}.{i}", (line, i), r.word, r.pos, r.lemma,
                                      r.gender or "", r.number or "", r.person or "", r.note or "")
            yield rows, dep_view.index(canto.dep())


def readings(token):
    """What the lemma of a token allows for its form; None for a class not covered."""
    pos = word_class(token.tag)
    if token.tag == "proper noun":
        return None
    if pos in OPEN or (pos, token.lemma) in CLOSED:
        return paradigm(token.lemma, pos).get(normalize(token.word), ())
    return () if pos in ("pronoun", "article", "numeral") else None


def clash(token, reading):
    """Features present on both sides that differ."""
    return [k for k in ("gender", "number", "person")
            if getattr(token, k) and getattr(reading, k) and getattr(token, k) != getattr(reading, k)]


def check_form(token):
    found = readings(token)
    if found is None or any(not clash(token, r) for r in found):
        return None
    offered = sorted({" ".join(filter(None, r.features)) for r in found})
    return "; ".join(offered) or "no such form"


def missing(token):
    """Features every fitting reading agrees on but the row leaves empty."""
    if token.lemma in ("ci", "vi"):               # the locative has neither person nor number
        return {}
    fitting = [r for r in readings(token) or () if not clash(token, r)]
    out = {}
    for k in ("gender", "number", "person"):
        values = {getattr(r, k) for r in fitting}
        if len(values) == 1 and "" not in values and not getattr(token, k):
            out[k] = values.pop()
    return out


def shown(token):
    """(gender, number) pairs the form itself allows, whatever the row says."""
    if token.tag == "preposition+article":
        return {(g, n) for _, _, g, n, _ in contraction(token.word) if n}
    return {(r.gender, r.number) for r in readings(token) or ()}


def modifiers(rows, edges):
    """(modifier, noun, edge) for articles, adjectives and numerals that should agree with a noun."""
    for pos, edge in edges.items():
        modifier, head = rows.get(pos), rows.get((edge.head_line, edge.head_token))
        if not modifier or not head or word_class(head.tag) != "noun" or modifier.lemma == "loro":
            continue                              # the number of loro is the possessor's
        if modifier.tag == "preposition+article" or (
                edge.deprel.split(":")[0] in AGREEING
                and word_class(modifier.tag) in ("article", "adjective", "numeral")):
            yield modifier, head


def agree(a, b):
    return all(not x or not y or x == y for x, y in zip(a, b))


def check_agreement(rows, edges):
    """Modifiers whose form or row disagrees with the noun they belong to."""
    coordinated = {(e.head_line, e.head_token) for e in edges.values() if e.deprel == "conj"}
    for modifier, head in modifiers(rows, edges):
        if head.pos in coordinated and modifier.number == "pl.":
            continue                              # Confusione e paura insieme miste
        have, by_form = (head.gender, head.number), shown(modifier)
        if by_form and not any(agree(have, x) for x in by_form):
            yield modifier, head, "form"
        elif not agree(have, (modifier.gender, modifier.number)):
            yield modifier, head, "row"


def gender_evidence(rows, edges, evidence):
    """Count the genders that modifiers show by their form, so that no annotation confirms itself."""
    for modifier, head in modifiers(rows, edges):
        found = {g for g, n in shown(modifier) if agree((n,), (head.number,))}
        if len(found) == 1 and "" not in found:
            evidence[head.lemma][found.pop()] += 1


def report_gender(tokens, evidence):
    genders = defaultdict(Counter)
    for t in tokens:
        if t.tag == "noun" and t.gender:
            genders[t.lemma][t.gender] += 1
    silent = [lemma for lemma in genders if not evidence[lemma]]
    print(f"{len(genders)} nouns: {len(genders) - len(silent)} with agreeing words, {len(silent)} without "
          f"({sum(sum(genders[x].values()) for x in silent)} tokens)")
    for lemma, count in sorted(genders.items()):
        if len(count) > 1 or set(evidence[lemma]) - set(count):
            print("gender", lemma, dict(count), "evidence", dict(evidence[lemma]), sep="\t")


def report_reverse(tokens):
    """How far the form alone leads, with the lemmas of the corpus."""
    analyzer = Analyzer(attested_lemmas())
    for name, given in (("word class known", True), ("word class unknown", False)):
        count = Counter()
        for t in tokens:
            found = [r for r in analyzer.analyze(t.word) if not given or r.pos == word_class(t.tag)]
            count["annotated reading offered"] += any(
                r.lemma == t.lemma and r.pos == word_class(t.tag) and not clash(t, r) for r in found)
            count["one lemma"] += len({(r.lemma, r.pos) for r in found}) == 1
            count["one reading"] += len({(r.lemma, r.pos, r.features) for r in found}) == 1
        print(f"{name}: " + ", ".join(f"{k} {v} ({v / len(tokens):.1%})" for k, v in count.items()))


def check_tag(token):
    """Features on a class that has none, and contractions that are not in the list."""
    if token.tag in NO_FEATURES and (token.gender or token.number or token.person):
        return "features on an uninflected word"
    if "+" in token.tag and "verb" not in token.tag.split("+"):
        rows = contraction(token.word)
        if not any((parts, tags) == (token.lemma, token.tag) for parts, tags, *_ in rows):
            return "contraction not listed"
        if not any((parts, tags) == (token.lemma, token.tag) and all(
                not a or not b or a == b for a, b in zip((token.gender, token.number, token.person), rest))
                for parts, tags, *rest in rows):
            return "contraction with other features"
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--only", choices=("form", "agreement", "tag"))
    parser.add_argument("--missing", action="store_true")
    parser.add_argument("--gender", action="store_true", help="evidence for the gender of each noun")
    parser.add_argument("--reverse", action="store_true", help="measure analysis from the form alone")
    args = parser.parse_args()
    covered, evidence = [], defaultdict(Counter)
    total, bad, lacking = Counter(), Counter(), Counter()
    for rows, edges in cantos():
        gender_evidence(rows, edges, evidence)
        for token in rows.values():
            if readings(token) is not None:
                covered.append(token)
                total[word_class(token.tag)] += 1
                if offered := check_form(token):
                    bad[word_class(token.tag)] += 1
                    if args.only in (None, "form"):
                        print("form", *token[:1], *token[2:8], offered, sep="\t")
                elif args.missing and (gap := missing(token)):
                    for k, v in gap.items():
                        lacking[token.tag, token.lemma, k, v] += 1
            if (reason := check_tag(token)) and args.only in (None, "tag"):
                print("tag", *token[:1], *token[2:8], reason, sep="\t")
        if args.only in (None, "agreement"):
            for modifier, head, kind in check_agreement(rows, edges):
                print("agreement", modifier.ref, modifier.word, modifier.gender, modifier.number, "|", head.ref,
                      head.word, head.gender, head.number, kind, sep="\t")
    for k, v in sorted(lacking.items(), key=lambda x: -x[1]):
        print("missing", *k, v, sep="\t")
    for pos, n in sorted(total.items()):
        print(f"{pos}: {n} tokens, {n - bad[pos]} explained ({(n - bad[pos]) / n:.1%}), {bad[pos]} not")
    if args.gender:
        report_gender(covered, evidence)
    if args.reverse:
        report_reverse(covered)


if __name__ == "__main__":
    main()
