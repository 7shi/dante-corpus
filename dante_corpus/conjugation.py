"""Two-way verb inflection: infinitive + features -> forms, and form -> readings.

Generation is the only place where endings are described. Analysis looks a form
up among the generated ones, so the two directions cannot disagree. Old forms
(`avea`, `fuggiro`, `vegno`) and shortened ones (`cantar`, `cred'`, `'ntese`)
are generated next to the modern ones and carry marks that say what they are.
Nothing here is learned from the annotations; they serve as a test.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import defaultdict
from functools import lru_cache
from itertools import product
from pathlib import Path
from typing import NamedTuple

from ._paths import ANNOTATIONS_DIR
from .conjugation_data import IRREGULAR, NOT_COMPOUND, SIMPLE_ONLY, VARIANTS

VOWELS = "aeiouàèìòù"
ACCENT = dict(zip("aeiou", "àèìòù"))
MOODS = {"n": "infinitive", "i": "indicative", "s": "subjunctive", "c": "conditional",
         "m": "imperative", "g": "gerund", "p": "participle"}
TENSES = {"P": "present", "I": "imperfect", "R": "remote past", "F": "future", "T": "past", "": ""}
PERSONS = ("1s", "2s", "3s", "1p", "2p", "3p")
CLITICS = ("mi", "ti", "si", "ci", "vi", "ne", "lo", "la", "li", "le", "gli",
           "me", "te", "se", "ce", "ve", "glie", "i", "l", "n")
PREFIXES = ("", "a", "ab", "ac", "ad", "af", "ag", "al", "am", "an", "ante", "anti", "ap", "ar", "as",
            "at", "av", "circon", "circum", "circun", "co", "col", "com", "con", "contra", "cor", "de",
            "di", "dif", "dis", "discon", "sop", "disa", "e", "es", "for", "fra", "fras", "in", "im", "inter", "intra", "intro",
            "ir", "man", "mal", "o", "oc", "of", "op", "per", "pos", "pre", "pro", "pros", "r", "ra", "rac", "raf",
            "rag", "rap", "rat", "rav", "re", "ri", "rin", "ris", "s", "se", "sodis", "satis", "soddis", "addi", "sco", "so", "soc", "sof", "sog", "som",
            "sopra", "sopr", "sor", "sos", "sot", "sotto", "sov", "sovr", "sovra", "sovrag", "su", "sup", "tra",
            "trans", "tras", "tratte", "ras", "bene", "male", "contro", "equi")


class Reading(NamedTuple):
    """One reading of a form. `gender` and `number` alone inflect participles."""
    lemma: str
    mood: str
    tense: str = ""
    person: str = ""
    number: str = ""
    gender: str = ""
    marks: frozenset = frozenset()
    clitics: tuple = ()

    @property
    def features(self):
        return self.mood, self.tense, self.person, self.number, self.gender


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


def join(stem, ending, cls):
    """Attach an ending, keeping the sound of the stem's last consonant."""
    soft = ending[:1] in "eièì"
    if cls == "a":
        if soft and stem[-1:] in "cg":
            return stem + "h" + ending
        if stem.endswith("i"):
            if ending[:1] in "iì":
                return stem[:-1] + ending
            if soft and re.search("[cg]i$", stem):
                return stem[:-1] + ending
    elif stem.endswith("i") and (ending[:1] in "iì" or soft and re.search("[cg]i$", stem)):
        return stem[:-1] + ending                 # richeggi- + e: richegge
    return stem + ending


