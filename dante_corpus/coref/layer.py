"""The table of the layer: one row for each position, with the word it takes up.

`draft()` turns the groups of a `Frame` into rows, `load()` and `save()` read and write
`coref/<canticle>/NN.tsv`, `check()` finds what cannot be right and what is worth reading,
and `Figures` follows the targets to the figure a position ends in.
"""
from __future__ import annotations

import csv
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import dante_corpus as dc

from .. import links as _links
from .._paths import ROOT_DIR
from .frame import NARRATOR, SAME_NAME, TRAVELLERS, Frame, Node, parse_mention
from .index import CantoIndex
from .names import name_parts
from .questions import ANYONE, ANYWHERE, CLAUSE, SELF, Questions

LAYER_DIR = ROOT_DIR / "coref"
FIELDS = ("coord", "word", "target", "name")
UNKNOWN, OTHERS = "(unknown)", "(others)"
_ALONE = frozenset({SELF, UNKNOWN, ANYONE, ANYWHERE, CLAUSE})
_ROLES = ("speaker", "addressee")
_SEPARATOR = "; "


@dataclass(frozen=True)
class Row:
    coord: str              # `13.7`, `7.2:subj`, `59.2:0`, `speaker:5:88`
    word: str               # the word there; for a quote, its first
    target: str             # see `coref/README.md`; several are separated by a space
    name: str = ""          # who it is, where a name is known and `entity` does not give it here

    @property
    def targets(self) -> tuple[str, ...]:
        return tuple(self.target.split())

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(filter(None, self.name.split(_SEPARATOR)))


def layer_path(canticle: str, canto: int, root: Path = LAYER_DIR) -> Path:
    return Path(root) / canticle / f"{canto:02}.tsv"


def load(path: Path) -> list[Row]:
    with Path(path).open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError(f"{path}: the columns must be {', '.join(FIELDS)}")
        rows = list(reader)
    for number, row in enumerate(rows, start=2):
        if None in row or None in row.values():
            raise ValueError(f"{path}:{number}: needs {len(FIELDS)} columns")
    return [Row(**row) for row in rows]


