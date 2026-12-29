"""Entity, lexical and foreign-language glosses under `resources/glossary/`.

Three static TSV tables describe what a name, a content lemma or a non-Italian span means.
They sit outside the token annotations and have their own hash, so rewording a gloss never
changes a grammatical digest. English is the language of description. Names and glosses in
other languages belong to translation projects.

| File | Primary key | Coverage |
| --- | --- | --- |
| `entities.tsv` | `(canonical, category)` | every entity mention |
| `lexicon.tsv` | `(lemma, pos, sense_id)` | every noun, verb, adjective and adverb |
| `foreign.tsv` | `(canticle, canto, line, start_token, end_token)` | exactly the `FOREIGN` tokens |

A fused token contributes each of its components, as `rispondere+mi` contributes the verb
`rispondere`. `check_tables` validates the format of the tables and their coverage of the
annotations. A staged draft may have blank glosses and missing rows, which are then reported
as pending work.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field, fields
from functools import cached_property, lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

from . import _paths
from .entity import expected_span_text
from .morph import MorphRow, pos_parts

if TYPE_CHECKING:
    from .api import Canto

ENTITY_COLUMNS = ("canonical", "category", "en", "gloss")
LEXICON_COLUMNS = ("lemma", "pos", "sense_id", "gloss_en", "flags")
FOREIGN_COLUMNS = ("canticle", "canto", "line", "start_token", "end_token", "text", "lang", "gloss_en",
                   "use")
TABLES = {
    "entities.tsv": ENTITY_COLUMNS,
    "lexicon.tsv": LEXICON_COLUMNS,
    "foreign.tsv": FOREIGN_COLUMNS,
}

CONTENT_POS = ("noun", "verb", "adjective", "adverb")

# `false_friend:` and `verb:` take a value. The other flags stand alone.
PLAIN_FLAGS = frozenset({"archaic", "latinism", "poetic", "gallicism", "realm_term"})
VALUE_FLAGS = frozenset({"false_friend", "verb"})
# Whose words a foreign passage is: the speaker's or narrator's own, words quoted from a text,
# a rite or another occasion, or a sound without meaning. Only in the first is "I" the speaker.
FOREIGN_USES = frozenset({"own", "quote", "nonsense"})
_VERB_CLASS = re.compile(r"[a-z]+(?:_[a-z]+)*")

EntityKey = tuple[str, str]   # (canonical, category)
LemmaKey = tuple[str, str]    # (lemma, pos)


@dataclass(frozen=True)
class EntityGloss:
    canonical: str
    category: str
    en: str
    gloss: str

    @property
    def key(self) -> EntityKey:
        return (self.canonical, self.category)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class LemmaSense:
    lemma: str
    pos: str
    sense_id: int
    gloss_en: str
    flags: tuple[str, ...] = ()

    @property
    def key(self) -> LemmaKey:
        return (self.lemma, self.pos)

    @property
    def false_friends(self) -> tuple[str, ...]:
        """The modern senses this one is easily mistaken for."""
        return tuple(f.partition(":")[2] for f in self.flags if f.startswith("false_friend:"))

    @property
    def verb_classes(self) -> tuple[str, ...]:
        return tuple(f.partition(":")[2] for f in self.flags if f.startswith("verb:"))

    def has_flag(self, name: str) -> bool:
        """Whether a flag is set, by its full form or by the prefix before `:`."""
        return any(f == name or f.partition(":")[0] == name for f in self.flags)

    def to_dict(self) -> dict[str, object]:
        return {**asdict(self), "flags": list(self.flags)}


@dataclass(frozen=True)
class ForeignGloss:
    canticle: str
    canto: int
    line: int
    start_token: int
    end_token: int
    text: str
    lang: str
    gloss_en: str
    use: str

    @property
    def key(self) -> tuple[str, int, int, int, int]:
        return (self.canticle, self.canto, self.line, self.start_token, self.end_token)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class Issue:
    """One problem in the tables. `pending` ones are acceptable while a draft is incomplete."""

    file: str
    detail: str
    pending: bool = False

    def __str__(self) -> str:
        return f"{self.file}: {self.detail}"


# --- Reading ---------------------------------------------------------------------------


def glossary_dir(root: Path | None = None) -> Path:
    return _paths.GLOSSARY_DIR if root is None else Path(root)


def available(root: Path | None = None) -> bool:
    """Whether any glossary table exists. A corpus without one is complete in its other views."""
    return any((glossary_dir(root) / name).exists() for name in TABLES)


def flag_issues(pos: str, flags: Iterable[str]) -> list[str]:
    """Departures of a sense's flags from the closed prefix vocabulary."""
    flags = list(flags)
    problems = [f"duplicate flag {f!r}" for f in sorted({f for f in flags if flags.count(f) > 1})]
    for flag in flags:
        name, sep, value = flag.partition(":")
        if not sep and flag in PLAIN_FLAGS:
            continue
        if sep and name == "false_friend" and value and value == value.strip():
            continue
        if sep and name == "verb" and _VERB_CLASS.fullmatch(value):
            if pos != "verb":
                problems.append(f"flag {flag!r} on pos {pos!r}")
            continue
        problems.append(f"unknown flag {flag!r}")
    return problems


