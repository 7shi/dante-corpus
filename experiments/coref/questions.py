"""One judgement per model call, asked over a `Frame`.

`Questions.ask()` yields the questions of a canto in reading order. Each is built from what the
answers before it settled, so the caller must `answer()` one before taking the next. A question
left unanswered leaves its group open. One answered "not in this list" is put off: its group counts
as a figure of its own until the rest of the range is read, and is then asked about once more if
there is anything new to choose; the options refused before are offered with the new ones.

`stage.py` puts them to a model, each in a call of its own.
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Iterator

import dante_corpus as dc
from dante_corpus import glossary as dc_glossary
from dante_corpus import quotes as dc_quotes

from dante_corpus.coref.frame import NARRATOR, TRAVELLERS, Frame, Node, parse_mention
from dante_corpus.coref.index import CantoIndex, CaseSlotItem, ProDropItem
from dante_corpus.coref.names import ARTICLE, fold_key, name_parts, same_name
from dante_corpus.coref.rows import ANYONE, ANYWHERE, CLAUSE, SELF
from dante_corpus.coref.tables import noun_kinds

PROMPTS_PATH = Path(__file__).with_name("QUESTIONS.md")


def _sections(path: Path) -> dict[str, str]:
    """The prompts by heading."""
    parts = re.split(r"^# (.+)$", path.read_text(encoding="utf-8"), flags=re.M)
    return {title.strip(): body.strip() for title, body in zip(parts[1::2], parts[2::2])}


PROMPTS = _sections(PROMPTS_PATH)
SCHEMA = "answers-v1"
CONTEXT, MARGIN = 9, 3
NONE = "(none)"
UNKNOWN_NAMES = frozenset({"unknown", "sconosciuto", "sconosciuta", "ignoto", "ignota"})

_FIXED_OPTIONS = {
    NONE: "the answer is not in this list",
    ANYONE: "anyone: no one in particular",
    CLAUSE: "no figure or thing: what a whole clause says, or nothing (impersonal)",
}
_PLACE_OPTIONS = {
    SELF: "a place it points out itself, which has no phrase or name",
    ANYWHERE: "no place in particular (here and there)",
    CLAUSE: "no place: a point in time, or in what is said or thought",
}
_ROLES = {"subj": "subject", "obj": "object", "iobj": "indirect object", "attr": "predicate"}
_NUMBER = {"sg.": "singular", "pl.": "plural"}
_GENDER = {"m.": "masculine", "f.": "feminine"}
_SINGLING = frozenset({"quello", "questo", "alcuno", "uno", "altro"})      # one out of several
_DEFINITE = frozenset({"il", "questo", "quello", "mio", "tuo", "suo", "nostro", "vostro", "loro"})
_PERSON = {"1": "1st person", "2": "2nd person", "3": "3rd person"}


@dataclass(frozen=True)
class Option:
    node: str                       # a mention, a role of `frame`, or a fixed option
    text: str
    members: tuple[str, ...] = ()   # the mentions the option stood for when it was offered


@dataclass(frozen=True)
class Question:
    id: str
    kind: str                       # Reference | We | You | Speaker | Addressee | Place | Identity | Subject | Possessor
    node: Node
    lines: tuple[int, int]          # verses shown
    at: tuple[int, int]             # verses the question is about
    options: tuple[Option, ...]
    values: dict[str, str]
    passage: str

    def prompt(self, passage: str | None = None) -> str:
        return PROMPTS[self.kind].format(
            passage=self.passage if passage is None else passage,
            options="\n".join(f"{letter(i)}. {o.text}" for i, o in enumerate(self.options)),
            **self.values)

    def heading(self) -> str:
        """The question alone, for the screen."""
        text = self.prompt(passage="").partition("Question: ")[2]
        question, _, rest = text.partition("\n\n")
        question = " ".join(question.split())
        if self.kind == "Identity":     # the words asked about follow as a list
            question += "\n" + rest.partition("\n\n")[0]
        return question

    def describe(self, choice: str) -> str:
        """An answer as the reader of the options sees it."""
        for index, option in enumerate(self.options):
            if option.node == choice:
                return f"{letter(index)}. {option.text}"
        return choice

    def allows(self, answer: str) -> bool:
        """Whether a stored answer still is one: a name, or an option on the list."""
        return (self.kind == "Identity" or any(o.node == answer for o in self.options)
                or self.kind == "Place" and answer[:1].isalpha())

    @property
    def digest(self) -> str:
        return hashlib.sha256((PROMPTS["System"] + "\n" + self.prompt()).encode()).hexdigest()[:16]


@dataclass(frozen=True)
class Reply:
    choice: str                     # node of the option, or the name given
    line: int


def letter(index: int) -> str:
    """A..Z, AA, AB..."""
    high, low = divmod(index, 26)
    return (chr(64 + high) if high else "") + chr(65 + low)


@lru_cache(maxsize=None)
def _named(category: str) -> tuple[str, ...]:
    """The names of a category in the whole poem, not only in the canto at hand."""
    return tuple(name for name, kind in dc_glossary.entity_glossary() if kind == category)


@lru_cache(maxsize=1)
def _groups() -> frozenset[str]:
    """Peoples, parties and orders."""
    return frozenset(map(fold_key, _named("GROUP")))


@lru_cache(maxsize=1)
def _places() -> frozenset[str]:
    """Names of places that are the name of nothing else."""
    others = {fold_key(n) for n, kind in dc_glossary.entity_glossary() if kind != "PLACE"}
    return frozenset(map(fold_key, _named("PLACE"))) - others


def persons(canto: dc.Canto) -> tuple[str, ...]:
    """The persons a canto names. A speaker may go on from the canto before."""
    return tuple(dict.fromkeys(e.canonical for e in canto.entities() if e.category == "PERSON"))


def _node(text: str) -> Node:
    return parse_mention(text) if text[0].isdigit() else text


class Questions:
    def __init__(self, adapter: CantoIndex, *, lines: tuple[int, int] | None = None,
                 before: tuple[str, ...] = ()):
        """`before` are the `persons` of the canto before, if it is there to be read."""
        self.adapter = adapter
        self.before = before
        self.canto = adapter.canto
        self.frame = Frame(adapter)
        last = self.canto.lines()[-1].no
        self.range = lines or (1, last)
        self.last = last
        self.clauses: set[dc.Mention] = set()
        self.anyone: set[dc.Mention] = set()
        self.anywhere: set[dc.Mention] = set()
        self.place_names: set[str] = set()      # also those that only describe (*mondo dei vivi*)
        self.contexts = {qc.span.quote_id: qc for qc in adapter.quote_contexts}
        self._first = {qid: self.canto.quote_tokens(qc.span)[0] for qid, qc in self.contexts.items()}
        self._replies: dict[str, Reply] = {}

    # --- Order -----------------------------------------------------------------------

    def _in_range(self, first: int, last: int) -> bool:
        return first <= self.range[1] and last >= self.range[0]

    def ask(self) -> Iterator[Question]:
        """Every open question, in reading order; the subject of an inquit comes before its quote."""
        items: dict[tuple, tuple[str, Node]] = {}
        for m in self.frame.slots:
            if self._in_range(m.line, m.line) and m not in self.frame.impersonal:
                items[(*m.pos, 3, m.part)] = "slot", m
        for m in self.frame.places:
            if self._in_range(m.line, m.line):
                items[(*m.pos, 3, m.part)] = "place", m
        for qid, qc in self.contexts.items():
            if not self._in_range(qc.span.start_line, qc.span.end_line):
                continue
            first = self._first[qid]
            for m in self._inquit_slots(qc):
                items.pop((*m.pos, 3, m.part), None)
                items[(*min(first, m.pos), 0, *m.pos, m.part)] = "slot", m
            items[(*first, 1, qid)] = "speaker", f"speaker:{qid}"
            items[(*first, 2, qid)] = "addressee", f"addressee:{qid}"
        asked: set[Node] = set()
        put_off: list[tuple[Callable, Node, dict[str, tuple[str, ...]]]] = []
        for _, (kind, node) in sorted(items.items(), key=lambda x: x[0]):
            if node in asked or self.frame.is_settled(node):
                continue
            asked.add(node)
            build = {"slot": self._slot_question, "speaker": self._speech_question,
                     "place": self._place_question, "addressee": self._speech_question}[kind]
            question = build(node, False)
            if question is None:
                continue
            yield question
            reply = self._replies.get(question.id)
            if reply and reply.choice == NONE and kind != "place":
                self.frame.decide(node)
                put_off.append((build, node, {o.node: o.members for o in question.options}))
        again: set[Node] = set()
        for build, node, shown in put_off:
            if self.frame.root(node) in again:      # one answer serves the whole group
                continue
            if question := build(node, True, shown):
                yield question
            again.add(self.frame.root(node))
        self.frame.join_parties()
        yield from self._identities()

    def _id(self, kind: str, node: Node) -> str:
        return {"slot": f"ref:{node}", "place": f"place:{node}"}.get(kind, str(node))

    def _inquit_slots(self, qc) -> list[dc.Mention]:
        found = []
        for x in qc.frame.elliptical_speakers:
            found += [dc.Mention(*x.speaker), *(dc.Mention(*p) for p in x.addressees)]
        for x in qc.frame.verbal_inquits:
            found += [dc.Mention(*p) if p != (0, 0) else dc.Mention(*x.predicate, "subj")
                      for p in x.subjects]
            found += [dc.Mention(*p) for p in x.addressees]
        return [m for m in found if m in self.frame.slots]

    # --- Answers ---------------------------------------------------------------------

    def answer(self, question: Question, reply: Reply) -> None:
        self._replies[question.id] = reply
        frame = self.frame
        if question.kind == "Identity":
            if fold_key(reply.choice) in UNKNOWN_NAMES:
                pass
            elif self.is_proper(reply.choice):
                persons = (m.canonical for m in self.adapter.entities if m.category == "PERSON")
                frame.name(question.node, same_name(reply.choice, frame.names.values(), persons))
            else:
                frame.name(question.node, reply.choice, merge=False)
        elif question.kind == "Place" and not any(o.node == reply.choice for o in question.options):
            if reply.choice != NONE and fold_key(reply.choice) not in UNKNOWN_NAMES:
                name = same_name(reply.choice, [*frame.names.values(), *_named("PLACE")])
                name = name if name != reply.choice else ARTICLE.sub("", name)
                self.place_names.add(name)
                frame.name(question.node, name)
        elif reply.choice == SELF:
            frame.openers.add(question.node)
            frame.add(question.node)
        elif reply.choice == ANYWHERE:
            self.anywhere.add(question.node)
            frame.decide(question.node)
        elif reply.choice == CLAUSE:
            self.clauses.add(question.node)
            frame.decide(question.node)
        elif reply.choice == ANYONE:
            self.anyone.add(question.node)
            frame.decide(question.node)
        elif reply.choice != NONE:
            frame.join(question.node, _node(reply.choice), question.id)

    def is_proper(self, name: str) -> bool:
        """Whether a name stands for one figure and not for a kind: every part is a figure of the
        corpus other than a group, or is written with capitals."""
        groups = _groups()
        single = {fold_key(m.canonical) for m in self.adapter.entities} - groups
        for part in name_parts(name):
            words = ARTICLE.sub("", part).split()
            if fold_key(part) in groups or fold_key(part) not in single and not (
                    words and words[0][:1].isupper() and words[-1][:1].isupper()):
                return False
        return True

    # --- Options ---------------------------------------------------------------------

    def _option(self, node: Node, near: int, note: str = "") -> tuple[tuple, Option]:
        frame = self.frame
        members = frame.members(node)
        mention = frame.shown(node, near)
        roles = sorted(n for n in members if isinstance(n, str))
        fixed = next((n for n in (NARRATOR, TRAVELLERS) if n in members), None)
        key = fixed or (mention if mention is not None else roles[0])
        order = (0,) if isinstance(key, str) else (1, *key)
        return order, Option(str(key), frame.describe(node, near) + note,
                             tuple(str(m) for m in frame.mentions(node)))

    def _options(self, found: dict[Node, str], near: int, *first: Option, extra: tuple[str, ...] = ()
                 ) -> tuple[Option, ...]:
        """Options in verse order, so that the right one has no fixed place."""
        ranked = sorted((self._option(node, near, note) for node, note in found.items()),
                        key=lambda x: x[0])
        given = {o.node for o in first}
        return (*first, *(o for _, o in ranked if o.node not in given),
                *(Option(k, _FIXED_OPTIONS[k]) for k in (*extra, NONE)))

    def _candidate_groups(self, mention: dc.Mention, wide: bool,
                          shown: dict[str, tuple[str, ...]],
                          skip: Callable[[dc.Mention], bool] = lambda m: False) -> dict[Node, str]:
        """Settled groups with a phrase near `mention`, each with the features no phrase of it
        shares. Wide: also the whole quote, and any figure met in the canto up to the end of the
        passage; nothing if every one was `shown` before and has not grown since."""
        frame = self.frame
        own = frame.root(mention)
        first, end = self._passage_lines(mention.line, mention.line)
        near = range(min(first, mention.line - 2 * CONTEXT) if wide else mention.line - CONTEXT,
                     self.last + 1)
        differs: dict[Node, set[str]] = {}
        for c in self.canto.candidates(mention, lines=mention.line if wide else CONTEXT):
            root = frame.root(c.mention)
            if root == own or skip(c.mention) or not frame.is_settled(root):
                continue
            if c.mention in frame.impersonal or set(frame.mentions(root)) & self.clauses:
                continue
            if c.mention.line not in near and not self._is_figure(root):
                continue
            wrong = {k for k, same in c.agreement.items() if same is False}
            differs[root] = differs[root] & wrong if root in differs else wrong
        for m in frame.slots if wide else ():       # a figure that only later verses bring in
            root = frame.root(m)
            if (mention.line <= m.line <= end and root != own and root not in differs and not skip(m)
                    and frame.is_settled(root)
                    and not set(frame.mentions(root)) & (self.clauses | frame.impersonal)):
                differs[root] = set()
        if wide and all(self._was_shown(root, shown) for root in differs):
            return {}
        return {root: f" [differs in {', '.join(sorted(x))}]" if x else ""
                for root, x in differs.items()}

    def _was_shown(self, node: Node, shown: dict[str, tuple[str, ...]]) -> bool:
        """Whether an earlier list had this group with all it holds now."""
        now = {str(m) for m in self.frame.mentions(node) if m not in self.frame.places}
        root = self.frame.root(node)
        return any(k not in _FIXED_OPTIONS and now <= set(members)
                   and root in (self.frame.root(_node(k)), self.frame.root(_node(k.removeprefix("one:"))))
                   for k, members in shown.items())

    def _is_figure(self, node: Node) -> bool:
        """Named, taken up by a pronoun, or a party of a quote."""
        members = self.frame.members(node)
        return self.frame.root(node) in self.frame.names or any(
            isinstance(m, str) or m in self.frame.slots for m in members)

    # --- Reference -------------------------------------------------------------------

    def _slot_question(self, mention: dc.Mention, wide: bool, shown={}) -> Question | None:
        frame = self.frame
        item = frame.slots[mention]
        person, number, gender = self._features(item)
        qid = item.enclosing_quote_id
        call = frame.calls.get(mention)
        if call and frame.root(call) == frame.root(f"addressee:{qid}"):
            frame.join(mention, f"addressee:{qid}", "party of the quote")
            return None
        kind, first = "Reference", []
        if number == "pl." and person in ("1", "2"):
            kind = "We" if person == "1" else "You"
            if qid and person == "2" and frame.is_settled(f"addressee:{qid}") \
                    and frame.is_plural(f"addressee:{qid}"):
                frame.join(mention, f"addressee:{qid}", "you of the quote")
                return None
            first = self._plural_options(person, qid, mention.line)
        found = self._candidate_groups(mention, wide, shown)
        if wide and not found:
            return None
        if kind != "Reference":     # a noun never agrees in person with we or you
            found = dict.fromkeys(found, "")
        lines = self._passage_lines(mention.line, mention.line)
        options = self._options(found, mention.line, *first,
                                extra=() if kind != "Reference" else (ANYONE,) if number == "pl."
                                else (ANYONE, CLAUSE))
        if kind == "Reference" and number == "sg." and getattr(item, "lemma", "") in _SINGLING:
            options = self._singled(options)
        return self._question(
            self._id("slot", mention) + (":wide" if wide else ""), kind, mention, lines,
            (mention.line, mention.line), options,
            target=self._target(mention, item), line=mention.line, mark=mention.pos,
            syntax=self._syntax(mention, item, (person, number, gender)))

    def _singled(self, options: tuple[Option, ...]) -> tuple[Option, ...]:
        """*Quel dinanzi* is one of the two, not the two. A group gives one such member only,
        since the first and the other would be joined."""
        taken = {o.node for o in options} | set(self.frame.nodes())
        return tuple(
            Option(f"one:{o.node}", "one of " + o.text.partition(" [differs in ")[0], o.members)
            if o.node[0].isdigit() and self.frame.is_plural(_node(o.node)) and f"one:{o.node}" not in taken
            and not o.node.partition(":")[2] else o for o in options)

    def _plural_options(self, person: str, qid: str | None, near: int) -> list[Option]:
        frame = self.frame
        if qid is None:
            if person == "2":
                return []
            nodes = [TRAVELLERS, NARRATOR]
        elif person == "1":
            nodes = [f"both:{qid}", f"speaker:{qid}", TRAVELLERS]     # Virgilio speaks for Dante too
        else:
            nodes = [f"addressee:{qid}"]
            if frame.root(nodes[0]) != frame.root(NARRATOR):
                nodes.append(f"with:{qid}")
            nodes.append(TRAVELLERS)
        found = []
        for node in nodes:
            role, _, rest = node.partition(":")
            needs = {"both": ("speaker", "addressee"), "with": ("addressee",)}.get(role)
            if all(frame.is_settled(f"{r}:{rest}") for r in needs) if needs else (
                    node in (NARRATOR, TRAVELLERS) or frame.is_settled(node)):
                frame.add(node)
                found.append(Option(node, frame.describe(node, near),
                                    tuple(str(m) for m in frame.mentions(node))))
        if qid:     # those one of whom speaks or is spoken to, however far back they were named
            role, words = ("speaker", "the speaker") if person == "1" else ("addressee", "the one spoken to")
            own = frame.root(f"{role}:{qid}")
            ones = [n for n in frame.nodes() if isinstance(n, str) and n.startswith("one:")]
            for n in sorted(ones, key=lambda n: (frame.root(n) != own, parse_mention(n[4:]))):
                o = self._option(parse_mention(n[4:]), near)[1]
                who = words if frame.root(n) == own else self._speaker_of(n)
                if who and o.node not in {x.node for x in found}:
                    found.append(Option(o.node, f"{o.text}, of whom {who} is one", o.members))
        return found

    def _speaker_of(self, node: Node) -> str:
        """The party of an earlier quote, who may be the one of this quote under another name."""
        spans = sorted((self.contexts[n.partition(":")[2]].span.start_line,
                        self.contexts[n.partition(":")[2]].span.end_line)
                       for n in self.frame.members(node) if isinstance(n, str) and n.startswith("speaker:"))
        return "the speaker of lines {}–{}".format(*spans[-1]) if spans else ""

    @staticmethod
    def _features(item: CaseSlotItem | ProDropItem) -> tuple[str, str, str]:
        if isinstance(item, ProDropItem):
            parts = item.features.split()
            return (next((p for p in parts if p.isdigit()), ""),
                    next((p for p in parts if p.endswith(".")), ""), "")
        return item.person, item.number, item.gender

    def _word(self, mention: dc.Mention) -> str:
        return self.canto.line(mention.line).tokens[mention.token - 1]

    def _target(self, mention: dc.Mention, item) -> str:
        word = self._word(mention)
        if mention.part == "subj":
            return f"the unexpressed subject of «{word}»"
        return f"the pronoun «{item.lemma}» in «{word}»" if mention.part else f"«{word}»"

    def _syntax(self, mention: dc.Mention, item, features: tuple[str, str, str]) -> str:
        person, number, gender = features
        words = [x for x in (_PERSON.get(person), _GENDER.get(gender), _NUMBER.get(number)) if x]
        out = [f"Form: {', '.join(words)}."] if words else []
        if mention.part != "subj":
            uses = [] if mention.part else self.adapter.skel_uses.get(mention.pos, [])
            for role, pred in uses[:2]:
                name = _ROLES.get(role) or (f"complement with «{role[4:]}»" if role.startswith("obl:")
                                            else "complement")
                out.append(f"It is the {name} of «{pred.word}» ({pred.coord[0]}).")
        else:
            args = [f"{_ROLES.get(a.role, a.role)} «{a.head.np_text or a.head.word}» ({a.head.line})"
                    for a in self.adapter.skel_item_by_pos[mention.pos].args if not a.is_implicit]
            if args:
                out.append(f"With the same verb: {'; '.join(args)}.")
        others = [self._target(m, self.frame.slots[m]) + f" ({m.line})"
                  for m in self.frame.mentions(mention) if m != mention and m in self.frame.slots]
        if others:
            out.append("By the syntax it is the same as " + ", ".join(others[:5]) + ".")
        return "\n".join(out)

    # --- Places ----------------------------------------------------------------------

    def _here_and_there(self, mention: dc.Mention) -> bool:
        """*di qua, di là*: no place in particular."""
        line, token = mention.pos
        lemmas = [self.adapter.morph_idx[line, t].lemma if (line, t) in self.adapter.morph_idx else ""
                  for t in range(token - 3, token + 3)]
        return lemmas[2:] == ["di", "qua", "di", "là"] or lemmas[:4] == ["di", "qua", "di", "là"]

    def _place_question(self, mention: dc.Mention, wide: bool, shown={}) -> Question | None:
        """Which place *qui*, *là* or *quivi* means: a phrase for a thing, a place named earlier in
        the canto, or an earlier adverb. What has no phrase is answered with a name."""
        frame, near = self.frame, mention.line
        if self._here_and_there(mention):
            self.anywhere.add(mention)
            frame.decide(mention)
            return None
        lines = self._passage_lines(near, near)
        found: dict[Node, str] = {}
        for c in self.canto.candidates(mention, lines=CONTEXT):
            if c.kind == "noun" and self._may_be_place(c.mention):
                found.setdefault(frame.root(c.mention), "")
        for pos, entity in self.adapter.entity_head_ref.items():
            m = dc.Mention(*pos)
            if entity.category == "PLACE" and m.line <= near and m in frame.phrases:
                found.setdefault(frame.root(m), "")
        for m in frame.places:
            if lines[0] <= m.line and m < mention and frame.is_settled(m) and not {m} & (self.clauses | self.anywhere):
                found.setdefault(frame.root(m), "")
        found.pop(frame.root(mention), None)
        options = [*self._options(found, near)[:-1], *(Option(k, v) for k, v in _PLACE_OPTIONS.items())]
        return self._question(self._id("place", mention), "Place", mention, lines, (near, near), options,
                              target=f"«{frame.text(mention)}»", line=near, mark=mention.pos)

    def _may_be_place(self, mention: dc.Mention) -> bool:
        """Any thing. Persons, creatures and those who act or speak are left out."""
        frame, root = self.frame, self.frame.root(mention)
        if self.adapter.morph_idx[mention.pos].pos not in ("noun", "proper noun"):
            return False
        name = frame.names.get(root)
        if name and any(name == m.canonical and m.category in ("PERSON", "DEITY", "CREATURE", "GROUP")
                        for m in self.adapter.entities):
            return False
        return mention not in frame.descriptions and not any(
            isinstance(n, str) or noun_kinds().get(self.adapter.morph_idx[n.pos].lemma)
            for n in frame.members(root) if isinstance(n, str) or frame.is_noun(n))

    # --- Speech ----------------------------------------------------------------------

    def _speech_question(self, node: str, wide: bool, shown={}) -> Question | None:
        frame = self.frame
        role, _, qid = node.partition(":")
        span = self.contexts[qid].span
        first = self._first[qid]
        inside = frozenset(self.canto.quote_tokens(span))
        called = set(self.contexts[qid].frame.vocatives) if role == "addressee" else set()
        found = {r: "" for r in self._candidate_groups(
            dc.Mention(*first), wide, shown, lambda m: m.pos in inside and m.pos not in called)}
        found.pop(frame.root(node), None)
        if wide and not found:
            return None
        earlier = [q for q in self.contexts if self._first[q] < first
                   and first not in self.canto.quote_tokens(self.contexts[q].span)]
        for n in (NARRATOR, *(f"{r}:{q}" for q in earlier[-1:] for r in ("speaker", "addressee"))):
            if frame.is_settled(n) and frame.root(n) != frame.root(node):
                found.setdefault(frame.root(n), "")
        speaker = frame.root(f"speaker:{qid}")
        extra: list[Option] = []
        if role == "addressee" and frame.is_settled(speaker):
            found.pop(speaker, None)
        options = list(self._options(found, span.start_line))
        alone = any(x.quote_party == role and self._features(x)[1] == "sg." for m in frame.mentions(node)
                    if (x := frame.slots.get(m)))   # an *io* or *tu* in the quote: not a whole group
        for i in range(len(options) - 2, -1, -1):  # one member of a group, after the whole group
            o = options[i]
            if (o.node[0].isdigit() and frame.is_plural(_node(o.node))
                    and f"one:{o.node}" not in {x.node for x in options}):
                options[i:i + 1] = ([] if alone else [o]) + [
                    Option(f"one:{o.node}", "one of " + o.text, o.members)]
        if role == "addressee" and frame.is_settled(speaker):
            extra = [Option(f"speaker:{qid}", "the speaker, talking to themselves",
                            tuple(str(m) for m in frame.mentions(speaker)))]
        options[-1:-1] = extra
        words = [self.canto.line(l).tokens[t - 1] for l, t in self.canto.quote_tokens(span)[:4]]
        lines = (max(1, span.start_line - CONTEXT), min(self.last, span.end_line + MARGIN))
        return self._question(
            node + (":wide" if wide else ""), role.capitalize(), node, lines,
            (span.start_line, span.end_line), tuple(options), target=f"«{' '.join(words)}…»",
            line=span.start_line, end=span.end_line)

    # --- Identity --------------------------------------------------------------------

    def _identities(self) -> Iterator[Question]:
        frame = self.frame
        wanted: dict[Node, dc.Mention] = {}
        nodes = [m for m in sorted(frame.slots) if self._in_range(m.line, m.line)]
        nodes += [f"{r}:{q}" for q, c in self.contexts.items() for r in ("speaker", "addressee")
                  if self._in_range(c.span.start_line, c.span.end_line)]
        nodes += [m for m in frame.phrases if self._in_range(m.line, m.line) and self._is_someone(m)]
        for node in nodes:
            root = frame.root(node)
            mentions = frame.mentions(node)
            fixed = [n for n in frame.members(node) if isinstance(n, str)
                     and (n in (NARRATOR, TRAVELLERS) or n.startswith(("both:", "with:")))]
            if (root in wanted or root in frame.names or fixed or not frame.is_settled(root)
                    or set(mentions) & (self.clauses | self.anyone | frame.impersonal)
                    or set(mentions) & frame.similes and not any(map(frame.is_noun, mentions))):
                continue
            own = [m for m in mentions if m in frame.slots or m in frame.phrases]
            wanted[root] = own[0] if own else node
        for node in sorted(wanted.values(), key=self._line):       # stable: as listed within a line
            if frame.root(node) in frame.names:
                continue
            yield self._identity_question(node)

    def _is_someone(self, m: dc.Mention) -> bool:
        """A definite person whom no pronoun takes up: *al mio segnor*, *quel che s'appiattò*."""
        frame, row = self.frame, self.adapter.morph_idx[m.pos]
        if m.part or not frame.is_noun(m) or m in frame.descriptions or frame.in_simile(m.pos):
            return False
        dep = self.adapter.dep_idx[m.pos]
        if any((e.start_line, e.start_token) <= (dep.head_line, dep.head_token) <= (e.end_line, e.end_token)
               and (e.start_line, e.start_token) < m.pos <= (e.end_line, e.end_token)
               for e in self.adapter.entities if e.mention_type == "proper" and e.category == "PERSON"):
            return False            # a part of a name: Guido *del Duca*
        kids = {lemma for k in self.adapter.kids_idx.get(m.pos, ())      # *del duca*: di+il
                for lemma in self.adapter.morph_idx[k.line, k.token].lemma.split("+")}
        return "RELCL_HEAD" in row.note or noun_kinds().get(row.lemma) == "person" and bool(kids & _DEFINITE)

    def _identity_question(self, node: Node) -> Question:
        frame = self.frame
        rows = []
        for m in frame.mentions(node):
            if frame.phrases.get(m, ("",))[0] == "relative":
                continue
            text = f"«{frame.text(m)}»" if m in frame.phrases else f"the subject of «{self._word(m)}»"
            rows.append(f"- {text} ({m.line})")
        rows += [f"- {frame.describe(n, 1)}" for n in frame.members(node)
                 if isinstance(n, str) and n.startswith("one:")]
        rows += [f"- {'speaker of' if n.startswith('speaker') else 'spoken to in'} the quote that "
                 f"starts in line {self._line(n)}" for n in frame.members(node)
                 if isinstance(n, str) and n.startswith(("speaker:", "addressee:"))]
        names = sorted({m.canonical: m.start_line for m in reversed(self.adapter.entities)
                        if m.category in ("PERSON", "DEITY", "CREATURE", "GROUP")}.items(),
                       key=lambda x: (x[1], x[0]))
        named = ", ".join(f"{n} ({line})" for n, line in names)
        members = frame.members(node)
        if any(isinstance(n, str) and n.startswith("speaker:") for n in members):
            if before := [n for n in self.before if n not in dict(names)]:
                named += f"\nThe canto before names: {', '.join(before)}"
        limits, told = {}, []       # what `parse_reply` sends back, and how the question says so
        if any(isinstance(n, str) and n.startswith("one:") for n in members):
            limits["single"] = "yes"
            told.append("They refer to one person: give a single name.")
        if any(frame.is_noun(m) and noun_kinds().get(self.adapter.morph_idx[m.pos].lemma) == "person"
               for m in frame.mentions(node)):
            limits["person"] = "yes"
            told.append("They refer to a person, not to a place.")
        lines = (1, self.last)
        at = self._line(node)
        return self._question(f"who:{node}", "Identity", node, lines, (at, at), (),
                              target="\n".join(rows[:12]), line=at, limits="".join(f"\n\n{x}" for x in told),
                              names=named, **limits)

    def _line(self, node: Node) -> int:
        """The line of a mention, or where the quote of a role starts."""
        return node.line if isinstance(node, dc.Mention) else self._first[node.partition(":")[2]][0]

    # --- Prompt text -----------------------------------------------------------------

    def _passage_lines(self, first: int, last: int) -> tuple[int, int]:
        """Nine verses before, the sentence, and a quote whole with three verses around it."""
        start, end = first - CONTEXT, max(last + MARGIN, self.canto.enclosing_unit_range(first, last)[1])
        for span, depth in dc_quotes.walk_quotes(self.canto.quotes()):
            if depth == 0 and span.start_line <= last and span.end_line >= first:
                start, end = min(start, span.start_line - MARGIN), max(end, span.end_line + MARGIN)
        return max(1, start), min(self.last, end)

    def _question(self, qid: str, kind: str, node: Node, lines, at, options, *, target: str,
                  mark: tuple[int, int] | None = None, facts: str | None = None, **values: Any) -> Question:
        verse = []
        for line in self.canto.lines()[lines[0] - 1:lines[1]]:
            text = line.text
            if mark and mark[0] == line.no:
                _, a, b = line.token_spans[mark[1] - 1]
                text = f"{text[:a]}[[{text[a:b]}]]{text[b:]}"
            verse.append(f"{line.no} {text}")
        title = f"{self.adapter.canticle.capitalize()}, canto {self.adapter.number}"
        passage = f"{title}, lines {lines[0]}–{lines[1]}:\n\n" + "\n".join(verse)
        for g in self.adapter.glossary.foreign(*lines):
            if g.use == "own":
                passage += f"\n\nLine {g.line} is not in Italian: «{g.text}» means \"{g.gloss_en}\"."
        if facts is None:
            facts = "" if kind == "Identity" else self._facts(lines, at, node)
        return Question(qid, kind, node, lines, at, tuple(options),
                        {"target": target, "facts": facts, "first": str(lines[0]), "last": str(lines[1]), **{k: str(v) for k, v in values.items()}},
                        passage)

    def _facts(self, lines: tuple[int, int], at: tuple[int, int], node: Node) -> str:
        """What is settled in the verses shown: parties of quotes, and pronouns just before."""
        frame = self.frame
        rows = []
        for qid, qc in self.contexts.items():
            if qc.span.start_line > lines[1] or qc.span.end_line < lines[0]:
                continue
            for role, verb in (("speaker", "spoken by"), ("addressee", "spoken to")):
                if frame.is_settled(f"{role}:{qid}"):
                    who = frame.describe(f"{role}:{qid}", at[0])
                    if role == "speaker":
                        who = re.sub(r"^the speaker of lines [^,]+, (?=one of)", "", who)
                    rows.append(f"- the quote of lines {qc.span.start_line}–{qc.span.end_line} is {verb} {who}")
        groups: dict[Node, list[dc.Mention]] = {}
        for m in sorted(frame.slots):
            root = frame.root(m)
            if (at[0] - CONTEXT <= m.line <= at[0] and frame.is_settled(m) and m not in self.clauses
                    and m not in frame.impersonal and m not in frame.openers
                    and frame.slots[m].quote_party is None and root != frame.root(NARRATOR)):
                groups.setdefault(root, []).append(m)
        for root, mentions in groups.items():
            words = ", ".join(self._target(m, frame.slots[m]) + f" ({m.line})" for m in mentions)
            if frame.shown(root, at[0]) not in mentions:
                rows.append(f"- {words}: {frame.describe(root, at[0])}")
        return "Already settled:\n" + "\n".join(rows) + "\n\n" if rows else ""


