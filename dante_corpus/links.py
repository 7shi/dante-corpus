"""Positions that syntax makes refer to the same thing, and the phrases a position could refer to.

Both views are derived when asked for and call no model. They say what the grammar
settles or offers. Who is meant is left to the reader: no phrase is judged to be a
person, and disagreement in gender or number is shown, not used to drop a phrase.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import cached_property
from typing import TYPE_CHECKING, NamedTuple

from . import skel as _skel
from .morph import FINITE_MOODS, is_verbal

if TYPE_CHECKING:
    from .api import Canto

Pos = tuple[int, int]
FIXED, DEFAULT = "fixed", "default"
CONTEXT_LINES = 9

_SPEAKER_LEMMAS = frozenset({"io", "tu", "noi", "voi", "mi", "ti", "ci", "vi", "me", "te", "ne"})
_DISTRIBUTIVE = frozenset({"ciascuno", "ognuno", "catuno", "uno", "altro", "quale", "quanto"})
_NOT_ASSERTED = frozenset({"non", "né", "come", "quasi", "se", "che", "quale", "chi"})
_IMPERSONAL = frozenset({"piacere", "convenire", "avvenire", "addivenire", "contingere",
                         "bisognare", "calere", "lecere"})
_CLAUSE_SUBJECT = frozenset({"parere", "essere"})  # impersonal with a clause: par che...
_AUXILIARY = ("aux", "aux:pass", "cop")


class Mention(NamedTuple):
    """A place in the verse that refers to something.

    `part` is empty for the word itself, `subj` for the unexpressed subject of the predicate
    there, and `0`, `1`... for a pronoun fused into the word, numbered as in `CaseSlot`.
    """
    line: int
    token: int
    part: str = ""

    @property
    def pos(self) -> Pos:
        return self.line, self.token

    def __str__(self):
        return f"{self.line}.{self.token}" + (f":{self.part}" if self.part else "")


@dataclass(frozen=True)
class Link:
    """`source` refers to what `target` refers to, by `rule`. A `default` link may be wrong."""
    source: Mention
    target: Mention
    rule: str
    status: str

    def to_dict(self) -> dict[str, str]:
        return {"source": str(self.source), "target": str(self.target),
                "rule": self.rule, "status": self.status}


@dataclass(frozen=True)
class Candidate:
    """A phrase a mention could refer to.

    `kind` is `noun`, `pronoun` or `relative`. `distance` counts lines back from the mention
    and is negative for a phrase after it. `roles` lists (role, predicate position) from the skeleton. `agreement` maps gender,
    number and person to True, False, or None when either side does not show the feature.
    """
    mention: Mention
    kind: str
    text: str
    distance: int
    roles: tuple[tuple[str, Pos], ...]
    agreement: dict[str, bool | None]

    def to_dict(self) -> dict[str, object]:
        return {"mention": str(self.mention), "kind": self.kind, "text": self.text,
                "distance": self.distance,
                "roles": [{"role": role, "predicate": f"{p[0]}.{p[1]}"} for role, p in self.roles],
                "agreement": self.agreement}


class Reference:
    """The indexes of one canto that both views need."""

    def __init__(self, canto: "Canto"):
        self.canto = canto
        self.morph = _skel.morph_index(canto.morph())
        self.dep = {(r.line, r.token): r for rows in canto.dep().values() for r in rows}
        self.kids = _skel.children_index(canto.dep())
        self.case = {(r.line, r.token): r.case for rows in canto.case().values() for r in rows}
        self.preds = {(t.line, t.token): t for t in canto.skel()}
        self.slots = {self._slot_mention(s): s for s in canto.case_slots()}
        self.roles: dict[Pos, list] = {}
        for pos, pred in self.preds.items():
            for a in pred.args:
                self.roles.setdefault((a.line, a.token), []).append((a.role, pos))
        self.kind = {pos: _skel.implicit_subject_kind(p, self.dep, self.kids, self.morph, self.case)
                     for pos, p in self.preds.items()}

    @staticmethod
    def _slot_mention(slot) -> Mention:
        return Mention(slot.line, slot.token, str(slot.slot_idx) if "+" in slot.pos else "")

    # --- Clauses ---------------------------------------------------------------------

    def host(self, pos: Pos) -> Pos:
        """The token that carries the clause in the tree: the predicate noun for its copula."""
        row = self.dep.get(pos)
        return (row.head_line, row.head_token) if row is not None and row.deprel == "cop" else pos

    def predicate(self, pos: Pos) -> Pos | None:
        """The skeleton predicate of the clause a token carries."""
        for k in self.kids.get(pos, ()):
            if k.deprel == "cop" and (k.line, k.token) in self.preds:
                return k.line, k.token
        return pos if pos in self.preds else None

    def subject(self, pred: Pos) -> Mention | None:
        """The one subject of a predicate, expressed or not. None for none, several or a verb."""
        found = [(a.line, a.token) for a in self.preds[pred].args if a.role == "subj"]
        if len(found) != 1:
            return None
        if found[0] != (0, 0):
            return None if is_verbal(self.morph[found[0]].pos) else Mention(*found[0])
        return Mention(*pred, "subj") if self.kind[pred] == "finite_pro_drop" else None

    # --- Features --------------------------------------------------------------------

    def features(self, mention: Mention) -> dict[str, str]:
        """Gender, number and person of a mention, empty where unknown."""
        if mention.part == "subj":
            pred = self.preds[mention.pos]
            values = _skel.pro_drop_features(pred, self.morph, self.kids).split()
            return {"gender": "", "number": next((v for v in values if v.endswith(".")), ""),
                    "person": next((v for v in values if v.isdigit()), "")}
        slot = self.slots.get(mention)
        if slot is not None and slot.is_relative and slot.antecedent:
            return self.features(Mention(*slot.antecedent))
        if slot is not None:
            found = {"gender": slot.gender, "number": slot.number, "person": slot.person}
        else:
            row = self.morph[mention.pos]
            found = {"gender": row.gender, "number": row.number, "person": row.person}
        if slot is None or slot.lemma not in _SPEAKER_LEMMAS:
            found["person"] = found["person"] or "3"
        return found

    def conjuncts(self, pos: Pos) -> tuple[Pos, ...]:
        return _skel.arg_conjuncts(_skel.SkelArg("", *pos), self.kids, self.morph)

    def agreement(self, a: Mention, b: Mention) -> dict[str, bool | None]:
        """Whether each feature agrees. The head of a coordination may stand for the whole
        group, so a plural agrees with it too and its gender proves nothing."""
        x, y = self.features(a), self.features(b)
        found = {k: x[k] == y[k] if x[k] and y[k] else None for k in x}
        for one, other in ((a, y), (b, x)):
            if not one.part and self.conjuncts(one.pos):
                if other["number"] == "pl.":
                    found["number"] = True
                    found["gender"] = None
        return found

    # --- Links -----------------------------------------------------------------------

    def links(self) -> tuple[Link, ...]:
        found = [*self._relatives(), *self._appositions(), *self._predicate_nouns(),
                 *self._reflexives(), *self._shared_subjects()]
        return tuple(sorted(found, key=lambda x: (x.source, x.target, x.rule)))

    def _relatives(self):
        for mention, slot in self.slots.items():
            if slot.is_relative and slot.antecedent:
                yield Link(mention, Mention(*slot.antecedent), "relative", FIXED)

    def _nominal(self, pos: Pos) -> bool:
        row = self.morph.get(pos)
        return row is not None and row.pos in ("noun", "proper noun", "pronoun")

    def _modified_by(self, pos: Pos, lemmas: frozenset[str]) -> bool:
        return any(self.morph[k.line, k.token].lemma in lemmas for k in self.kids.get(pos, ()))

    def _appositions(self):
        """Virgilio, dolcissimo patre. Not `l'uno... l'altro` or `ciascuno`, which divide a
        group, nor a comparison (`quasi rubin`)."""
        for pos, row in self.dep.items():
            head = row.head_line, row.head_token
            if (row.deprel == "appos" and self._nominal(pos) and self._nominal(head)
                    and not {self.morph[pos].lemma, self.morph[head].lemma} & _DISTRIBUTIVE
                    and not self._modified_by(pos, frozenset({"quasi", "come"}))):
                yield Link(Mention(*pos), Mention(*head), "apposition", FIXED)

    def _is_question(self, pos: Pos) -> bool:
        """Whether the first stop after `pos` is a question mark."""
        line, token = pos
        text = self.canto.line(line)
        rest = [text.text[text.token_spans[token - 1][2]:]]
        rest += [x.text for x in self.canto.lines()[line:line + CONTEXT_LINES]]
        stop = re.search(r"[.;!?]", "\n".join(rest))
        return stop is not None and stop[0] == "?"

    def _is_own_name(self, host: Pos, pos: Pos) -> bool:
        """Someone says their name. After `che` that is a statement as well."""
        row = self.morph[pos]
        return self.morph[host].pos == "proper noun" and (row.person, row.number) == ("1", "sg.")

    def _predicate_nouns(self):
        """io sarò tua guida. Only what is asserted: no negation, condition, wish, question
        or simile."""
        for pos, row in self.dep.items():
            host = row.head_line, row.head_token
            if (row.deprel != "cop" or pos not in self.preds or self.morph[pos].lemma != "essere"
                    or self.morph[host].pos not in ("noun", "proper noun")
                    or self.morph[pos].mood != "indicative"
                    or self._is_question(host)):
                continue
            subject = self.subject(pos)
            around = [k for p in (host, pos) for k in self.kids.get(p, ())]
            if self._is_own_name(host, pos):    # sappi ch'io fui Guido del Duca
                around = [k for k in around if k.deprel != "mark" or self.morph[k.line, k.token].lemma != "che"]
            if any(k.deprel in ("case", "mark") or self.morph[k.line, k.token].lemma in _NOT_ASSERTED
                   for k in around):
                continue
            if subject and (subject.part or self.morph[subject.pos].lemma not in ("quale", "chi")
                            or self.morph[subject.pos].pos == "relative pronoun"):
                yield Link(Mention(*host), subject, "predicate noun", FIXED)

    def _reflexives(self):
        """si, sé and the subject of their verb. A sé deeper in the clause may mean another
        participant (`se fortuna trova discorde a sé`, Par. 8:140), so that is a default."""
        for mention, slot in self.slots.items():
            if slot.lemma not in ("si", "sé") or slot.is_pleonastic and slot.case != "reflexive":
                continue
            pos, steps = mention.pos, 0
            if not (mention.part and is_verbal(self.morph[pos].pos)):
                while row := self.dep.get(pos):
                    pos = row.head_line, row.head_token
                    if pos not in self.morph:
                        break
                    if row.deprel not in _AUXILIARY:
                        steps += 1
                    if self.dep[pos].deprel not in _AUXILIARY and (
                            self.predicate(pos) or is_verbal(self.morph[pos].pos)):
                        break
            pred = self.predicate(self.host(pos))
            subject = pred and self.subject(pred)
            if subject and self.agreement(mention, subject)["person"] is not False:
                yield Link(mention, subject, "reflexive", FIXED if steps < 2 else DEFAULT)

    def _is_impersonal(self, pred: Pos) -> bool:
        lemma = self.morph[pred].lemma
        roles = {a.role for a in self.preds[pred].args}
        return self.features(Mention(*pred, "subj"))["person"] == "3" and (
            lemma in _IMPERSONAL
            or lemma in _CLAUSE_SUBJECT and "ccomp" in roles and "attr" not in roles)

    def _shared_subjects(self):
        """An unexpressed subject continues the subject of the clause it joins or depends on."""
        for pred, kind in self.kind.items():
            if kind != "finite_pro_drop" or self._is_impersonal(pred):
                continue
            row = self.dep.get(self.host(pred))
            if row is None or row.deprel not in ("conj", "advcl"):
                continue
            governor = self.predicate((row.head_line, row.head_token))
            subject = governor and self.subject(governor)
            source = Mention(*pred, "subj")
            if (subject and not (subject.part and self._is_impersonal(governor))
                    and all(self.agreement(source, subject)[k] for k in ("person", "number"))):
                yield Link(source, subject, "shared subject", DEFAULT)

    # --- Candidates ------------------------------------------------------------------

    def sentence(self, pos: Pos) -> Pos:
        """The root of the sentence around a token."""
        while (row := self.dep[pos]).head_line:
            pos = row.head_line, row.head_token
        return pos

    @cached_property
    def phrases(self) -> dict[Mention, tuple[str, str]]:
        """Every noun phrase and pronoun of the canto: mention -> (kind, text)."""
        found: dict[Mention, tuple[str, str]] = {}
        for pos, spans in _skel.np_head_spans(self.canto.np()).items():
            spans = [s for s in spans if not s.text.startswith("+")]
            if spans:
                found[Mention(*pos)] = "noun", max(spans, key=lambda s: s.end - s.start).text
        for mention, slot in self.slots.items():
            if slot.is_pleonastic or slot.is_adverbial:
                found.pop(mention, None)
                continue
            text = found[mention][1] if mention in found else (
                f"{slot.word} (+{slot.lemma})" if mention.part else slot.word)
            found[mention] = "relative" if slot.is_relative else "pronoun", text
        return dict(sorted(found.items()))

    def open_mentions(self, start: int = 1, end: int | None = None) -> tuple[Mention, ...]:
        """The pronouns and unexpressed subjects of finite verbs, in reading order."""
        found = [m for m, (kind, _) in self.phrases.items() if kind == "pronoun"]
        found += [Mention(*p, "subj") for p, k in self.kind.items() if k == "finite_pro_drop"]
        return tuple(sorted(m for m in found if start <= m.line and (end is None or m.line <= end)))

    def candidates(self, mention: Mention, lines: int = CONTEXT_LINES) -> tuple[Candidate, ...]:
        """The phrases of the same sentence and of the lines before, in verse order."""
        mention = Mention(*mention)
        root = self.sentence(mention.pos)
        return tuple(
            Candidate(other, kind, text, mention.line - other.line,
                      tuple(self.roles.get(other.pos, ())), self.agreement(mention, other))
            for other, (kind, text) in self.phrases.items()
            if other != mention and (0 <= mention.line - other.line <= lines and other < mention
                                     or self.sentence(other.pos) == root))