# "|" separates the modern ending(s) from the old ones.
PRESENT = {
    "a": ("o", "i|e", "a", "iamo|amo", "ate", "ano|ono"),
    "e": ("o", "i|e", "e", "iamo|emo", "ete", "ono|eno"),
    "i": ("o", "i|e", "e", "iamo|imo", "ite", "ono|eno"),
}
IMPERFECT = {
    "a": ("avo,ava", "avi", "ava", "avamo", "avate|avavate", "avano"),
    "e": ("evo,eva|ea,ia,ie", "evi|ei", "eva|ea,ia,ie", "evamo|eamo,avamo,iavamo", "evate|eate,avate",
          "evano|eano,iano,ieno,ien"),
    "i": ("ivo,iva|ia,ie", "ivi|ii", "iva|ia,ie", "ivamo|iamo,avamo", "ivate", "ivano|iano,ieno"),
}
WEAK_PAST = {
    "a": ("ai", "asti", "ò|oe,ao,one", "ammo", "aste", "arono|aro,arno,orono,oro,onno"),
    "e": ("ei,etti", "esti", "è,ette|eo,ee,iè", "emmo", "este", "erono,ettero|ero,iero,iono"),
    "i": ("ii", "isti", "ì|io,ie", "immo", "iste", "irono|iro,inno"),
}
IMPERFECT_SUBJ = ("ssi|sse", "ssi|sse", "sse|ssi", "ssimo", "ste", "ssero|ssono,sseno")
FUTURE = ("ò|aggio,abbo", "ai", "à|ae", "emo", "ete", "anno")
CONDITIONAL = ("ei|ia", "esti", "ebbe|ia,ie", "emmo", "este", "ebbero|iano,ieno,ebbono")
SUBJUNCTIVE = {
    "a": ("i|e", "i|e", "i|e", "iamo", "iate", "ino|eno"),
    "e": ("a", "a|i,e", "a|e,i", "iamo", "iate", "ano|ino"),
}
THEME = {"a": "a", "e": "e", "i": "i"}
OLD = frozenset({"archaic"})
NEW = frozenset()
ELISION = frozenset({"elision"})


def endings(spec):
    modern, _, old = spec.partition("|")
    return [(e, NEW) for e in modern.split(",")] + [(e, OLD) for e in old.split(",") if e]


def _family(infinitive):
    """The irregular entry that an infinitive belongs to, and its prefix."""
    best = None
    if infinitive in NOT_COMPOUND:
        return None
    for base in IRREGULAR:
        if infinitive.endswith(base):
            prefix = infinitive[:len(infinitive) - len(base)]
            if prefix in PREFIXES and not (prefix and base in SIMPLE_ONLY) and (best is None or len(base) > len(best[1])):
                best = prefix, base
    return best


class _Table:
    def __init__(self, lemma):
        self.lemma, self.rows = lemma, defaultdict(set)

    def add(self, form, mood, tense="", pn="", gender="", marks=NEW):
        if not form:
            return
        number = {"s": "sg.", "p": "pl."}.get(pn[-1:], "")
        self.rows[normalize(form)].add(Reading(
            self.lemma, MOODS[mood], TENSES[tense], pn[:-1], number, gender, frozenset(marks)))