# --- Reading replies --------------------------------------------------------------------

_LINE_RE = re.compile(r"^\W*line\W*\s*(\d+)", re.I | re.M)
_ANSWER_RE = re.compile(r"^\W*answer\W*?[:：]\W*(.+?)\W*$", re.I | re.M)


def parse_reply(text: str, question: Question) -> tuple[Reply | None, str]:
    answers, lines = _ANSWER_RE.findall(text), _LINE_RE.findall(text)
    if not answers or not lines:
        return None, 'Give one line "Answer: ..." and one line "Line: ...".'
    line = int(lines[-1])
    if not question.lines[0] <= line <= question.lines[1]:
        return None, f"Line {line} is not among the verses {question.lines[0]}–{question.lines[1]}."
    if question.kind == "Identity":
        name = answers[-1].strip()
        if question.values.get("single") and len(name_parts(name)) > 1:
            return None, "These words refer to one person. Give the name of that one only."
        if question.values.get("person") and fold_key(name) in _places():
            return None, f"These words refer to a person, and {name} is a place."
        return Reply(name, line), ""
    if question.kind == "Place" and not re.match(r"(?:[A-Z]{1,2}|[a-z])(?!\w|['’])", answers[-1]):
        return Reply(answers[-1].strip("«» "), line), ""        # the name of the place
    found = re.match(r"([A-Za-z]{1,2})(?![A-Za-zÀ-ÿ])", answers[-1])
    letters = {letter(i): o.node for i, o in enumerate(question.options)}
    if not found or found[1].upper() not in letters:
        return None, f"The answer must be one letter from A to {letter(len(question.options) - 1)}."
    return Reply(letters[found[1].upper()], line), ""


# --- Files -----------------------------------------------------------------------------

def load_answers(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    if not rows or rows[0].get("schema") != SCHEMA:
        raise ValueError(f"{path} is not an {SCHEMA} file")
    return {r["id"]: r for r in rows[1:]}


def record(question: Question, reply: Reply) -> dict:
    return {"id": question.id, "kind": question.kind, "at": list(question.at),
            "options": [{"node": o.node, "text": o.text, "members": list(o.members)}
                        for o in question.options],
            "answer": reply.choice, "line": reply.line, "digest": question.digest}