def check_flag_name(flag: str) -> None:
    """Refuse a flag to select by that no sense can have. `verb` stands for every `verb:` flag."""
    name, sep, _ = flag.partition(":")
    if not (name in VALUE_FLAGS or not sep and flag in PLAIN_FLAGS):
        known = ", ".join(sorted(PLAIN_FLAGS | VALUE_FLAGS))
        raise ValueError(f"unknown flag {flag!r} (expected one of {known})")


@dataclass(frozen=True)
class _Table:
    rows: tuple
    issues: tuple[Issue, ...]


def _integer(value: str) -> int:
    if not re.fullmatch(r"[1-9][0-9]*", value):
        raise ValueError(f"not a positive integer: {value!r}")
    return int(value)


def _build(name: str, cells: list[str]) -> EntityGloss | LemmaSense | ForeignGloss:
    if name == "entities.tsv":
        return EntityGloss(*cells)
    if name == "lexicon.tsv":
        lemma, pos, sense, gloss, flags = cells
        return LemmaSense(lemma, pos, _integer(sense), gloss,
                          tuple(flags.split(",")) if flags else ())
    canticle, canto, line, start, end, *rest = cells
    return ForeignGloss(canticle, _integer(canto), _integer(line), _integer(start),
                        _integer(end), *rest)


_REQUIRED = {  # A blank key is an error. A blank description is work still to do.
    "entities.tsv": (("canonical", "category"), ("en", "gloss")),
    "lexicon.tsv": (("lemma", "pos"), ("gloss_en",)),
    "foreign.tsv": (("canticle", "text"), ("lang", "gloss_en", "use")),
}


@lru_cache(maxsize=16)
def _parse(name: str, data: bytes) -> _Table:
    columns = TABLES[name]
    rows: list = []
    issues: list[Issue] = []

    def issue(detail: str, pending: bool = False) -> None:
        issues.append(Issue(name, detail, pending))

    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        return _Table((), (Issue(name, f"not UTF-8: {exc}"),))
    if "\r" in text:
        issue("contains carriage returns")
        text = text.replace("\r", "")
    if not text.endswith("\n"):
        issue("lacks a final newline")
    # `splitlines` would also break at characters such as U+2028 inside a cell.
    lines = text.removesuffix("\n").split("\n")
    if tuple(lines[0].split("\t")) != columns:
        issue(f"line 1: header must be {', '.join(columns)}")
        return _Table((), tuple(issues))

    seen: dict[tuple, int] = {}
    senses: dict[LemmaKey, int] = {}
    keys, descriptions = _REQUIRED[name]
    for number, line in enumerate(lines[1:], 2):
        cells = line.split("\t")
        if len(cells) != len(columns):
            issue(f"line {number}: {len(cells)} cells for {len(columns)} columns")
            continue
        for column, cell in zip(columns, cells):
            if cell != cell.strip():
                issue(f"line {number}: {column} has surrounding space")
            if not unicodedata.is_normalized("NFC", cell):
                issue(f"line {number}: {column} is not NFC")
        try:
            row = _build(name, cells)
        except ValueError as exc:
            issue(f"line {number}: {exc}")
            continue
        for column in keys:
            if not getattr(row, column):
                issue(f"line {number}: empty {column}")
        for column in descriptions:
            if not getattr(row, column):
                issue(f"line {number}: empty {column} for {cells[0]!r}", pending=True)
        key = (*row.key, row.sense_id) if isinstance(row, LemmaSense) else row.key
        if key in seen:
            issue(f"line {number}: duplicate key {key} (first on line {seen[key]})")
            continue
        seen[key] = number
        if isinstance(row, LemmaSense):
            if row.pos not in CONTENT_POS:
                issue(f"line {number}: pos {row.pos!r} is not a content part of speech")
            expected = senses.get(row.key, 0) + 1
            if row.sense_id != expected:
                issue(f"line {number}: sense_id {row.sense_id} for {row.key}, expected {expected}")
            senses[row.key] = row.sense_id
            for problem in flag_issues(row.pos, row.flags):
                issue(f"line {number}: {problem}")
        if isinstance(row, ForeignGloss) and row.use and row.use not in FOREIGN_USES:
            issue(f"line {number}: unknown use {row.use!r}")
        rows.append(row)
    return _Table(tuple(rows), tuple(issues))