def _paradigm(infinitive, table, base_marks=NEW):
    cls = {"are": "a", "ere": "e", "ire": "i", "rre": "e"}.get(infinitive[-3:])
    if not cls:
        raise ValueError(f"Not an infinitive: {infinitive!r}")
    family = _family(infinitive)
    prefix, entry = (family[0], IRREGULAR[family[1]]) if family else ("", {})

    def values(key):
        """(value, marks): values after "|" are old."""
        return [(prefix + v, m) for v, m in endings(entry[key]) if v] if key in entry else []

    def add(form, *args, marks=NEW, **kw):
        table.add(form, *args, marks=base_marks | marks, **kw)

    stem = infinitive[:-3]
    stems = values("B") or [(stem, NEW)]          # stems of the unstressed endings
    tonic = values("T") if "T" in entry else stems                  # stressed stem of 2s, 3s
    if "T" in entry or "B" in entry:              # the levelled stems are found too
        seen = {s for s, _ in tonic}
        if tonic:
            tonic += [(s, OLD) for s, _ in stems if s not in seen]
    # stems in -ng- alternate with -gn- (piange, piagne)
    def gn(items):
        return items + [(s[:-2] + "gn", OLD) for s, _ in items if s.endswith("ng") and cls != "a"]
    stems, tonic = gn(stems), gn(tonic)

    add(infinitive, "n")
    for s, m in stems:                            # movere, sonare, cignere
        if infinitive[-3:] != "rre" and "n:" not in entry.get("X", ""):
            add(s + infinitive[-3:], "n", marks=m | (NEW if s == stem else OLD))
    add(infinitive, "m", "P", "2s", marks={"negative"})

    # Present indicative, subjunctive, imperative
    first = values("1") if "1" in entry else [(s + "o", m) for s, m in tonic]
    own = "S" in entry or any(f.endswith("io") for f, _ in first)   # facciamo, but teniamo
    isc = cls == "i" and (not family or any(f.endswith("isco") for f, _ in first))
    pres = PRESENT[cls]
    for pn, spec in zip(PERSONS, pres):
        source = tonic if pn in ("2s", "3s") or not tonic else stems
        if pn == "1s":
            for form, m in first:
                add(form, "i", "P", pn, marks=m)
            continue
        for (s, m), (e, o) in product(source, endings(spec)):
            leveled = OLD if pn == "3p" and cls != "a" and ("1" in entry or s != tonic[0][0]) else NEW
            if pn == "1p" and own and cls != "a":
                leveled = OLD
            add(join(s, e, cls), "i", "P", pn, marks=m | o | leveled)
    for form, m in first:                         # 3p follows 1s: tengo, tengono
        if form.endswith("o"):
            add(form[:-1] + "ono", "i", "P", "3p", marks=m | (OLD if cls == "a" else NEW))
            if cls != "a":
                add(form[:-1] + "i", "i", "P", "2s", marks=m | OLD)
                if form[-2] in "cg":              # conoschi
                    add(form[:-1] + "hi", "i", "P", "2s", marks=m | OLD)
    for s, m in tonic:
        for e in ("ono", "eno") if cls != "a" else ("ano",):
            add(join(s, e, cls), "i", "P", "3p", marks=m | (OLD if e == "eno" or "1" in entry else NEW))
    subj = values("S") if "S" in entry else [(f[:-1], m) for f, m in first if f.endswith("o")]
    if cls == "a" and "S" not in entry:
        for pn, spec in zip(PERSONS, SUBJUNCTIVE["a"]):
            for (s, m), (e, o) in product(stems + tonic, endings(spec)):
                add(join(s, e, cls), "s", "P", pn, marks=m | o)
                if s.endswith("i") and e == "i":  # invii, disii
                    add(s + e, "s", "P", pn, marks=m | o)
                    add(s + e, "i", "P", "2s", marks=m | o)
    else:
        for (s, m) in subj:
            for pn, spec in zip(PERSONS, SUBJUNCTIVE["e"]):
                if pn in ("1p", "2p") and not own and s != stem:
                    m = m | OLD
                for e, o in endings(spec):
                    if e[:1] in "ie" and s[-1:] in "cg" and pn in ("1s", "2s", "3s", "3p"):
                        add(s + "h" + e, "s", "P", pn, marks=m | o)
                    add(join(s, e, "e"), "s", "P", pn, marks=m | o)
            if own:
                add(join(s, "iamo", "e"), "i", "P", "1p", marks=m)
        for s, m in stems:
            add(join(s, "iamo", cls), "s", "P", "1p", marks=m | (OLD if own else NEW))
            add(join(s, "iate", cls), "s", "P", "2p", marks=m | (OLD if own else NEW))
    if isc:
        for form, mood, pn in (("isco", "i", "1s"), ("isci", "i", "2s"), ("isce", "i", "3s"), ("iscono", "i", "3p"),
                               ("isca", "s", "1s"), ("isca", "s", "2s"), ("isca", "s", "3s"), ("iscano", "s", "3p"),
                               ("isci", "m", "2s"), ("isca", "m", "3s")):
            add(stem + form, mood, "P", pn)

    # Imperfect, weak remote past, imperfect subjunctive
    theme = values("I") or [(s + THEME[cls], m) for s, m in stems]
    for t, m in theme:
        c, s = t[-1], t[:-1]
        for pn, spec in zip(PERSONS, IMPERFECT[c]):
            for e, o in endings(spec):
                add(join(s, e, c), "i", "I", pn, marks=m | o)
        for pn, spec in zip(PERSONS, IMPERFECT_SUBJ):
            for e, o in endings(spec):
                add(t + e, "s", "I", pn, marks=m | o)
        strong = "R" in entry
        for pn, spec in zip(PERSONS, WEAK_PAST[c]):
            for e, o in endings(spec):
                regular = pn in ("2s", "1p", "2p")
                add(join(s, e, c), "i", "R", pn, marks=m | o | (OLD if strong and not regular else NEW))
        add(s + {"a": "ando", "e": "endo", "i": "endo"}[c], "g", marks=m)
        if c == "i":
            add(s + "iendo", "g", marks=m | OLD)
        for e, n in (("ante" if c == "a" else "ente", "s"), ("anti" if c == "a" else "enti", "p")):
            add(s + e, "p", "P", n, marks=m)
        add(t + "te", "i", "P", "2p", marks=m)
        add(t + "te", "m", "P", "2p", marks=m)
    for r, m in values("R"):
        for e, pn, o in (("i", "1s", NEW), ("e", "3s", NEW), ("ero", "3p", NEW), ("ono", "3p", OLD), ("eno", "3p", OLD)):
            add(r + e, "i", "R", pn, marks=m | o)

    # Future and conditional
    futures = values("F")
    futures += [(join(s, "er" if cls != "i" else "ir", cls), m | (OLD if futures else NEW)) for s, m in stems]
    if cls == "a":
        futures += [(s + "ar", m | OLD) for s, m in stems]
    if infinitive.endswith("rre"):
        futures.insert(0, (infinitive[:-1], NEW))
    for (f, m), (tense, specs) in product(futures, (("F", FUTURE), ("C", CONDITIONAL))):
        for pn, spec in zip(PERSONS, specs):
            for e, o in endings(spec):
                add(f + e, "i" if tense == "F" else "c", "F" if tense == "F" else "P", pn, marks=m | o)

    # Imperative
    for s, m in tonic:
        add(join(s, "a" if cls == "a" else "i", cls), "m", "P", "2s", marks=m)
        if cls == "a":                            # ricorditi, rimembriti
            add(join(s, "i", cls), "m", "P", "2s", marks=m | OLD)
    for form in list(table.rows):
        for r in list(table.rows[form]):
            if r.mood == "subjunctive" and r.tense == "present" and r.person + r.number[:1] in ("3s", "1p", "3p"):
                table.rows[form].add(r._replace(mood="imperative"))

    # Participles
    parts = values("P")
    regular = {"a": ["ato"], "e": ["uto"], "i": ["ito"]}[cls]
    weak = [(join(s, e, cls), m | (OLD if parts else NEW)) for s, m in stems for e in regular]
    if cls == "e":
        weak = [(s + "i" + "uto" if s[-1:] == "c" else f, m) for (f, m), (s, _) in zip(weak, stems)]
    if cls == "a":                                # short participles: tocco, casso
        weak += [(s + "o", m | OLD) for s, m in stems]
    for p, m in parts + weak:
        root = p[:-1]
        plural = root[:-1] if root.endswith("i") else root
        hard = "h" if root[-1:] in "cg" else ""
        for form, n, g in ((p, "s", "m."), (root + "a", "s", "f."), (plural + hard + "i", "p", "m."),
                           (root + hard + "e", "p", "f.")):
            add(form, "p", "T", n, g, marks=m)

    # Forms outside every pattern
    for item in entry.get("X", "").split():
        key, _, forms = item.partition(":")
        mood, tense, pn = key[0], key[1:2], key[2:]
        gender = ""
        if mood == "p":
            pn, gender = pn[0], pn[1:] + "."
        for form, m in endings(forms):
            if prefix and re.fullmatch("[^aeiou]*[aeiou]", form):
                form = form[:-1] + ACCENT[form[-1]]    # fa, rifà
            add(prefix + form, mood, tense, pn, gender, marks=m)




