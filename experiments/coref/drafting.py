"""Turn the groups of a `Frame` into the rows of the coreference view."""
from __future__ import annotations

from collections import defaultdict, deque

from dante_corpus.coref.frame import NARRATOR, SAME_NAME, TRAVELLERS, Node
from dante_corpus.coref.layer import Places, entity_name, node_of
from dante_corpus.coref.names import name_parts
from dante_corpus.coref.rows import (
    ANYONE, ANYWHERE, CLAUSE, NAME_SEPARATOR as _SEPARATOR, OTHERS, SELF, UNKNOWN, Row,
)

from .questions import Questions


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
    return sorted(rows, key=lambda r: places.order(node_of(r.coord)))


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
            own = "" if entity_name(frame, n) else name
            target = SELF if name or n in nouns or n in openers else UNKNOWN
            if n in nouns and n not in places.required and not own:
                continue                # a noun phrase stands for itself, by its own name if any
        rows.append(Row(str(n), places.word(n), target, own))
    return rows