def _table(name: str, root: Path | None) -> _Table:
    return _parse(name, (glossary_dir(root) / name).read_bytes())


def _rows(name: str, root: Path | None) -> tuple:
    """The rows of a well-formed table. A malformed one is never read in part."""
    try:
        table = _table(name, root)
    except FileNotFoundError:
        raise FileNotFoundError(f"no glossary table at {glossary_dir(root) / name}") from None
    errors = [i for i in table.issues if not i.pending]
    if errors:
        more = f" (and {len(errors) - 1} more)" if len(errors) > 1 else ""
        raise ValueError(f"{errors[0]}{more}")
    return table.rows


def _group(rows: Iterable[LemmaSense]) -> dict[LemmaKey, tuple[LemmaSense, ...]]:
    grouped: dict[LemmaKey, list[LemmaSense]] = {}
    for row in rows:
        grouped.setdefault(row.key, []).append(row)
    return {key: tuple(senses) for key, senses in grouped.items()}


def entity_glossary(*, root: Path | None = None) -> dict[EntityKey, EntityGloss]:
    """Every entity gloss by `(canonical, category)`."""
    return {row.key: row for row in _rows("entities.tsv", root)}


def lexicon(*, root: Path | None = None) -> dict[LemmaKey, tuple[LemmaSense, ...]]:
    """The numbered senses of every content lemma by `(lemma, pos)`."""
    return _group(_rows("lexicon.tsv", root))


def foreign_glosses(*, root: Path | None = None) -> tuple[ForeignGloss, ...]:
    """Every gloss of a non-Italian span, in file order."""
    return _rows("foreign.tsv", root)


# --- Occurrences in a canto --------------------------------------------------------------


def content_components(pos: str, lemma: str) -> tuple[LemmaKey, ...]:
    """The content `(lemma, pos)` components of a `pos` and a `lemma` cell, in reading order."""
    parts, lemmas = pos_parts(pos), pos_parts(lemma)
    if len(parts) != len(lemmas):  # only a fused form decomposes
        parts, lemmas = [pos], [lemma]
    return tuple((lemma, pos) for lemma, pos in zip(lemmas, parts) if pos in CONTENT_POS)


def content_lemmas(row: MorphRow) -> tuple[LemmaKey, ...]:
    """The content `(lemma, pos)` components of one token, in reading order."""
    return content_components(row.pos, row.lemma)


def is_foreign(row: MorphRow) -> bool:
    return "FOREIGN" in {flag.strip() for flag in row.note.split(",")}


