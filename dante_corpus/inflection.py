"""What the inflection of every word class shares: spelling and shortened forms.

`conjugation` (verbs) and `declension` (nominals) generate full forms. The
functions here derive the shapes such a form takes in verse: without its last
vowel (`cantar`, `amor`), before another vowel (`cred'`), and with a changed
beginning (`'ntese`, `'nferno`).
"""

from __future__ import annotations

import re
import unicodedata

VOWELS = "aeiouàèìòù"
ACCENT = dict(zip("aeiou", "àèìòù"))
OLD = frozenset({"archaic"})
NEW = frozenset()
ELISION = frozenset({"elision"})


def normalize(word):
    """Lower-case; keep an accent only on the last letter, where it is distinctive."""
    word = unicodedata.normalize("NFC", word.lower().replace("’", "'"))
    out = []
    for i, ch in enumerate(word):
        base = unicodedata.normalize("NFD", ch)
        if len(base) > 1:
            final = i == len(word) - 1 and base[1] != "\u0308" and len(word) > 1
            ch = ACCENT[base[0]] if final and base[0] in "aeiou" else base[0]
        out.append(ch)
    return "".join(out)


def plain(form):
    return "".join(unicodedata.normalize("NFD", c)[0] for c in form)


def endings(spec):
    modern, _, old = spec.partition("|")
    return [(e, NEW) for e in modern.split(",")] + [(e, OLD) for e in old.split(",") if e]


def front_variants(form):
    """Latinizing and phonetic variants at the front of the word."""
    yield form, NEW
    if re.match(r"[ie][nm]..", form):
        yield "'" + form[1:], frozenset({"aphaeresis"})
    if re.match(r"s[^aeiou]", form):
        yield "i" + form, OLD
    if re.match(r"am[mn]", form):
        yield "'" + form[1:], frozenset({"aphaeresis"})
    for a, b in (("ri", "re"), ("re", "ri"), ("di", "de"), ("de", "di")):
        if form.startswith(a) and len(form) > 4:
            yield b + form[2:], OLD


def shortened(form):
    """Apocope and elision of a full form."""
    yield form, NEW
    if form == "ire":
        yield "ir", frozenset({"apocope"})
    cut = None
    if form.endswith("nno") and len(form) > 4:    # faranno, faran
        cut = form[:-3] + "n"
    elif re.search("[aeiou][lnrm][oei]$", form) and len(form) > 3:
        cut = form[:-1]
    elif re.search("rr[ei]$", form):              # trarre, trar
        cut = form[:-2]
    if cut:
        yield cut, frozenset({"apocope"})
    if form[-1] in "aeiou" and len(form) > 2 and cut != form[:-1]:
        yield form[:-1] + "'", ELISION
        if re.search("([cg]|gl)i[oa]$", form):    # vogl', lasc'
            yield form[:-2] + "'", ELISION
        elif re.search("[cg][oa]$", form):        # rech'
            yield form[:-1] + "h'", ELISION
    if form[-1] in "àèìòù":                       # paragoge: fue, salìne, puone
        yield plain(form) + "e", OLD
        yield plain(form) + "ne", OLD


def undo_front_variants(form):
    """Undo what `front_variants` does to the front of a word."""
    yield form
    if form.startswith("'"):
        yield "i" + form[1:]
        yield "a" + form[1:]
    if re.match("is[^aeiou]", form):
        yield form[1:]
    for a, b in (("ri", "re"), ("re", "ri"), ("di", "de"), ("de", "di")):
        if form.startswith(a):
            yield b + form[2:]
