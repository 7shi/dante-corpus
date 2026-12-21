"""Speech quotes in token coordinates, with the syntactic frame around each one.

The quote tree gives a span as 0-based character columns, with the closing column excluded. The
annotation views address `(line, token)` positions, counted from one. This module converts the
one into the other and reads the reporting clause off the dependency, case and predicate views.

The frame lists syntactic cues only. Deciding who speaks in a dialogue without a reporting
clause, or which person a pronoun names, needs discourse interpretation and stays outside
this package.

Like `phrase.py`, this module stays free of `api` (which imports it) and takes the canto as an
argument.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING

from . import dep as _dep
from . import skel as _skel
from .case import case_index
from .morph import is_verbal, pos_parts

if TYPE_CHECKING:
    from .api import Canto

Pos = tuple[int, int]  # (line, token), token 1-based as in Line.tokens

# How a quotation attaches to the verb that reports it. A quotation serving as the subject or an
# oblique of a verb (`mutar lor canto in un «oh!»`, purgatorio 5:27) is mentioned, not reported.
_REPORTED_RELS = frozenset({
    "ccomp", "obj", "iobj", "xcomp", "vocative", "discourse", "parataxis",
    "advcl", "advmod", "conj",
})
# Attachments that also join a new sentence to earlier narration. A speaker named beside the quote
# outweighs them (`E io: «La larga ploia ...`, paradiso 24:91).
_WEAK_RELS = frozenset({"advcl", "advmod", "conj"})
# How a speaker without a verb can hang on the quotation instead of governing it.
_SPEAKER_RELS = frozenset({"parataxis", "discourse", "dislocated"})
_CLAUSE_RELS = frozenset({"root", "conj", "advcl", "parataxis"})
_ADDRESSEE_ROLES = frozenset({"iobj", "obl:a"})


@dataclass(frozen=True)
class QuoteSpan:
    quote_id: str
    start_line: int
    end_line: int
    start_col: int
    end_col: int
    marker: str
    head: str | None
    children: tuple["QuoteSpan", ...]

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {
            "id": self.quote_id,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "start_col": self.start_col,
            "end_col": self.end_col,
            "marker": self.marker,
            "children": [child.to_dict() for child in self.children],
        }
        if self.head is not None:
            data["head"] = self.head
        return data


@dataclass(frozen=True)
class VerbalInquit:
    """A verb outside the quote that reports it. `subjects` and `addressees` are the positions
    its `skel` roles `subj` and `iobj`/`obl:a` cite; `(0, 0)` is an implicit subject, and an
    addressee at the predicate's own position is a clitic fused into it (`Rispuosemi`)."""

    predicate: Pos
    subjects: tuple[Pos, ...] = ()
    addressees: tuple[Pos, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {"predicate": list(self.predicate),
                "subjects": [list(p) for p in self.subjects],
                "addressees": [list(p) for p in self.addressees]}


@dataclass(frozen=True)
class EllipticalSpeaker:
    """A nominal that introduces the quote with no verb of saying (`E io a lui:`)."""

    speaker: Pos
    addressees: tuple[Pos, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {"speaker": list(self.speaker),
                "addressees": [list(p) for p in self.addressees]}


@dataclass(frozen=True)
class QuoteFrame:
    """Syntactic cues for one quote. A quote resumed after a reporting clause (`«A te convien
    ...», rispuose, «se vuo' campar ...»`) attaches to the first part, so only that part's frame
    has the inquit. `vocatives`, `first_person` and `second_person` exclude nested quotes."""

    quote_id: str
    verbal_inquits: tuple[VerbalInquit, ...] = ()
    elliptical_speakers: tuple[EllipticalSpeaker, ...] = ()
    vocatives: tuple[Pos, ...] = ()
    first_person: tuple[Pos, ...] = ()
    second_person: tuple[Pos, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.quote_id,
            "verbal_inquits": [x.to_dict() for x in self.verbal_inquits],
            "elliptical_speakers": [x.to_dict() for x in self.elliptical_speakers],
            "vocatives": [list(p) for p in self.vocatives],
            "first_person": [list(p) for p in self.first_person],
            "second_person": [list(p) for p in self.second_person],
        }


def walk_quotes(spans: Iterable[QuoteSpan], depth: int = 0) -> Iterator[tuple[QuoteSpan, int]]:
    """Every quote with its nesting depth, parents before children, in source order."""
    for span in spans:
        yield span, depth
        yield from walk_quotes(span.children, depth + 1)


def quote_tokens(canto: "Canto", span: QuoteSpan, *, own: bool = False) -> tuple[Pos, ...]:
    """The token positions inside `span`; with `own`, those of nested quotes are left out."""
    start, end = (span.start_line, span.start_col), (span.end_line, span.end_col)
    found = tuple(
        (line.no, i)
        for line in canto.lines(span.start_line, span.end_line)
        for i, (_, first, last) in enumerate(line.token_spans, 1)
        if start <= (line.no, first) and (line.no, last) <= end
    )
    if own and span.children:
        nested = {p for child in span.children for p in quote_tokens(canto, child)}
        found = tuple(p for p in found if p not in nested)
    return found


def _enclosing(canto: "Canto", pos: Pos) -> tuple[QuoteSpan, ...]:
    """The quotes around `pos`, outermost first."""
    tokens = canto.line(pos[0]).token_spans
    if not 1 <= pos[1] <= len(tokens):
        raise ValueError(f"token out of range: {pos[0]}.{pos[1]}")
    _, first, last = tokens[pos[1] - 1]
    out: list[QuoteSpan] = []
    level = canto.quotes()
    while True:
        inside = next((s for s in level if (s.start_line, s.start_col) <= (pos[0], first)
                       and (pos[0], last) <= (s.end_line, s.end_col)), None)
        if inside is None:
            return tuple(out)
        out.append(inside)
        level = inside.children


def enclosing_quote(canto: "Canto", pos: Pos) -> QuoteSpan | None:
    """The innermost quote containing the token at `pos`, or None in the narration."""
    chain = _enclosing(canto, pos)
    return chain[-1] if chain else None


def _merge(*groups: Iterable[Pos]) -> tuple[Pos, ...]:
    return tuple(sorted({p for group in groups for p in group}))


def quote_frame(canto: "Canto", span: QuoteSpan) -> QuoteFrame:
    """The reporting links, vocatives and 1st/2nd-person tokens of `span`.

    A reporting link is a dependency edge between the quote and the text immediately around it:
    the narration, or the parent quote. An edge into a sibling quote continues one interrupted
    speech and reports nothing.
    """
    morph_idx = _skel.morph_index(canto.morph())
    edges = canto.dep()
    dep_idx = _dep.index(edges)
    kids_idx = _skel.children_index(edges)
    case_idx = case_index(canto.case())
    predicates = {(t.line, t.token): t for t in canto.skel()}

    inside = quote_tokens(canto, span)
    inside_set = frozenset(inside)
    parent = next((s for s, _ in walk_quotes(canto.quotes()) if span in s.children), None)

    def around(pos: Pos) -> bool:
        return pos not in inside_set and enclosing_quote(canto, pos) == parent

    def nominal(pos: Pos) -> bool:
        parts = pos_parts(morph_idx[pos].pos)
        return parts[0] in ("noun", "proper noun", "pronoun", "adjective")

    def cited(pos: Pos, roles: Iterable[str]) -> list[Pos]:
        pred = predicates.get(pos)
        return [] if pred is None else [(a.line, a.token) for a in pred.args if a.role in roles]

    def addressee_children(rows) -> list[Pos]:
        found = []
        for r in rows:
            pos = (r.line, r.token)
            to = any(k.deprel == "case" and "a" in pos_parts(morph_idx[(k.line, k.token)].lemma)
                     for k in kids_idx.get(pos, ()))
            if pos not in inside_set and (r.deprel == "iobj" or (r.deprel == "obl" and to)):
                found.append(pos)
        return found

    verbs: set[Pos] = set()
    weak: set[Pos] = set()
    speakers: dict[Pos, tuple[Pos, ...]] = {}

    for pos in inside:
        row = dep_idx[pos]
        head = (row.head_line, row.head_token)
        # The quote depends on its surroundings.
        if row.head_line and row.deprel in _REPORTED_RELS and around(head):
            if is_verbal(morph_idx[head].pos):
                (weak if row.deprel in _WEAK_RELS else verbs).add(head)
            elif nominal(head) and (row.deprel == "ccomp" or (
                    "pronoun" in pos_parts(morph_idx[head].pos)
                    and dep_idx[head].deprel in _CLAUSE_RELS)):
                kids = kids_idx.get(head, ())
                named = [(k.line, k.token) for k in kids if k.deprel == "nsubj"]
                if named:  # `E 'l duca lui:` (inferno 3:94) has the addressee as its head
                    speakers.update(dict.fromkeys(named, (head,)))
                else:
                    speakers[head] = _merge(cited(head, _ADDRESSEE_ROLES), addressee_children(kids))
        # The surroundings depend on the quote.
        outer = [k for k in kids_idx.get(pos, ()) if around((k.line, k.token))]
        for k in outer:
            kid = (k.line, k.token)
            if is_verbal(morph_idx[kid].pos):
                if k.deprel == "parataxis":
                    verbs.add(kid)
            elif nominal(kid) and (k.deprel in _SPEAKER_RELS or (
                    k.deprel == "nsubj" and "pronoun" in pos_parts(morph_idx[kid].pos))):
                speakers[kid] = _merge(cited(kid, _ADDRESSEE_ROLES),
                                       addressee_children(kids_idx.get(kid, ())),
                                       addressee_children(outer))

    if not speakers:
        verbs |= weak

    own = frozenset(quote_tokens(canto, span, own=True))
    slots = [s for s in canto.case_slots() if (s.line, s.token) in own]
    persons: dict[str, set[Pos]] = {"1": set(), "2": set()}
    for s in slots:
        if s.person in persons and not s.is_adverbial:
            persons[s.person].add((s.line, s.token))
    for pos, pred in predicates.items():
        if pos in own and _skel.implicit_subject_kind(
                pred, dep_idx, kids_idx, morph_idx, case_idx) == "finite_pro_drop":
            person = _skel.pro_drop_features(pred, morph_idx, kids_idx).split(" ")[0]
            if person in persons:
                persons[person].add(pos)

    return QuoteFrame(
        quote_id=span.quote_id,
        verbal_inquits=tuple(
            VerbalInquit(v, tuple(cited(v, ("subj",))), tuple(cited(v, _ADDRESSEE_ROLES)))
            for v in sorted(verbs)),
        elliptical_speakers=tuple(EllipticalSpeaker(p, speakers[p]) for p in sorted(speakers)),
        vocatives=_merge((p for p in own if dep_idx[p].deprel == "vocative"),
                         ((s.line, s.token) for s in slots if s.case == "vocative")),
        first_person=_merge(persons["1"]),
        second_person=_merge(persons["2"]),
    )
