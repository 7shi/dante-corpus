"""Compare the verb annotations with the paradigms of `dante_corpus.conjugation`.

Every token whose features its own infinitive cannot produce is listed. Such a
token is a wrong annotation or a gap in the rules; a person has to say which.

    uv run tools/morph/check_verbs.py              summary and disagreements
    uv run tools/morph/check_verbs.py --reverse    also measure analysis without the lemma
"""

import argparse
from collections import Counter, namedtuple

from dante_corpus import api
from dante_corpus.conjugation import Analyzer, guess, host_forms, hosts, normalize, paradigm

Token = namedtuple("Token", "ref word lemma features fused")
FOREIGN = ("Latin", "FOREIGN", "Proven")
INFINITIVE = ("are", "ere", "ire", "rre")
LETTER = {"inferno": "Inf.", "purgatorio": "Purg.", "paradiso": "Par."}


def tokens():
    """Italian verb tokens; the reflexive -si of a lemma is dropped."""
    for canticle, count in (("inferno", 34), ("purgatorio", 33), ("paradiso", 33)):
        for number in range(1, count + 1):
            for line, rows in api.canto(canticle, number).morph().items():
                for i, r in enumerate(rows, 1):
                    parts = r.pos.split("+")
                    if "verb" not in parts or any(x in (r.note or "") for x in FOREIGN):
                        continue
                    lemma = r.lemma.split("+")[parts.index("verb")]
                    if lemma.endswith("rsi"):
                        lemma = lemma[:-2] + "e"
                    yield Token(f"{LETTER[canticle]} {number}:{line}.{i}", r.word, lemma,
                                (r.mood or "", r.tense or "", r.person or "", r.number or "", r.gender or ""),
                                len(parts) > 1)


def matches(want, reading):
    """Infinitives and gerunds have no further features."""
    if want[0] in ("infinitive", "gerund"):
        return reading.mood == want[0]
    return reading.features == want


def lookup(token):
    try:
        forms = paradigm(token.lemma)
    except ValueError:                            # pati, a Latin word without a note
        return ()
    if token.fused:
        return [r for host, _ in hosts(token.word) for f in host_forms(host) for r in forms.get(f, ())]
    return forms.get(normalize(token.word), ())


def disagreements(items):
    """(token, readings the paradigm does offer) for each unexplained annotation."""
    for token in items:
        readings = lookup(token)
        if not any(matches(token.features, r) for r in readings):
            yield token, readings


def short(features):
    return " ".join(x for x in features if x)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--reverse", action="store_true", help="measure analysis without the lemma")
    args = parser.parse_args()
    items = list(tokens())
    found = list(disagreements(items))
    for token, readings in found:
        offered = sorted({short(r.features) for r in readings})
        print(f"{token.ref}\t{token.word}\t{token.lemma}\t{short(token.features)}\t{'; '.join(offered) or 'no such form'}")
    print(f"{len(items)} verb tokens, {len(items) - len(found)} explained, {len(found)} not")
    if args.reverse:
        types = Counter((t.word.lower(), t.lemma, t.features, t.fused) for t in items)
        analyzer = Analyzer(t.lemma for t in items if t.lemma[-3:] in INFINITIVE)
        for name, analyze in (("known infinitives", analyzer.analyze), ("no word list", guess)):
            hit = total = size = 0
            for (word, lemma, features, fused), n in types.items():
                if fused and analyze is guess:
                    continue
                readings = [r for r in analyze(word) if bool(r.clitics) == fused]
                total += n
                size += n * len({r.lemma for r in readings})
                hit += n * any(r.lemma == lemma and matches(features, r) for r in readings)
            print(f"{name}: {hit}/{total} annotated readings among the results, {size / total:.1f} lemmas per form")


if __name__ == "__main__":
    main()
