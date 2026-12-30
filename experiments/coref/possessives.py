"""Whose something is, where a verse says *suo*, *loro*, *nostro* or *vostro*. Asked when the other positions of a canto have
their rows.

The first agrees with what is owned and the second does not change, so the grammar does not show the owner: the choices are
those of `subjects.py`. The other two say that the speaker or the listener is among them, but not who else: the travellers,
their city, or mankind. *Mio* and *tuo* need no question.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Iterator

import dante_corpus as dc
from dante_corpus.analysis import CantoAnalysis
from dante_corpus.coref.frame import NARRATOR, TRAVELLERS
from dante_corpus.coref.index import CantoIndex
from dante_corpus.coref.layer import POSSESSIVES
from dante_corpus.coref.reading import Figure, Referent
from dante_corpus.coref.rows import ANYONE, OTHERS

from .questions import NONE, Option, Question
from .subjects import Subjects

SHARED = frozenset({"nostro", "vostro"})
_LABELS = {NARRATOR: "Dante", TRAVELLERS: "Dante and those who travel with him"}
_MANKIND = Option(ANYONE, "people in general: mankind, the living, or whoever reads")

_SAYS = {
    "suo": "«{}» agrees with what is owned, so its gender and number say nothing about the owner.",
    "loro": "«{}» says that there is more than one owner.",
    "nostro": "«{}» says that the owners are more than one, and that whoever says it is among them.",
    "vostro": "«{}» says that whoever is spoken to is among the owners, or is the only one, addressed with respect.",
}


def positions(canto: dc.Canto) -> list[str]:
    """`56.3` for each of these words that is an adjective. As a pronoun it has a row already."""
    index = CantoIndex(canto.canticle, canto.number, canto)
    return [f"{line}.{token}" for (line, token), m in sorted(index.morph_idx.items())
            if m.lemma in POSSESSIVES and m.pos == "adjective"]


def without_possessives(model: CantoAnalysis) -> CantoAnalysis:
    """The same without the rows of this stage."""
    model = deepcopy(model)
    canto = dc.Canto(model.source.canticle, model.source.number, model.source.lines(), model)
    for coord in set(positions(canto)) & {row.coord for row in model.coref_rows()}:
        model.set_coref(coord, None)
    return model


class Possessives(Subjects):
    """The questions of a canto. None depends on the answer to another."""

    fixed = (Option(ANYONE, "anyone, or someone who is not named"),
             Option(NONE, "the answer is not in this list"))

    def ask(self) -> Iterator[Question]:
        for coord in positions(self.canto):
            yield self._question(dc.Mention(*map(int, coord.split("."))))

    def _options(self, mention: dc.Mention) -> tuple[Option, ...]:
        lemma = self.index.morph_idx[mention.pos].lemma
        if lemma not in SHARED:
            return super()._options(mention)
        first, seen = [], set()
        for node, text in self._companies(mention, lemma):
            who = self._together(node)
            key = frozenset(f.id for f in who.figures), who.others
            if not who.status and key not in seen:
                seen.add(key)
                first.append(Option(node, text.format(who)))
        found, held = self._found(mention)
        groups = {key: words for key, words in found.items() if key not in seen and (
            key[1] or len(key[0]) > 1 or any(self.frame.is_plural(m) for m in words))}
        return (*first, *self._ranked(groups, held, mention.line), _MANKIND, self.fixed[-1])

    def _companies(self, mention: dc.Mention, lemma: str) -> list[tuple[str, str]]:
        """Those among whom the speaker (*nostro*) or the listener (*vostro*) is, as targets."""
        quote = self.canto.enclosing_quote(mention.pos)
        travellers = TRAVELLERS, "{}"
        if quote is None:
            return [travellers, (f"{NARRATOR} {OTHERS}", "{}, who are not named: his people, city or language")] if lemma == "nostro" else []
        speaker, addressee = (f"{role}:{quote.quote_id}" for role in ("speaker", "addressee"))
        if lemma == "vostro":
            return [(addressee, "{}, who is spoken to here"),
                    (f"{addressee} {OTHERS}", "{}, who are not named: the people, city or company of the one spoken to here")]
        return [(f"{speaker} {addressee}", "{}: the one who speaks here and the one spoken to"),
                (speaker, "{}, who speaks here"),
                (f"{speaker} {OTHERS}", "{}, who are not named: the people, city or company of the one who speaks here"),
                travellers]

    def _together(self, target: str) -> Referent:
        """Whom a target of one or more words means."""
        found = [Referent((Figure(node, "", _LABELS[node]),)) if node in _LABELS else self.reading.referent(node)
                 for node in target.split() if node != OTHERS]
        figures = tuple(dict.fromkeys(f for who in found for f in who.figures))
        status = "" if figures else next((who.status for who in found if who.status), "")
        return Referent(figures, OTHERS in target.split() or any(who.others for who in found), status)

    def _joined(self, found: dict[tuple, list[dc.Mention]], held: set[tuple]) -> list[Option]:
        """Words joined by *e*, all of them together: *Guido o d'Alessandro o di lor frate*."""
        groups: dict[tuple[int, int], list[dc.Mention]] = {}
        for m in sorted(m for mentions in found.values() for m in mentions if not m.part):
            head = m.pos
            while (row := self.index.dep_idx[head]).deprel == "conj":
                head = row.head_line, row.head_token
            groups.setdefault(head, []).append(m)
        out = []
        for words in groups.values():
            who = [self.reading.referent(m) for m in words]
            key = frozenset(f.id for w in who for f in w.figures), any(w.others for w in who)
            if len(words) > 1 and key not in held:
                held.add(key)
                out.append(Option(" ".join(map(str, words)),
                                  "together: " + " and ".join(map(self._describe, words, who))))
        return out

    def same(self, *targets: str) -> bool:
        """Whether two targets, each one or more words, mean the same figures."""
        def whom(target: str) -> tuple[frozenset, bool, str]:
            if target.startswith("("):
                return frozenset(), False, target.strip("()")
            who = self._together(target)
            return frozenset(f.id for f in who.figures), who.others, who.status
        one, other = map(whom, targets)
        return one == other

    def _question(self, mention: dc.Mention) -> Question:
        return self._build(mention, f"owner:{mention}", "Possessor")

    def _owned(self, mention: dc.Mention) -> tuple[int, int] | None:
        """The noun it stands beside; none in *co' suoi*."""
        row = self.index.dep_idx[mention.pos]
        head = row.head_line, row.head_token
        beside = row.deprel.startswith("det") or row.deprel in ("amod", "nmod")
        return head if beside and head in self.index.morph_idx else None

    def _own(self, mention: dc.Mention) -> set[tuple[int, int]]:
        """What is owned is not its own owner."""
        return {mention.pos, self._owned(mention) or mention.pos}

    def _syntax(self, mention: dc.Mention) -> str:
        """What is owned, and the verb it belongs to with those who take part in that."""
        morph, owned = self.index.morph_idx, self._owned(mention)
        word = morph[mention.pos].word
        out = [f"What is owned: «{morph[owned].word}» ({owned[0]})." if owned else
               f"«{word}» stands without a noun."]
        out.append(_SAYS[morph[mention.pos].lemma].format(word))
        pos = owned or mention.pos
        while pos in self.index.dep_idx and pos not in self.predicates:
            row = self.index.dep_idx[pos]
            pos = row.head_line, row.head_token
        if pos in self.predicates:
            taking = self._taking(pos)
            out.append(f"It stands in the clause of «{morph[pos].word}» ({pos[0]})" + (f", with {taking}." if taking else "."))
        return "\n".join(out)
