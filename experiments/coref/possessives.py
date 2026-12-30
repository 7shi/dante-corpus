"""Whose something is, where a verse says *suo* or *loro*. Asked when the other positions of a canto have their rows.

These two agree with what is owned (*suo*) or do not change (*loro*), so the grammar does not show the owner. *Mio* and *tuo*
need no question: they are the speaker's and the listener's. The choices are those of `subjects.py`.
"""
from __future__ import annotations

from copy import deepcopy
from typing import Iterator

import dante_corpus as dc
from dante_corpus.analysis import CantoAnalysis
from dante_corpus.coref.frame import NARRATOR
from dante_corpus.coref.index import CantoIndex
from dante_corpus.coref.rows import ANYONE

from .questions import NONE, Option, Question
from .subjects import Subjects

LEMMAS = frozenset({"suo", "loro"})


def positions(canto: dc.Canto) -> list[str]:
    """`56.3` for each *suo* and *loro* that is an adjective. As a pronoun it has a row already."""
    index = CantoIndex(canto.canticle, canto.number, canto)
    return [f"{line}.{token}" for (line, token), m in sorted(index.morph_idx.items())
            if m.lemma in LEMMAS and m.pos == "adjective"]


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
        def figures(target: str) -> set[str]:
            if target == NARRATOR or target.startswith("("):
                return {target}
            return {f.id for node in target.split() for f in self.reading.referent(node).figures}
        one, other = map(figures, targets)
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
        out.append(f"«{word}» says that there is more than one owner." if morph[mention.pos].lemma == "loro" else
                   f"«{word}» agrees with what is owned, so its gender and number say nothing about the owner.")
        pos = owned or mention.pos
        while pos in self.index.dep_idx and pos not in self.predicates:
            row = self.index.dep_idx[pos]
            pos = row.head_line, row.head_token
        if pos in self.predicates:
            taking = self._taking(pos)
            out.append(f"It stands in the clause of «{morph[pos].word}» ({pos[0]})" + (f", with {taking}." if taking else "."))
        return "\n".join(out)
