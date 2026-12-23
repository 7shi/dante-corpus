"""Look up the glossary by word, name or English description, without naming a canto.

`Canto.glossary()` answers what is glossed in a passage. `Glossary` answers the other way round:
what a word or name means, which entries carry a flag or mention something, and where they occur.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections.abc import Iterable
from functools import cached_property
from pathlib import Path
from typing import NamedTuple

from . import _paths
from . import glossary as _glossary
from .entity import ENTITY_CATEGORIES
from .glossary import CONTENT_POS, EntityGloss, EntityKey, ForeignGloss, LemmaKey, LemmaSense

CANTICLES = ("inferno", "purgatorio", "paradiso")
_NAMED = ("proper", "demonym")   # a periphrasis is no name to look up


class Place(NamedTuple):
    """The first token of an occurrence."""

    canticle: str
    canto: int
    line: int
    token: int

    def __str__(self) -> str:
        return f"{self.canticle} {self.canto}:{self.line}"


def _plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))


def _normal(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.replace("’", "'").split()))


class _Query:
    """A spelling to match. Case never counts, and accents count only if the query has one."""

    def __init__(self, text: str) -> None:
        text = _normal(text)
        if not text:
            raise ValueError("empty query")
        self.accented = _plain(text) != text
        self.text = self._key(text)
        self._word = re.compile(rf"(?<!\w){re.escape(self.text)}(?!\w)")

    def _key(self, text: str) -> str:
        return (text if self.accented else _plain(text)).lower()

    def equals(self, text: str) -> bool:
        return self._key(_normal(text)) == self.text

    def within(self, text: str) -> bool:
        """Whether the query occurs in the text as whole words."""
        return self._word.search(self._key(_normal(text))) is not None

    def names(self, text: str) -> bool:
        """Like `within`, but passes over the small words of a name, as *di* or *the*."""
        text = _normal(text)
        plain = text if self.accented else _plain(text)
        return any(plain[m.start()].isupper() for m in self._word.finditer(plain.lower()))


class _Occurrences:
    """Where each entry occurs, read from the annotation records without building the views."""

    def __init__(self, root: Path) -> None:
        self.lemmas: dict[LemmaKey, list[Place]] = {}
        self.entities: dict[EntityKey, list[Place]] = {}
        self.forms: dict[str, dict[LemmaKey, None]] = {}       # surface form -> entries
        self.names: dict[str, dict[EntityKey, None]] = {}
        paths = [p for c in CANTICLES for p in sorted((root / c).glob("*.jsonl"))]
        if not paths:
            raise FileNotFoundError(f"no annotations under {root}")
        for path in paths:
            self._add(path)

    def _add(self, path: Path) -> None:
        canticle, canto = path.parent.name, int(path.stem)
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        for i, row in enumerate(rows):
            place = Place(canticle, canto, row["line"], row["token"])
            for key in dict.fromkeys(_glossary.content_components(row.get("pos", ""), row.get("lemma", ""))):
                self.lemmas.setdefault(key, []).append(place)
                self.forms.setdefault(row["word"], {})[key] = None
            for mention in row.get("entities", ()):
                key = (mention["canonical"], mention["category"])
                self.entities.setdefault(key, []).append(place)
                if mention["type"] in _NAMED:
                    end = tuple(mention["end"])
                    words = []
                    for other in rows[i:]:
                        if (other["line"], other["token"]) > end:
                            break
                        words.append(other["word"])
                    self.names.setdefault(" ".join(words), {})[key] = None


class Glossary:
    """The whole glossary. It keeps the tables and occurrences as they were when first read."""

    def __init__(self, *, root: Path | None = None, annotation_root: Path | None = None) -> None:
        if not _glossary.available(root):
            raise FileNotFoundError(f"no glossary tables under {_glossary.glossary_dir(root)}")
        self._root = root
        self._annotations = _paths.ANNOTATIONS_DIR if annotation_root is None else Path(annotation_root)

    def _has(self, name: str) -> bool:   # a staged root can lack some of the tables
        return (_glossary.glossary_dir(self._root) / name).exists()

    @cached_property
    def entities(self) -> dict[EntityKey, EntityGloss]:
        return _glossary.entity_glossary(root=self._root) if self._has("entities.tsv") else {}

    @cached_property
    def lexicon(self) -> dict[LemmaKey, tuple[LemmaSense, ...]]:
        return _glossary.lexicon(root=self._root) if self._has("lexicon.tsv") else {}

    @cached_property
    def foreign(self) -> tuple[ForeignGloss, ...]:
        return _glossary.foreign_glosses(root=self._root) if self._has("foreign.tsv") else ()

    @cached_property
    def _occurrences(self) -> _Occurrences:
        return _Occurrences(self._annotations)

    def words(self, word: str) -> dict[LemmaKey, tuple[LemmaSense, ...]]:
        """The entries of a lemma or of a form in the poem. Entries with that lemma come first."""
        query = _Query(word)
        keys = [key for key in self.lexicon if query.equals(key[0])]
        for form, found in self._occurrences.forms.items():
            if query.equals(form):
                keys += found
        return {key: self.lexicon[key] for key in dict.fromkeys(keys) if key in self.lexicon}

    def names(self, name: str) -> tuple[EntityGloss, ...]:
        """Entities with these words in their Italian or English name, or so named in the poem."""
        query = _Query(name)
        keys = [key for key, g in self.entities.items() if query.names(g.canonical) or query.names(g.en)]
        for text, found in self._occurrences.names.items():
            if query.equals(text):
                keys += found
        return tuple(self.entities[key] for key in dict.fromkeys(keys) if key in self.entities)

    def passages(self, text: str) -> tuple[ForeignGloss, ...]:
        """Foreign passages that contain these words."""
        query = _Query(text)
        return tuple(g for g in self.foreign if query.within(g.text))

    def search(self, text: str | None = None, *, pos: str | None = None, flag: str | None = None,
               category: str | None = None, lang: str | None = None
               ) -> tuple[LemmaSense | EntityGloss | ForeignGloss, ...]:
        """Entries whose English contains `text` as whole words and that pass the filters.

        `pos` and `flag` select senses of words, `category` entities, and `lang` foreign
        passages. A filter leaves out the entries it cannot apply to.
        """
        if text is None and not any((pos, flag, category, lang)):
            raise ValueError("search needs a text or a filter")
        self._check_filters(pos, flag, category)
        query = None if text is None else _Query(text)

        def matches(*cells: str) -> bool:
            return query is None or any(query.within(cell) for cell in cells)

        found: list[LemmaSense | EntityGloss | ForeignGloss] = []
        if not category and not lang:
            found += (s for senses in self.lexicon.values() for s in senses
                      if (not pos or s.pos == pos) and (not flag or s.has_flag(flag))
                      and matches(s.gloss_en, *s.false_friends))
        if not (pos or flag or lang):
            found += (g for g in self.entities.values()
                      if (not category or g.category == category) and matches(g.en, g.gloss))
        if not (pos or flag or category):
            found += (g for g in self.foreign if (not lang or g.lang == lang) and matches(g.gloss_en))
        return tuple(found)

    @staticmethod
    def _check_filters(pos: str | None, flag: str | None, category: str | None) -> None:
        def check(what: str, value: str | None, known: Iterable[str]) -> None:
            if value and value not in known:
                raise ValueError(f"unknown {what} {value!r} (expected one of {', '.join(sorted(known))})")

        check("part of speech", pos, CONTENT_POS)
        check("category", category, ENTITY_CATEGORIES)
        if flag:
            _glossary.check_flag_name(flag)

    def places(self, entry: LemmaSense | EntityGloss | ForeignGloss) -> tuple[Place, ...]:
        """Every occurrence in reading order.

        For a sense these are the occurrences of its word: the corpus does not say which
        sense a token has.
        """
        if isinstance(entry, ForeignGloss):
            return (Place(entry.canticle, entry.canto, entry.line, entry.start_token),)
        index = self._occurrences
        table = index.lemmas if isinstance(entry, LemmaSense) else index.entities
        return tuple(table.get(entry.key, ()))
