"""Two-way inflection of nominals: lemma + features -> forms, and form -> readings.

Nouns, adjectives, pronouns, articles, numerals and the contractions listed as
wholes (`del`, `meco`). As in `conjugation`, only generation knows endings and
analysis looks a form up among the generated ones. Nothing here is learned from
the annotations; they serve as a test.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

from ._paths import ANNOTATIONS_DIR
from .declension_data import (
    ADJECTIVE_VARIANTS, ADJECTIVES, BOTH_GENDERS, CLOSED, COMPARISON, CONTRACTIONS, FEMININE, HARD,
    MASCULINE, NOUN_VARIANTS, NOUNS, PLURAL_A, PLURAL_ORA, SOFT, WITH_FEMININE)
from .inflection import ELISION, NEW, OLD, front_variants, normalize, shortened

APOCOPE = frozenset({"apocope"})
GENDERS = {"m": "m.", "f": "f.", "n": "n.", "c": ""}
NUMBERS = {"s": "sg.", "p": "pl.", "x": ""}
# A stored tag may name a kind of another word class.
PARENT = {"proper noun": "noun", "relative pronoun": "pronoun"}
OPEN = ("noun", "adjective")


class Reading(NamedTuple):
    """One reading of a form. A feature the form leaves open is empty."""
    lemma: str
    pos: str
    gender: str = ""
    number: str = ""
    person: str = ""
    degree: str = ""
    marks: frozenset = frozenset()

    @property
    def features(self):
        return self.gender, self.number, self.person


def word_class(pos):
    """The class a stored tag belongs to: `proper noun` is a kind of noun."""
    return PARENT.get(pos, pos)


def _pairs(spec):
    """`modern modern|old old` -> (form, marks)."""
    modern, _, old = spec.partition("|")
    return [(f, NEW) for f in modern.split()] + [(f, OLD) for f in old.split()]


def _cells(spec):
    """`ms il lo|el; mp i` -> (gender, number, person, form, marks). A cell name is a
    gender (`c` when the form does not show it), a number (`x` likewise) and a person."""
    for cell in filter(None, (part.strip() for part in spec.split(";"))):
        name, _, forms = cell.partition(" ")
        for form, marks in _pairs(forms):
            yield GENDERS[name[0]], NUMBERS[name[1]], name[2:], form, marks


# --- Endings -----------------------------------------------------------------------

def _plural_i(stem):
    """Plural in -i of a stem that has lost its last vowel."""
    if stem.endswith("i"):                        # figlio, figli; tempio, tempii
        yield stem, NEW
        yield stem + "i", OLD
        if stem.endswith("ggi"):                  # raggi, rai
            yield stem[:-3] + "i", OLD
    elif stem[-1:] in "cg" and stem:
        soft = stem in SOFT or stem.endswith("ic") and stem not in HARD
        yield stem + ("" if soft else "h") + "i", NEW
        yield stem + ("h" if soft else "") + "i", OLD
    else:
        yield stem + "i", NEW
        if stem.endswith("ll"):                 # capelli, capei, cavagli
            yield stem[:-2] + "i", OLD
            yield stem[:-2] + "gli", OLD
        elif re.search("[aeiou]l$", stem):        # figliuoli, figliuoi
            yield stem[:-1] + "i", OLD


def _plural_e(stem):
    """Plural in -e of a stem that has lost its -a."""
    if stem[-1:] in ("c", "g"):
        yield stem + "he", NEW
        yield stem + "e", OLD                     # biece, plage
    elif re.search("[cg]i$", stem):               # faccia, facce
        yield stem[:-1] + "e", NEW
        yield stem + "e", OLD
    else:
        yield stem + "e", NEW


def _plural_from_e(stem, gender):
    """Plural of a word in -e that has lost it. Feminines may keep the -e: molte gregge."""
    if stem.endswith("i"):                        # specie, superficie
        yield stem + "e", NEW
        yield stem, OLD
        return
    yield stem + "i", NEW
    if gender == "f":
        yield stem + "e", OLD
    if re.search("[aeiou]l$", stem):              # animali, animai
        yield stem[:-1] + "i", OLD


def noun_genders(lemma):
    """The genders a noun can have. The ending decides unless the word is listed."""
    if lemma in BOTH_GENDERS:
        return "mf"
    if lemma in MASCULINE:
        return "m"
    if lemma in FEMININE:
        return "f"
    return "f" if re.search("(a|[tdl]à|tù|ione|trice|tudine)$", lemma) else "m"


def _noun(lemma, gender):
    """(gender, number, form, marks) of a noun in one gender."""
    stem, last = lemma[:-1], lemma[-1:]
    if re.search("(tà|tù)$", lemma):              # città, cittade, cittati
        bare = stem + {"à": "a", "ù": "u"}[last]
        yield from ((gender, n, lemma, NEW) for n in "sp")
        for c in "td":
            yield gender, "s", bare + c + "e", OLD
            yield gender, "p", bare + c + "i", OLD
        yield gender, "s", bare, OLD
        return
    yield gender, "s", lemma, NEW
    if last == "o" and gender == "m":
        plural = _plural_i(stem)
    elif last == "a" and gender == "m":           # pirati, pirate
        plural = [*_plural_i(stem), *((form, OLD) for form, _ in _plural_e(stem))]
    elif last == "a":
        plural = _plural_e(stem)
    elif last == "e":
        plural = _plural_from_e(stem, gender)
    else:
        plural = [(lemma, NEW)]
    for form, marks in plural:
        yield gender, "p", form, marks
    if lemma in WITH_FEMININE:                    # le Romane
        yield "f", "s", stem + "a", NEW
        yield from (("f", "p", *x) for x in _plural_e(stem))
    if last == "o" and lemma in PLURAL_A:         # braccio, braccia
        yield "f", "p", stem + "a", NEW
    if last == "o" and lemma in PLURAL_ORA:       # ramo, ramora
        yield "f", "p", stem + "ora", OLD


def _adjective(lemma):
    """(gender, number, form, marks) of an adjective."""
    stem, last = lemma[:-1], lemma[-1:]
    if last == "o":
        yield "m", "s", lemma, NEW
        yield "f", "s", stem + "a", NEW
        yield from (("m", "p", *x) for x in _plural_i(stem))
        yield from (("f", "p", *x) for x in _plural_e(stem))
    elif last == "e":
        for gender in "mf":
            yield gender, "s", lemma, NEW
            yield from ((gender, "p", *x) for x in _plural_from_e(stem, gender))
    elif last == "a":                             # idolatra
        yield from ((g, "s", lemma, NEW) for g in "mf")
        yield from (("m", "p", *x) for x in _plural_i(stem))
        yield from (("f", "p", *x) for x in _plural_e(stem))
    else:
        yield from ((g, n, lemma, NEW) for g in "mf" for n in "sp")


def _superlative(lemma):
    """altissimo, velocissimo, ricchissimo."""
    stem = lemma[:-1]
    if lemma[-1:] == "o" and stem[-1:] in ("c", "g") and stem not in SOFT:
        stem += "h"
    return stem.removesuffix("i") + "issimo" if lemma[-1:] in "oe" else ""


def _short(form):
    """Shortened forms, with those only nominals have."""
    yield from shortened(form)
    if re.search("[aeiou][lnrm][oaei]$", form) and len(form) > 3:
        yield form[:-1] + "'", ELISION            # prim' era, beside the apocope
    if re.search("[aeiou]ll[oei]$", form):        # bello, bel; valle, val
        yield form[:-2], APOCOPE


# --- Paradigms ---------------------------------------------------------------------

def _rows(lemma, pos, gender):
    """Full forms: (gender, number, person, degree, form, marks)."""
    if pos not in OPEN:
        for g, n, p, form, marks in _cells(CLOSED.get((pos, lemma), "")):
            yield g, n, p, "", form, marks
        return
    irregular, variants = (NOUNS, NOUN_VARIANTS) if pos == "noun" else (ADJECTIVES, ADJECTIVE_VARIANTS)
    degree = COMPARISON.get(lemma, ("", ""))[0] if pos == "adjective" else ""
    if lemma in irregular:
        for g, n, p, form, marks in _cells(irregular[lemma]):
            yield g, n, p, degree, form, marks
    words = [(lemma, NEW)]
    for item in variants.get(lemma, "").split():
        cell, _, form = item.rpartition(":")
        if cell:                                  # ms:erro, a single form
            yield GENDERS[cell[0]], NUMBERS[cell[1]], "", degree, form, OLD
        else:
            words.append((item, OLD))
    for word, extra in words:
        if pos == "noun":
            word, _, own = word.partition("/")    # orecchia/f, a variant with a gender of its own
            found = [row for g in own or gender or noun_genders(lemma) for row in _noun(word, g)]
        else:
            found = _adjective(word)
        for g, n, form, marks in () if word in irregular else found:
            yield GENDERS[g], NUMBERS[n], "", degree, form, marks | extra
        if pos == "adjective" and not degree and (top := _superlative(word)):
            for g, n, form, marks in _adjective(top):
                yield GENDERS[g], NUMBERS[n], "", "superlative", form, marks | extra


@lru_cache(maxsize=16384)
def paradigm(lemma, pos, gender=""):
    """All forms of a word: normalized form -> readings.

    `gender` (`m` or `f`) restricts a noun to one gender; left out, the gender is
    the one the word is known or expected to have.
    """
    pos = word_class(pos)
    result = defaultdict(dict)
    for g, n, person, degree, form, marks in _rows(lemma, pos, gender):
        # Closed classes list their short forms, since most of them are irregular.
        for short, m1 in _short(normalize(form)) if pos in OPEN else ((normalize(form), NEW),):
            for variant, m2 in front_variants(short) if pos in OPEN else ((short, NEW),):
                r = Reading(lemma, pos, g, n, person, degree, marks | m1 | m2)
                old = result[variant].get(r[2:6])
                if old is None or len(r.marks) < len(old.marks):
                    result[variant][r[2:6]] = r
    return {form: tuple(rs.values()) for form, rs in result.items()}


def select(lemma, pos, gender=None, number=None, person=None, degree=None):
    """(reading, form) pairs whose given features match, modern forms first."""
    if word_class(pos) not in (*OPEN, "pronoun", "article", "numeral"):
        raise ValueError(f"Not an inflected class: {pos}")
    want = {"gender": gender, "number": number, "person": person, "degree": degree}
    found = [(r, form) for form, rs in paradigm(lemma, pos).items() for r in rs
             if all(v is None or getattr(r, k) == v for k, v in want.items())]
    return sorted(found, key=lambda x: (x[0].degree, x[0].number == "pl.", x[0].gender == "f.", len(x[0].marks), x[1]))


def lemma_readings(word, lemma, pos):
    """Readings of a form under a given lemma. None when no rule covers the lemma."""
    name = word_class(pos)
    if pos == "proper noun" or name not in OPEN and (name, lemma) not in CLOSED:
        return None
    return paradigm(lemma, name).get(normalize(word), ())


def clash(features, reading):
    """Names of the features given on both sides that differ."""
    return [k for k in ("gender", "number", "person")
            if features[k] and getattr(reading, k) and features[k] != getattr(reading, k)]


def decided(word, lemma, pos, features):
    """Empty features that the form settles: every reading compatible with the others shares them."""
    if lemma in ("ci", "vi"):                     # the locative has neither person nor number
        return {}
    fitting = [r for r in lemma_readings(word, lemma, pos) or () if not clash(features, r)]
    values = {k: {getattr(r, k) for r in fitting} for k in ("gender", "number", "person") if not features[k]}
    return {k: v.pop() for k, v in values.items() if len(v) == 1 and "" not in v}


def contraction(word):
    """Readings of a contraction from the closed list: (parts, tags, gender, number, person)."""
    return CONTRACTIONS.get(normalize(word), ())


@lru_cache(maxsize=None)
def attested_lemmas(root=ANNOTATIONS_DIR):
    """(lemma, class) of the nominals annotated in the corpus, for `analyze`. Names are left out."""
    found = set()
    for path in sorted(Path(root).glob("*/*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row.get("pos") in OPEN:
                found.add((row["lemma"], row["pos"]))
    return frozenset(found) | frozenset((lemma, pos) for pos, lemma in CLOSED)


def analyze(word, lemmas=None):
    """Possible readings of a word, contractions included. Considers the nominals of the corpus by default."""
    return _analyzer(None if lemmas is None else frozenset(lemmas)).analyze(word)


@lru_cache(maxsize=8)
def _analyzer(lemmas):
    return Analyzer(attested_lemmas() if lemmas is None else lemmas)


class Analyzer:
    """Look forms up in the paradigms of a list of (lemma, class) pairs."""

    def __init__(self, lemmas):
        self.index = defaultdict(list)
        for lemma, pos in sorted(set(lemmas)):
            for form, readings in paradigm(lemma, pos).items():
                self.index[form] += readings

    def analyze(self, word):
        """Readings of a word, simplest first."""
        listed = [Reading(parts, tags, *features) for parts, tags, *features in contraction(word)]
        return sorted([*self.index.get(normalize(word), ()), *listed],
                      key=lambda r: (len(r.marks), r.pos, r.lemma, r.features, r.degree))
