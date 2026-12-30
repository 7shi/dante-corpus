"""The rows of a canto as a whole: one for each position, with the word it takes up.

`check()` finds what cannot be right and what is worth reading, and `Figures` follows the targets to the figure a position ends in.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Iterable

import dante_corpus as dc

from .. import links as _links
from .frame import NARRATOR, TRAVELLERS, Frame, Node, parse_mention
from .index import CantoIndex
from .rows import ANYONE, ANYWHERE, CLAUSE, OTHERS, ROLES as _ROLES, SELF, UNKNOWN, Row

POSSESSIVES = frozenset({"suo", "loro", "nostro", "vostro"})       # *mio* and *tuo* are the speaker's and the listener's
_ALONE = frozenset({SELF, UNKNOWN, ANYONE, ANYWHERE, CLAUSE})


def node_of(coord: str) -> Node:
    return parse_mention(coord) if coord[:1].isdigit() else coord


def _head(target: str) -> str:
    """The position a target names: `one:80.5` is one of the figures of 80.5."""
    return target.removeprefix("one:")


class Places:
    """The positions of a canto: which need a row, where they stand, and which word is there."""

    def __init__(self, frame: Frame):
        self.frame, self.canto = frame, frame.canto
        self.first = {qc.span.quote_id: self.canto.quote_tokens(qc.span)[0]
                      for qc in frame.adapter.quote_contexts}
        self.required: set[Node] = {*frame.slots, *frame.places,
                                    *(f"{r}:{q}" for q in self.first for r in _ROLES)}
        # Whose something is. Asked for once the others are there, so a draft may have none of them yet.
        self.possessives: set[Node] = {dc.Mention(*pos) for pos, m in frame.adapter.morph_idx.items()
                                       if m.lemma in POSSESSIVES and m.pos == "adjective"}
        # The same for who does what an infinitive or a gerund says.
        self.clauses: set[Node] = {dc.Mention(*pos, "subj") for pos in frame.adapter.clause_subjects}

    def order(self, node: Node) -> tuple:
        if isinstance(node, dc.Mention):
            return (*node.pos, 2, node.part)
        role, _, qid = node.partition(":")
        return (*self.first[qid], _ROLES.index(role), qid)

    def word(self, node: Node) -> str:
        line, token = node.pos if isinstance(node, dc.Mention) else self.first[node.partition(":")[2]]
        return self.canto.line(line).tokens[token - 1]

    def exists(self, node: Node) -> bool:
        return node in self.required or node in self.frame.phrases


def entity_name(frame: Frame, node: Node) -> str:
    """The name `entity` gives the phrase that a position heads."""
    if not isinstance(node, dc.Mention) or node.part:
        return ""
    found = frame.adapter.entity_head_ref.get(node.pos)
    return found.canonical if found and node in frame.phrases else ""


# --- Reading -----------------------------------------------------------------------------

class Figures:
    """Who each position stands for, by following the targets of the rows."""

    def __init__(self, rows: Iterable[Row], frame: Frame):
        self.frame = frame
        self.rows = {r.coord: r for r in rows}
        self.cycles: list[str] = []
        self._of = {c: self._follow(c) for c in self.rows}
        self.names: dict[str, set[str]] = defaultdict(set)
        for coord, row in self.rows.items():
            self._name(coord, row.name)
        for coord in {*self.rows, *(t for r in rows for t in map(_head, r.targets))}:
            if coord[:1].isdigit():
                self._name(coord, entity_name(frame, parse_mention(coord)))

    def _name(self, coord: str, name: str) -> None:
        if name:
            self.names[self.end(coord)].add(name)

    def _follow(self, coord: str) -> str:
        seen = [coord]
        while (row := self.rows.get(coord)) and len(row.targets) == 1:
            to = row.target
            if to in _ALONE or to.startswith("one:"):
                break
            if to in seen:
                self.cycles.append(" -> ".join((*seen[seen.index(to):], to)))
                break
            seen.append(to)
            coord = to
        return coord

    def end(self, coord: str) -> str:
        """The position or role where the targets of `coord` lead."""
        return self._of.get(coord, coord)

    def describe(self, coord: str, _seen: frozenset = frozenset()) -> str:
        """`Virgilio`, `«cespuglio» (131)`, `one of «due» (115)`, `(clause)`."""
        end = self.end(coord)
        if end in (NARRATOR, TRAVELLERS):
            return end if not _seen else {NARRATOR: "Dante", TRAVELLERS: "Dante and his company"}[end]
        if names := self.names.get(end):
            return " / ".join(sorted(names))
        if end in _seen:
            return end
        row = self.rows.get(end)
        if row is not None and row.target in (UNKNOWN, ANYONE, ANYWHERE, CLAUSE):
            return row.target
        if row is not None and row.target.startswith("one:"):
            return "one of " + self.describe(_head(row.target), _seen | {end})
        if row is not None and len(row.targets) > 1:
            return " + ".join("others" if t == OTHERS else self.describe(t, _seen | {end}) for t in row.targets)
        if end[:1].isdigit():
            m = parse_mention(end)
            return f"«{self.frame.text(m)}» ({m.line})"
        return end


# --- Checking ----------------------------------------------------------------------------

def check(rows: list[Row], frame: Frame, names: Iterable[str] = ()) -> tuple[list[str], list[str]]:
    """What cannot be right, and what may be right but should be read. `names` are those in use."""
    places = Places(frame)
    errors, notes = [], []
    coords = [r.coord for r in rows]
    errors += [f"{c}: more than one row" for c in dict.fromkeys(coords) if coords.count(c) > 1]
    known = []
    for r in rows:
        try:
            node = node_of(r.coord)
        except ValueError:
            node = r.coord
        if (node not in places.required and node not in places.clauses and node not in places.possessives
                and not frame.is_noun(node)):
            errors.append(f"{r.coord}: no such position")
            continue
        known.append(node)
        if r.word != places.word(node):
            errors.append(f"{r.coord}: the word there is «{places.word(node)}», not «{r.word}»")
        errors += [f"{r.coord}: {why}" for why in _bad_target(r, places)]
    needed = places.required.union(*(later for later in (places.clauses, places.possessives) if later & set(known)))
    errors += [f"{n}: no row" for n in sorted(needed - set(known), key=places.order)]
    if not errors and known != sorted(known, key=places.order):
        errors.append("the rows are not in reading order")
    if errors:
        return errors, notes
    figures = Figures(rows, frame)
    errors += [f"{c}: a circle" for c in dict.fromkeys(figures.cycles)]
    errors += [f"{end}: two names, {' and '.join(sorted(found))}"
               for end, found in figures.names.items() if len(found) > 1]
    names, features = set(names), _links.Reference(frame.canto)
    for r, node in zip(rows, known):
        owner = node in places.possessives      # *suo* agrees with what is owned
        if r.target == UNKNOWN:
            notes.append(f"{r.coord} {r.word}: not known")
        notes += [f"{r.coord} {r.word}: the name {n} is not used elsewhere" for n in r.names if names and n not in names]
        if isinstance(node, dc.Mention) and not owner and len(r.targets) == 1 and r.target[:1].isdigit():
            a, b = features.features(node), features.features(parse_mention(r.target))
            wrong = [f"{k} {a[k]} / {b[k]}" for k in ("gender", "number") if a[k] and b[k] and a[k] != b[k]]
            if wrong:
                notes.append(f"{r.coord} {r.word} -> {r.target} {places.word(parse_mention(r.target))}: {', '.join(wrong)}")
        elif isinstance(node, dc.Mention) and not owner and len(r.targets) > 1 and features.features(node)["number"] == "sg.":
            notes.append(f"{r.coord} {r.word}: singular, with several targets")
    for q in places.first:
        a, b = (figures.end(f"{role}:{q}") for role in _ROLES)
        if a == b:
            notes.append(f"quote {q}: {figures.describe(a)} speaks to themselves")
    return errors, notes


def _bad_target(row: Row, places: Places) -> list[str]:
    targets = row.targets
    if not targets:
        return ["no target"]
    out = []
    for t in targets:
        if t in _ALONE or t == OTHERS:
            if (t == OTHERS) == (len(targets) == 1):
                out.append(f"{t} " + ("needs another target" if t == OTHERS else "must stand alone"))
            continue
        if t in (NARRATOR, TRAVELLERS):
            continue
        try:
            node = node_of(_head(t))
        except ValueError:
            node = None
        if node not in (NARRATOR, TRAVELLERS) and (node is None or not places.exists(node)):
            out.append(f"no such target: {t}")
        elif _head(t) == row.coord:
            out.append("its own target; write (self)")
    if row.name and (len(targets) > 1 or targets[0] not in (SELF, UNKNOWN) and not targets[0].startswith("one:")):
        out.append("a name belongs to the row the others point to")
    return out


def frame_of(canticle: str, canto: int) -> Frame:
    return Frame(CantoIndex(canticle, canto))


def lacks_clause_subjects(canto: dc.Canto) -> bool:
    """Whether the subjects of infinitives and gerunds, which a draft gets last, are still to come."""
    return {f"{line}.{token}:subj" for line, token in CantoIndex(canto.canticle, canto.number, canto).clause_subjects
            }.isdisjoint(row.coord for row in canto.coref())


def validate(canto: dc.Canto) -> list[str]:
    """What cannot be right in the rows the annotations of a canto hold."""
    return check(list(canto.coref()), Frame(CantoIndex(canto.canticle, canto.number, canto)))[0]
