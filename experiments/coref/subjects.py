"""Who does what an infinitive or a gerund says. Asked when all other positions of a canto have their rows.

Italian leaves this subject out and the grammar shows no person, but a language without infinitives needs it, since it
translates them with a clause. The choices are the figures that the rows already tell apart, each by a word near the verb.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from typing import Iterator

import dante_corpus as dc
from dante_corpus.analysis import CantoAnalysis
from dante_corpus.coref.frame import NARRATOR, TRAVELLERS
from dante_corpus.coref.index import CantoIndex
from dante_corpus.coref.reading import Reading, Referent
from dante_corpus.coref.rows import ANYONE, CLAUSE, UNKNOWN

from .questions import CONTEXT, NONE, Option, Question, Questions, Reply

_FIXED = (Option(ANYONE, "anyone, or someone who is not named"),
          Option(CLAUSE, "no figure or thing: the verb is impersonal, or a whole clause is its subject"),
          Option(NONE, "the answer is not in this list"))
_ROLES = {"subj": "subject", "obj": "object", "iobj": "indirect object"}


def positions(canto: dc.Canto) -> list[str]:
    """`6.7:subj` for each infinitive and gerund whose subject the grammar does not give."""
    return [f"{line}.{token}:subj" for line, token in CantoIndex(canto.canticle, canto.number, canto).clause_subjects]


def without_subjects(model: CantoAnalysis) -> CantoAnalysis:
    """The same without the rows of this stage."""
    model = deepcopy(model)
    canto = dc.Canto(model.source.canticle, model.source.number, model.source.lines(), model)
    here, held = set(positions(canto)), {row.coord for row in model.coref_rows()}
    for coord in here & held:
        model.set_coref(coord, None)
    return model


class Subjects:
    """The questions of a canto. None depends on the answer to another."""

    fixed = _FIXED

    def __init__(self, canto: dc.Canto):
        self.canto = canto
        self.reading = Reading(canto)
        self.index, self.frame = self.reading.index, self.reading.frame
        self.range = 1, canto.lines()[-1].no
        self._text = Questions(self.index)      # the passage, as the other questions show it
        self.predicates = {(t.line, t.token): t for t in canto.skel()}
        self._replies: dict[str, tuple[str, str]] = {}

    def ask(self) -> Iterator[Question]:
        for pos in self.index.clause_subjects:
            yield self._question(dc.Mention(*pos, "subj"))

    def answer(self, question: Question, reply: Reply) -> None:
        self._replies[question.id] = str(question.node), UNKNOWN if reply.choice == NONE else reply.choice

    def rows(self) -> list[tuple[str, str]]:
        """Coordinate and target of what is answered."""
        return list(self._replies.values())

    # --- One question ----------------------------------------------------------------

    def _question(self, mention: dc.Mention) -> Question:
        return self._build(mention, f"doer:{mention}", "Subject")

    def _build(self, mention: dc.Mention, qid: str, kind: str) -> Question:
        near = mention.line
        lines = self._text._passage_lines(near, near)
        word = self.canto.line(near).tokens[mention.token - 1]
        return self._text._question(
            qid, kind, mention, lines, (near, near), self._options(mention),
            target=f"«{word}»", line=near, mark=mention.pos, syntax=self._syntax(mention),
            facts=self._speakers(lines))

    def _own(self, mention: dc.Mention) -> set[tuple[int, int]]:
        """What the verb takes as subject or object."""
        return {(term.line, term.token) for arg in self.index.skel_item_by_pos[mention.pos].args
                for term in (arg.head, *arg.conjuncts)}

    def _options(self, mention: dc.Mention) -> tuple[Option, ...]:
        """Everyone and everything meant from nine verses before to the end of the sentence, the parties of the
        quote, and Dante. What `_own` gives is offered only if another word means it too."""
        near = mention.line
        found, held = self._found(mention)
        options = self._ranked(found, held, near)
        first = []
        quote = self.canto.enclosing_quote(mention.pos)
        for node in (NARRATOR, *((f"speaker:{quote.quote_id}", f"addressee:{quote.quote_id}") if quote else ())):
            who = self.reading.referent(node) if node != NARRATOR else None
            key = (frozenset({NARRATOR}), False) if who is None else (frozenset(f.id for f in who.figures), who.others)
            if key in held or who is not None and who.status:
                continue
            held[key] = who
            first.append(Option(node, "Dante, who tells the story" if who is None or key[0] == {NARRATOR} else
                                f"{who}, who {'speaks here' if node.startswith('speaker') else 'is spoken to here'}"))
        return (*first, *options, *self._joined(found, set(held)), *self.fixed)

    def _found(self, mention: dc.Mention) -> tuple[dict[tuple, list[dc.Mention]], dict[tuple, Referent]]:
        """The words from nine verses before to the end of the sentence, by whom they mean."""
        near = mention.line
        end = self.canto.enclosing_unit_range(near, near)[1]
        own = self._own(mention)
        found: dict[tuple, list[dc.Mention]] = {}
        held: dict[tuple, Referent] = {}
        described = self.frame.descriptions
        slots = {m for m in self.frame.slots if m not in self.frame.phrases}
        for m in sorted({*self.frame.phrases, *slots}):
            if not near - CONTEXT <= m.line <= end or m.pos in own or m in described:
                continue
            if self.frame.phrases.get(m, ("",))[0] == "relative":
                continue
            referent = self.reading.referent(m)
            if referent is None or referent.status:
                continue
            key = frozenset(f.id for f in referent.figures), referent.others
            found.setdefault(key, []).append(m)
            held[key] = referent
        return found, held

    def _ranked(self, found: dict[tuple, list[dc.Mention]], held: dict[tuple, Referent], near: int) -> list[Option]:
        """One choice for each that is meant, in reading order, shown by the word nearest to the line."""
        ranked = []
        for key, mentions in found.items():
            shown = min(mentions, key=lambda m: (not self.frame.is_noun(m), m.line > near, abs(near - m.line), m))
            ranked.append((shown, Option(str(shown), self._describe(shown, held[key]))))
        options = []
        for _, option in sorted(ranked, key=lambda x: x[0]):       # *di brano in brano*: the same word twice in a verse
            before = sum(o.text.startswith(option.text) for o in options)
            options.append(replace(option, text=f"{option.text}, number {before + 1} in the verse") if before else option)
        return options

    def _joined(self, found: dict[tuple, list[dc.Mention]], held: set[tuple]) -> list[Option]:
        """More choices made of several words."""
        return []

    def _describe(self, mention: dc.Mention, referent: Referent) -> str:
        """`«noi» (106): Francesca da Rimini + Paolo Malatesta`"""
        text = (f"the subject of «{self.frame.text(mention)}» ({mention.line})" if mention.part == "subj" else
                f"«{self.frame.text(mention)}» ({mention.line})")
        ids = {f.id for f in referent.figures}
        if ids == {NARRATOR}:
            return f"{text}: Dante, who tells the story"
        if ids == {TRAVELLERS}:
            return f"{text}: Dante and those who travel with him"
        return text if str(referent) == text else f"{text}: {referent}"

    def _taking(self, pos: tuple[int, int], skip: tuple[str, ...] = ()) -> str:
        """Who takes part in what a verb says."""
        return ", ".join(f"{_ROLES[arg.role]} {who}" for arg, who in self.reading.arguments(self.predicates[pos])
                         if arg.role in _ROLES and arg.role not in skip and who is not None and not who.status)

    def _syntax(self, mention: dc.Mention) -> str:
        """The objects of the verb, and the verb it hangs on with those who take part in that."""
        out = []
        if own := self._taking(mention.pos, ("subj",)):
            out.append(f"It has: {own}.")
        pos = mention.pos
        for _ in range(4):              # past a verb joined by *e*, and nouns, to the verb that governs it
            row = self.index.dep_idx[pos]
            pos = row.head_line, row.head_token
            if pos not in self.index.dep_idx:
                break
            word = self.index.morph_idx[pos].word
            taking = self._taking(pos) if pos in self.predicates else ""
            out.append(f"It {'depends on' if len(out) < 2 else 'goes back to'} «{word}» ({pos[0]})" + (f", with {taking}." if taking else "."))
            if row.deprel != "conj":
                break
        return "\n".join(out)

    def _speakers(self, lines: tuple[int, int]) -> str:
        rows = []
        for span, _ in dc.walk_quotes(self.canto.quotes()):
            if span.start_line <= lines[1] and span.end_line >= lines[0]:
                speaker, addressee = self.reading.parties(span)
                rows.append(f"- the quote of lines {span.start_line}–{span.end_line} is spoken by {speaker} to {addressee}")
        return "Already settled:\n" + "\n".join(rows) + "\n\n" if rows else ""