@dataclass(frozen=True)
class CantoGlossary:
    """The glossary rows attested in one canto.

    Every query takes an inclusive verse range and lists its results by first occurrence there.
    An entry the tables do not have yet is left out. `check_tables` reports such gaps.
    """

    canticle: str
    number: int
    last_line: int
    _entities: tuple[tuple[int, int, EntityGloss], ...] = field(repr=False)
    _senses: tuple[tuple[int, int, tuple[LemmaSense, ...]], ...] = field(repr=False)
    _foreign: tuple[ForeignGloss, ...] = field(repr=False)
    _names: tuple[tuple[int, int, EntityGloss], ...] = field(default=(), repr=False)

    def _range(self, start: int, end: int | None) -> tuple[int, int]:
        end = self.last_line if end is None else end
        if not 1 <= start <= end <= self.last_line:
            raise ValueError(f"invalid line range: {start}-{end}")
        return start, end

    def entities(self, start: int = 1, end: int | None = None) -> tuple[EntityGloss, ...]:
        """Entities with a mention that touches the range."""
        start, end = self._range(start, end)
        return tuple(dict.fromkeys(g for a, b, g in self._entities if a <= end and b >= start))

    def lexicon(self, start: int = 1, end: int | None = None) -> dict[LemmaKey, tuple[LemmaSense, ...]]:
        start, end = self._range(start, end)
        return {senses[0].key: senses for line, _, senses in self._senses if start <= line <= end}

    def token_senses(self, line: int, token: int) -> tuple[tuple[LemmaSense, ...], ...]:
        """The senses of each content component of one token."""
        return self._by_token.get((line, token), ())

    def token_names(self, line: int, token: int) -> tuple[EntityGloss, ...]:
        """Entities that a name or demonym starting at this token refers to."""
        return tuple(g for a, i, g in self._names if (a, i) == (line, token))

    def token_foreign(self, line: int, token: int) -> tuple[ForeignGloss, ...]:
        """Foreign passages that start at this token."""
        return tuple(g for g in self._foreign if (g.line, g.start_token) == (line, token))

    @cached_property
    def _by_token(self) -> dict[tuple[int, int], tuple[tuple[LemmaSense, ...], ...]]:
        index: dict[tuple[int, int], tuple[tuple[LemmaSense, ...], ...]] = {}
        for line, token, senses in self._senses:
            index[(line, token)] = (*index.get((line, token), ()), senses)
        return index

    def foreign(self, start: int = 1, end: int | None = None) -> tuple[ForeignGloss, ...]:
        start, end = self._range(start, end)
        return tuple(g for g in self._foreign if start <= g.line <= end)

    def flagged(self, flag: str, start: int = 1, end: int | None = None) -> tuple[LemmaSense, ...]:
        """Senses with a flag, named in full or by its prefix (`verb`, `verb:speech`)."""
        return tuple(s for senses in self.lexicon(start, end).values() for s in senses
                     if s.has_flag(flag))

    def false_friends(self, start: int = 1, end: int | None = None) -> tuple[LemmaSense, ...]:
        return self.flagged("false_friend", start, end)

    def archaic(self, start: int = 1, end: int | None = None) -> tuple[LemmaSense, ...]:
        return self.flagged("archaic", start, end)

    def realm_terms(self, start: int = 1, end: int | None = None) -> tuple[LemmaSense, ...]:
        return self.flagged("realm_term", start, end)

    def to_dict(self, start: int = 1, end: int | None = None) -> dict[str, object]:
        return {
            "entities": [g.to_dict() for g in self.entities(start, end)],
            "lexicon": [s.to_dict() for senses in self.lexicon(start, end).values() for s in senses],
            "foreign": [g.to_dict() for g in self.foreign(start, end)],
        }

    def to_bytes(self) -> bytes:
        """The attested rows in a canonical order that ignores the order of the files."""
        out: list[str] = []
        for name, rows in (
            ("entities.tsv", sorted((g.key, (g.canonical, g.category, g.en, g.gloss))
                                    for g in self.entities())),
            ("lexicon.tsv", sorted(((*s.key, s.sense_id),
                                    (s.lemma, s.pos, s.sense_id, s.gloss_en, ",".join(s.flags)))
                                   for senses in self.lexicon().values() for s in senses)),
            ("foreign.tsv", sorted((g.key, (*g.key, g.text, g.lang, g.gloss_en))
                                   for g in self.foreign())),
        ):
            out.append(name)
            out.append("\t".join(TABLES[name]))
            out.extend("\t".join(map(str, cells)) for _, cells in rows)
        return ("\n".join(out) + "\n").encode("utf-8")

    def digest(self) -> str:
        return hashlib.sha256(self.to_bytes()).hexdigest()


@dataclass(frozen=True)
class Token:
    """One token with its morphology and what the glossary says of it."""

    line: int
    token: int
    morph: MorphRow
    senses: tuple[LemmaSense, ...] = ()       # of each content component; `lemma` tells them apart
    names: tuple[EntityGloss, ...] = ()       # of a name or demonym that starts here
    foreign: tuple[ForeignGloss, ...] = ()    # of a foreign passage that starts here

    @property
    def word(self) -> str:
        return self.morph.word

    def to_dict(self) -> dict[str, object]:
        return {
            "line": self.line, "token": self.token, **self.morph.to_dict(),
            "senses": [s.to_dict() for s in self.senses],
            "names": [g.to_dict() for g in self.names],
            "foreign": [g.to_dict() for g in self.foreign],
        }


def canto_tokens(canto: "Canto", start: int, end: int) -> tuple[Token, ...]:
    """The tokens of an inclusive verse range, in reading order."""
    glossary, morph = canto.glossary(), canto.morph()
    return tuple(
        Token(line.no, i, row,
              tuple(s for senses in glossary.token_senses(line.no, i) for s in senses),
              glossary.token_names(line.no, i), glossary.token_foreign(line.no, i))
        for line in canto.lines(start, end) for i, row in enumerate(morph.get(line.no, ()), 1)
    )