def _prefix_variants(form):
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


def _shortened(form):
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


@lru_cache(maxsize=8192)
def paradigm(infinitive):
    """All forms of a verb: normalized form -> set of readings."""
    core = _Table(infinitive)
    _paradigm(infinitive, core)
    for other in VARIANTS.get(infinitive, "").split():
        _paradigm(other, core, OLD)
    result = defaultdict(dict)
    for form, readings in core.rows.items():
        for short, m1 in _shortened(form):
            for variant, m2 in _prefix_variants(short):
                for r in readings:
                    marks = r.marks | m1 | m2
                    old = result[variant].get(r.features)
                    if old is None or len(marks) < len(old.marks):   # the simplest explanation
                        result[variant][r.features] = r._replace(marks=marks)
    return {form: tuple(rs.values()) for form, rs in result.items()}


def generate(infinitive, mood, tense="", person="", number="", gender=""):
    """Forms for exactly these features, modern first: [(form, marks)]."""
    want = mood, tense, person, number, gender
    return [(form, r.marks) for r, form in select(infinitive) if r.features == want]


def select(infinitive, **features):
    """(reading, form) pairs whose named features match; unnamed ones are free."""
    found = [(r, form) for form, readings in paradigm(infinitive).items() for r in readings
             if all(getattr(r, name) == value for name, value in features.items() if value)]
    return sorted(found, key=lambda x: (_table_order(x[0]), len(x[0].marks), x[1]))