def save(path: Path, rows: Iterable[Row]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text("".join("\t".join(x) + "\n" for x in (
        FIELDS, *((r.coord, r.word, r.target, r.name) for r in rows))), encoding="utf-8")
    temp.replace(path)


def _node(coord: str) -> Node:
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


# --- Drafting ----------------------------------------------------------------------------

def draft(questions: Questions) -> list[Row]:
    """The rows for what syntax and the answers given to `questions` settle."""
    frame = questions.frame
    places = Places(frame)
    for node in places.required:
        frame.add(node)
    near: dict[Node, list[Node]] = defaultdict(list)
    for a, b, why in frame.edges:
        if why != SAME_NAME:            # the name says it; no word points to the other
            near[a].append(b)
            near[b].append(a)
    rows: list[Row] = []
    seen: set[Node] = set()
    for start in frame.nodes():
        if start in seen:
            continue
        part, queue = [start], [start]
        seen.add(start)
        while queue:
            for n in near[queue.pop()]:
                if n not in seen:
                    seen.add(n)
                    part.append(n)
                    queue.append(n)
        rows += _rows_of(part, near, questions, places)
    return sorted(rows, key=lambda r: places.order(_node(r.coord)))


def _rows_of(part: list[Node], near: dict[Node, list[Node]], questions: Questions, places: Places) -> list[Row]:
    """The rows of positions that are joined word by word. Each points to the next one on the
    shortest way to a word or role that says who is meant."""
    frame = questions.frame
    name = frame.names.get(frame.root(part[0]), "")
    name = _SEPARATOR.join(name_parts(name)) if name and (
        name in questions.place_names or questions.is_proper(name)) else ""
    fixed: dict[Node, str] = {}
    for n in part:
        if n in questions.clauses or n in frame.impersonal:
            fixed[n] = CLAUSE
        elif n in questions.anyone:
            fixed[n] = ANYONE
        elif n in questions.anywhere:
            fixed[n] = ANYWHERE
        elif n in (NARRATOR, TRAVELLERS):
            fixed[n] = n
        elif isinstance(n, str) and n.startswith("both:"):
            fixed[n] = f"speaker:{n[5:]} addressee:{n[5:]}"
        elif isinstance(n, str) and n.startswith("with:"):
            fixed[n] = f"addressee:{n[5:]} {OTHERS}"
    dante = NARRATOR not in part and frame.root(part[0]) == frame.root(NARRATOR)    # by his name only
    ones = sorted(n for n in part if isinstance(n, str) and n.startswith("one:"))
    nouns = sorted(n for n in part if frame.is_noun(n) and n not in frame.descriptions)
    openers = sorted(n for n in part if n in frame.openers)
    listed = sorted((n for n in part if n in places.required), key=places.order)
    if fixed:
        ends: list[Node] = list(fixed)
    elif ones:
        ends = [*ones, *(nouns if name else ())]
    elif nouns:
        ends = nouns if name else nouns[:1]
    elif openers:
        ends = openers[:1]
    elif listed:
        ends = [min(listed, key=lambda n: (not isinstance(n, str), places.order(n)))]
    else:
        return []
    way: dict[Node, Node] = {}
    queue, seen = deque(ends), set(ends)
    while queue:
        n = queue.popleft()
        for x in near[n]:
            if x not in seen:
                seen.add(x)
                way[x] = n
                queue.append(x)
    shown = {n for n in part if n in places.required or n in nouns}
    first_of: dict[Node, Node] = {}     # one:80.5 -> the first position that is that one
    rows = []
    for n in sorted(shown, key=places.order):
        to = way.get(n)
        while to is not None and to not in shown and to not in fixed and to not in ones:
            to = way.get(to)
        own = ""
        if n in fixed:
            target = fixed[n]
        elif to in fixed and to not in shown:
            target = fixed[to]
        elif to in ones and first_of.setdefault(to, n) == n:
            target, own = to, name
        elif to is not None:
            target = str(first_of.get(to, to))
        elif dante:
            target = NARRATOR
        else:
            own = "" if _entity(frame, n) else name
            target = SELF if name or n in nouns or n in openers else UNKNOWN
            if n in nouns and n not in places.required and not own:
                continue                # a noun phrase stands for itself, by its own name if any
        rows.append(Row(str(n), places.word(n), target, own))
    return rows


def _entity(frame: Frame, node: Node) -> str:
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
                self._name(coord, _entity(frame, parse_mention(coord)))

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
            return end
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
            node = _node(r.coord)
        except ValueError:
            node = r.coord
        if node not in places.required and not frame.is_noun(node):
            errors.append(f"{r.coord}: no such position")
            continue
        known.append(node)
        if r.word != places.word(node):
            errors.append(f"{r.coord}: the word there is «{places.word(node)}», not «{r.word}»")
        errors += [f"{r.coord}: {why}" for why in _bad_target(r, places)]
    errors += [f"{n}: no row" for n in sorted(places.required - set(known), key=places.order)]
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
        if r.target == UNKNOWN:
            notes.append(f"{r.coord} {r.word}: not known")
        notes += [f"{r.coord} {r.word}: the name {n} is not used elsewhere" for n in r.names if names and n not in names]
        if isinstance(node, dc.Mention) and len(r.targets) == 1 and r.target[:1].isdigit():
            a, b = features.features(node), features.features(parse_mention(r.target))
            wrong = [f"{k} {a[k]} / {b[k]}" for k in ("gender", "number") if a[k] and b[k] and a[k] != b[k]]
            if wrong:
                notes.append(f"{r.coord} {r.word} -> {r.target} {places.word(parse_mention(r.target))}: {', '.join(wrong)}")
        elif isinstance(node, dc.Mention) and len(r.targets) > 1 and features.features(node)["number"] == "sg.":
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
            node = _node(_head(t))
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