def canto_glossary(canto: "Canto", *, root: Path | None = None) -> CantoGlossary:
    """Select the rows attested in `canto`. A staged root can lack some of the tables."""
    if not available(root):
        raise FileNotFoundError(f"no glossary tables under {glossary_dir(root)}")

    def rows(name: str) -> tuple:
        return _rows(name, root) if (glossary_dir(root) / name).exists() else ()

    entities = {g.key: g for g in rows("entities.tsv")}
    senses = _group(rows("lexicon.tsv"))
    return CantoGlossary(
        canto.canticle, canto.number, len(canto.lines()),
        tuple((m.start_line, m.end_line, entities[(m.canonical, m.category)])
              for m in canto.entities() if (m.canonical, m.category) in entities),
        tuple((no, i, senses[key])
              for no, forms in canto.morph().items() for i, form in enumerate(forms, 1)
              for key in content_lemmas(form) if key in senses),
        tuple(sorted((g for g in rows("foreign.tsv")
                      if (g.canticle, g.canto) == (canto.canticle, canto.number)),
                     key=lambda g: g.key)),
        tuple((m.start_line, m.start_token, entities[(m.canonical, m.category)])
              for m in canto.proper_nouns() if (m.canonical, m.category) in entities),
    )


# --- Validation --------------------------------------------------------------------------


@dataclass
class Attested:
    """What the glossary has to cover, collected from the annotations."""

    entities: set[EntityKey] = field(default_factory=set)
    lemmas: set[LemmaKey] = field(default_factory=set)
    foreign: set[tuple[str, int, int, int]] = field(default_factory=set)
    texts: dict[tuple[str, int], dict[int, str]] = field(default_factory=dict)

    def add(self, canto: "Canto") -> None:
        self.texts[(canto.canticle, canto.number)] = {ln.no: ln.text for ln in canto.lines()}
        self.entities.update((m.canonical, m.category) for m in canto.entities())
        for no, forms in canto.morph().items():
            for i, form in enumerate(forms, 1):
                self.lemmas.update(content_lemmas(form))
                if is_foreign(form):
                    self.foreign.add((canto.canticle, canto.number, no, i))


    def merge(self, other: "Attested") -> None:
        for f in fields(self):
            getattr(self, f.name).update(getattr(other, f.name))


def _summarize(name: str, what: str, items: Iterable, pending: bool) -> list[Issue]:
    found = sorted(items)
    if not found:
        return []
    shown = ", ".join(str(item) for item in found[:5]) + (", ..." if len(found) > 5 else "")
    return [Issue(name, f"{len(found)} {what}: {shown}", pending)]


def check_tables(attested: Attested, *, root: Path | None = None, complete: bool = True) -> tuple[Issue, ...]:
    """Every problem of the tables under `root`.

    `complete` states that `attested` covers the whole corpus. Only then can a row be known to
    match nothing. Missing files, rows and descriptions are marked `pending`.
    """
    issues: list[Issue] = []
    rows: dict[str, tuple] = {}
    for name in TABLES:
        try:
            table = _table(name, root)
        except FileNotFoundError:
            issues.append(Issue(name, "missing file", pending=True))
            continue
        issues.extend(table.issues)
        rows[name] = table.rows

    for name, wanted, label in (
        ("entities.tsv", attested.entities, "entities"),
        ("lexicon.tsv", attested.lemmas, "lemmas"),
    ):
        if name in rows:
            present = {row.key for row in rows[name]}
            issues += _summarize(name, f"{label} without a row", wanted - present, True)
            if complete:
                issues += _summarize(name, f"{label} not in the corpus", present - wanted, False)

    if "foreign.tsv" in rows:
        covered: set[tuple[str, int, int, int]] = set()
        for g in rows["foreign.tsv"]:
            text = attested.texts.get((g.canticle, g.canto))
            where = f"{g.canticle} {g.canto}:{g.line}.{g.start_token}-{g.end_token}"
            if text is None:
                if complete:
                    issues.append(Issue("foreign.tsv", f"{where}: no such canto"))
                continue
            expected = expected_span_text(text, g.line, g.start_token, g.line, g.end_token)
            if expected is None:
                issues.append(Issue("foreign.tsv", f"{where}: no such tokens"))
                continue
            if g.text != expected:
                issues.append(Issue("foreign.tsv", f"{where}: text {g.text!r} != source {expected!r}"))
            tokens = {(g.canticle, g.canto, g.line, i) for i in range(g.start_token, g.end_token + 1)}
            if tokens & covered:
                issues.append(Issue("foreign.tsv", f"{where}: overlaps another row"))
            covered |= tokens
        issues += _summarize("foreign.tsv", "FOREIGN tokens without a row",
                             (f"{c} {n}:{line}.{i}" for c, n, line, i in attested.foreign - covered),
                             True)
        issues += _summarize("foreign.tsv", "tokens without the FOREIGN note",
                             (f"{c} {n}:{line}.{i}" for c, n, line, i in covered - attested.foreign),
                             False)
    return tuple(issues)