def _table_order(reading):
    """The usual order of a conjugation table."""
    return (list(MOODS.values()).index(reading.mood), list(TENSES.values()).index(reading.tense),
            reading.number == "pl.", reading.person, reading.gender != "m.")


def hosts(word):
    """Split final clitics off: (host as it may have been written, clitics)."""
    found = set()
    word = normalize(word)
    if re.search("[mtscv]'$", word):              # volgendom', partirs'
        word = word[:-1] + "i"

    def cut(rest, clitics):
        if len(clitics) < 3:
            for c in CLITICS:
                if rest.endswith(c) and len(rest) > len(c):
                    cut(rest[:-len(c)], (c,) + clitics)
        if clitics:
            first = clitics[0]
            found.add((rest, clitics))
            if rest[-1] == first[0]:              # raddoppiamento: dirotti, fammi
                found.add((rest[:-1], clitics))
                if rest[-1] == "m":               # tiemmi = tien + mi
                    found.add((rest[:-1] + "n", clitics))
    cut(word.rstrip("'"), ())
    return {(h, c) for h, c in found if h}


def host_forms(host):
    """Independent spellings of a host before a clitic."""
    yield host
    if host[-1] in ACCENT:
        yield host[:-1] + ACCENT[host[-1]]
        yield host + "'"
    if host.endswith("n"):                        # andianci = andiam + ci
        yield host[:-1] + "m"
        yield host[:-1] + "mmo"                   # partinci = partimmo + ci


class Analyzer:
    """Look forms up in the paradigms of a list of infinitives."""

    def __init__(self, infinitives):
        self.index = defaultdict(list)
        for infinitive in sorted(set(infinitives)):
            for form, readings in paradigm(infinitive).items():
                self.index[form] += readings

    def analyze(self, word, clitics=True):
        """Readings of a word, simplest first; readings with clitics come last."""
        found = list(self.index.get(normalize(word), ()))
        if clitics:
            seen = set()
            for host, tail in sorted(hosts(word)):
                for form in host_forms(host):
                    for r in self.index.get(form, ()):
                        r = r._replace(clitics=tail)
                        if r not in seen:
                            seen.add(r)
                            found.append(r)
        return sorted(found, key=_order)


