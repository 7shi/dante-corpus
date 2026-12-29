"""Who is meant: the stored rows followed to the figures of a canto. Derived at read time.

A **figure** is whoever or whatever words of the canto stand for: a person, a group, a thing, a place. One with a name
is one figure in the whole canto, and its name is its `id`, the same in every canto. One without is known by the
position it ends in (`131.5`), which means nothing outside the canto.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property
from typing import NamedTuple

import dante_corpus as dc

from ..skel import SkelArg, SkelTuple
from .frame import NARRATOR, TRAVELLERS, Frame, parse_mention
from .index import CantoIndex
from .layer import Figures, Places, entity_name
from .rows import ANYONE, ANYWHERE, CLAUSE, NAME_SEPARATOR, OTHERS, UNKNOWN, split_coord

DANTE = "Dante"
_STATUS = {CLAUSE: "clause", ANYONE: "anyone", ANYWHERE: "anywhere", UNKNOWN: "unknown"}
_CASES = {"obj": ("accusative", "reflexive"), "iobj": ("dative", "reflexive")}


@dataclass(frozen=True)
class Figure:
    id: str                 # the name, `narrator`, `travellers`, or a position
    name: str               # canonical, or empty
    label: str              # the name, or the words that introduce it: `«cespuglio» (131)`
    mentions: tuple[dc.Mention, ...] = field(default=(), compare=False)     # in reading order; also those that mean others too
    speaks: tuple[str, ...] = field(default=(), compare=False)              # ids of the quotes it speaks
    addressed: tuple[str, ...] = field(default=(), compare=False)           # ids of the quotes spoken to it

    def to_dict(self) -> dict[str, object]:
        return {"id": self.id, "name": self.name, "label": self.label, "mentions": [str(m) for m in self.mentions],
                "speaks": list(self.speaks), "addressed": list(self.addressed)}


@dataclass(frozen=True)
class Referent:
    """What one position stands for. It has figures, or a `status` that says why there is none."""
    figures: tuple[Figure, ...]
    others: bool = False    # and others who are not named
    status: str = ""        # clause | anyone | anywhere | unknown

    def __str__(self) -> str:
        return f"({self.status})" if self.status else " + ".join(
            [f.label for f in self.figures] + ["others"] * self.others)

    def to_dict(self) -> dict[str, object]:
        out: dict[str, object] = {"figures": [{"id": f.id, "label": f.label} for f in self.figures]}
        if self.others:
            out["others"] = True
        if self.status:
            out["status"] = self.status
        return out


class Parties(NamedTuple):
    speaker: Referent
    addressee: Referent


class _Found(NamedTuple):
    ids: tuple[str, ...]
    others: bool = False
    status: str = ""


class Reading:
    """The coreference of one canto, resolved."""

    def __init__(self, canto: dc.Canto):
        rows = canto.coref()
        if not rows:
            raise ValueError(f"{canto.canticle} {canto.number} has no coreference yet")
        self.canto = canto
        self.index = CantoIndex(canto.canticle, canto.number, canto)
        self.frame = Frame(self.index)
        self._chains = Figures(rows, self.frame)
        self._labels: dict[str, str] = {}
        places = Places(self.frame)
        positions = {r.coord for r in rows} | {
            str(m) for m in self.frame.phrases if entity_name(self.frame, m)} | {
            t.removeprefix("one:") for r in rows for t in r.targets if t.removeprefix("one:")[0].isdigit()}
        self._found = {c: self._resolve(c) for c in positions}

        def order(coord: str) -> tuple:
            return places.order(coord if split_coord(coord)[0] is None else parse_mention(coord))

        held: dict[str, tuple[list, list, list]] = {}
        for coord in sorted(positions, key=order):
            role, _, quote = coord.partition(":")
            for key in self._found[coord].ids:
                mentions, speaks, addressed = held.setdefault(key, ([], [], []))
                if role == "speaker":
                    speaks.append(quote)
                elif role == "addressee":
                    addressed.append(quote)
                else:
                    mentions.append(parse_mention(coord))
        self._figures = {key: Figure(key, self._name(key), self._labels[key], *map(tuple, lists))
                         for key, lists in held.items()}

    @staticmethod
    def _name(key: str) -> str:
        return DANTE if key == NARRATOR else "" if key == TRAVELLERS or key[0].isdigit() or ":" in key else key

    def _key(self, key: str, label: str) -> str:
        self._labels.setdefault(key, label)
        return key

    def _resolve(self, coord: str, seen: frozenset = frozenset()) -> _Found:
        chains = self._chains
        end = chains.end(coord)
        if end in (NARRATOR, TRAVELLERS):
            return _Found((self._key(end, DANTE if end == NARRATOR else "Dante and his company"),))
        names = chains.names.get(end) or ({entity_name(self.frame, parse_mention(end))} - {""} if end[0].isdigit() else ())
        if names:
            return _Found(tuple(dict.fromkeys(
                self._key(NARRATOR if n == DANTE else n, n) for whole in sorted(names) for n in whole.split(NAME_SEPARATOR))))
        row = chains.rows.get(end)
        if row is not None and row.target in _STATUS:
            return _Found((), status=_STATUS[row.target])
        if row is not None and len(row.targets) > 1 and end not in seen:
            parts = [self._resolve(t, seen | {end}) for t in row.targets if t != OTHERS]
            ids = tuple(dict.fromkeys(i for p in parts for i in p.ids))
            if ids:
                return _Found(ids, OTHERS in row.targets or any(p.others for p in parts))
        role, _, quote = end.partition(":")
        label = chains.describe(end).replace(NAME_SEPARATOR, ", ")
        if label == end and quote:      # no word stands for them
            label = f"the voice of {quote}" if role == "speaker" else f"the one addressed in {quote}"
        return _Found((self._key(end, label),))

    def _referent(self, found: _Found) -> Referent:
        return Referent(tuple(self._figures.get(i) or Figure(i, self._name(i), self._labels[i]) for i in found.ids),
                        found.others, found.status)

    def figures(self) -> tuple[Figure, ...]:
        """In the order in which they are first meant."""
        return tuple(self._figures.values())

    def referent(self, position: dc.Mention | tuple | str) -> Referent | None:
        """`None` for a word that stands for nothing, and for what is not annotated."""
        if isinstance(position, str):
            coord = position
            place, part = split_coord(coord)
            if place is None:
                if part not in self._found:
                    raise KeyError(position)
                return self._referent(self._found[part])
            mention = dc.Mention(*place, part)
        else:
            mention = dc.Mention(*position)
        self.canto.line(mention.line).tokens[mention.token - 1]     # reject what is not in the canto
        if mention.token < 1:
            raise IndexError(mention)
        seen = set()
        while str(mention) not in self._found and mention not in seen:
            seen.add(mention)
            if mention.part:
                return None
            if ante := self.index.relative_antecedent.get(mention.pos):
                mention = dc.Mention(*ante)
            elif subject := self._described.get(mention):
                mention = subject
            elif self.frame.is_noun(mention):
                return self._referent(self._resolve(str(mention)))
            else:
                return None
        return self._referent(self._found[str(mention)]) if str(mention) in self._found else None

    @cached_property
    def _described(self) -> dict[dc.Mention, dc.Mention]:
        """Predicate noun -> the subject it is said of."""
        return {x.source: x.target for x in self.canto.links() if x.rule == "predicate noun"}

    def parties(self, quote: dc.QuoteSpan | str) -> Parties:
        qid = quote if isinstance(quote, str) else quote.quote_id
        return Parties(*(self.referent(f"{role}:{qid}") for role in ("speaker", "addressee")))

    # --- Arguments -------------------------------------------------------------------

    def _slot(self, predicate: tuple[int, int], arg: SkelArg) -> dc.Mention | None:
        """The position an argument stands in: the subject a verb leaves out, a pronoun fused into a word, or a word."""
        pos = arg.line, arg.token
        if pos == (0, 0):
            return dc.Mention(*predicate, "subj") if arg.role == "subj" else None
        lemma_parts = self.index.morph_idx[pos].pos.split("+")
        fused = [x for x in self.index.case_items_at_pos.get(pos, ()) if "+" in x.pos]
        # *divorarlo* as an object is the devouring; only its own argument, or *meco*, is the pronoun.
        if fused and (pos == predicate or "verb" not in lemma_parts):
            fits = fused if len(fused) == 1 else [x for x in fused if x.case in _CASES.get(arg.role, ())]
            return dc.Mention(*pos, str(fits[0].coord[2])) if len(fits) == 1 else None
        return None if pos == predicate or len(lemma_parts) > 1 and "verb" in lemma_parts else dc.Mention(*pos)

    def arguments(self, predicate: SkelTuple) -> tuple[tuple[SkelArg, Referent | None], ...]:
        """The arguments of a predicate with whom each means, those joined by *e* included. `None` for a clause and an
        adjective. A noun said of the subject (`attr`) describes it and has none either. The subject an infinitive or
        gerund leaves out is not an argument: ask `referent` for it (`117.2:subj`)."""
        pos = predicate.line, predicate.token
        item = self.index.skel_item_by_pos[pos]
        out = []
        for arg, terms in zip(predicate.args, item.args, strict=True):
            slot = self._slot(pos, arg)
            if slot is None or arg.role == "attr" and str(slot) not in self._chains.rows:
                out.append((arg, None))
                continue
            found = [self.referent(slot), *(self.referent((x.line, x.token)) for x in terms.conjuncts)]
            found = [x for x in found if x is not None]
            if len(found) > 1:
                figures = tuple(dict.fromkeys(f for x in found for f in x.figures))
                found = [Referent(figures, any(x.others for x in found))] if figures else found[:1]
            out.append((arg, found[0] if found else None))
        return tuple(out)