@lru_cache(maxsize=None)
def _tails():
    """Endings regular verbs can show after the stem, by class."""
    tails = defaultdict(set)
    for last in ("b", "c", "g", "i", "ci", "gi", "ng"):
        for cls in ("are", "ere", "ire"):
            for form in paradigm("bab" + last + cls):
                if form.startswith("bab"):
                    tails[cls].add(form[3:])
    return tails


@lru_cache(maxsize=None)
def _irregular_forms():
    index = defaultdict(set)
    for base in IRREGULAR:
        for form in paradigm(base):
            index[form].add(base)
    return index


def _front_variants(form):
    """Undo what `_prefix_variants` does to the front of a word."""
    yield form
    if form.startswith("'"):
        yield "i" + form[1:]
        yield "a" + form[1:]
    if re.match("is[^aeiou]", form):
        yield form[1:]
    for a, b in (("ri", "re"), ("re", "ri"), ("di", "de"), ("de", "di")):
        if form.startswith(a):
            yield b + form[2:]


_FILED = defaultdict(set)                         # gittare -> gettare
for _lemma, _others in VARIANTS.items():
    for _other in _others.split():
        _FILED[_other].add(_lemma)


def candidates(word):
    """Infinitives that might have this form (a host without clitics), unchecked."""
    found = set()
    for full in _front_variants(normalize(word)):
        found |= _irregular_forms().get(full, set())
        for cut in range(1, len(full)):
            root, rest = full[:cut], full[cut:]
            found |= {root + base for f in {rest, plain(rest)}
                      for base in _irregular_forms().get(f, ()) if root in PREFIXES}
            if not any(c in VOWELS for c in root) and cut < 2:
                continue
            for cls, tails in _tails().items():
                for last in ("b", "c", "g", "i", "ci", "gi", "ng"):
                    if last == "b":                # any other consonant behaves like b
                        if "b" + rest in tails and root[-1] not in "cg'":
                            found.add(root + cls)
                    elif root.endswith("gn") and last == "ng" and "gn" + rest in tails:
                        found.add(root[:-2] + "ng" + cls)
                    elif root.endswith(last) and last + rest in tails and not (last[-1] == "i" and cls != "are"):
                        found.add(root + cls)
                if cls == "are" and rest[:1] in tuple("ieì'"):
                    found.add(root + "iare")
                if cls == "are" and root.endswith("h"):
                    found.add(root[:-1] + "are")
    return found | {lemma for f in found for lemma in _FILED.get(f, ())}


@lru_cache(maxsize=None)
def attested_infinitives(root=ANNOTATIONS_DIR):
    """Infinitives of the verbs annotated in the corpus, for `analyze`."""
    found = set()
    for path in sorted(Path(root).glob("*/*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if '"mood"' in line:
                row = json.loads(line)
                parts = row["pos"].split("+")
                if "verb" in parts:
                    lemma = row["lemma"].split("+")[parts.index("verb")]
                    found.add(lemma[:-2] + "e" if lemma.endswith("rsi") else lemma)
    return frozenset(lemma for lemma in found if lemma[-3:] in ("are", "ere", "ire", "rre"))


def _order(reading):
    return len(reading.clitics), _family(reading.lemma) is None, len(reading.marks), reading.lemma, reading.features


def analyze(word, infinitives=None, clitics=True):
    """Readings of a form, simplest first.

    With `infinitives`, only those verbs are considered. Without it any stem is
    accepted, so the result also names verbs that do not exist. Use `Analyzer`
    for many words: it is slower to set up and faster to ask.
    """
    parts = {(normalize(word), ())}
    if clitics:
        parts |= {(form, tail) for host, tail in hosts(word) for form in host_forms(host)}
    allowed = None if infinitives is None else set(infinitives)
    found = set()
    for form, tail in parts:
        names = candidates(form)
        for lemma in names if allowed is None else names & allowed:
            found |= {r._replace(clitics=tail) for r in paradigm(lemma).get(form, ())}
    return sorted(found, key=_order)


def guess(word):
    """Readings of a form without clitics under any conceivable infinitive."""
    return analyze(word, clitics=False)
