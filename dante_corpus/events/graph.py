"""The graph of figures: who does something that concerns whom, with the verb, its contexts and the verse.

An edge is one of these, and its two ends are somebody; `things` adds places and things:

- a verb and two of its arguments. It has a label only where the verb table has one.
- a quote: who speaks to whom. Outside of any quote, whom the poet calls upon (role `vocative`): *O muse*.
- an imperative: the speaker, or the poet, wants the listener to do something, whether as an order, a request or a prayer. *Non vi
  movete* has the role `prohibition`.
- a noun that says what someone is to someone (role `of`): *lo mio maestro*, *figliuol d'Anchise*.

A figure with a name is one node in the whole poem. One without is a node of its canto. The travellers together are the
nodes of both.
"""
from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import dante_corpus as dc

from ..coref.tables import guide
from .reading import COMMAND, NEGATED, SPEECH, Call, Context, Event, Events, Saying

TRAVELLERS = "travellers"


@dataclass(frozen=True)
class Node:
    key: str                                    # the name, or canticle, canto and position
    label: str

    def to_dict(self) -> dict[str, str]:
        return {"key": self.key, "label": self.label}


@dataclass(frozen=True)
class Edge:
    canticle: str
    canto: int
    at: tuple[int, int]                         # the predicate, or where the quote starts
    doer: Node
    lemma: str                                  # of the verb or noun; empty for a quote
    role: str                                   # of `Pair`, or `imperative`, `prohibition`
    label: str | None
    other: Node
    contexts: tuple[Context, ...]

    @property
    def speaker(self) -> dc.Referent | None:
        """On whose word: the speaker of the innermost quote it stands in, None for the poet."""
        return next((c.who for c in reversed(self.contexts) if c.kind == SPEECH), None)

    def has(self, figure: str) -> bool:
        """Whether the name of one of its ends holds this."""
        return figure in self.doer.label or figure in self.other.label

    def __str__(self) -> str:
        return _line([self])

    def to_dict(self) -> dict[str, object]:
        speaker = self.speaker
        return {"canticle": self.canticle, "canto": self.canto, "at": list(self.at), "doer": self.doer.to_dict(), "lemma": self.lemma,
                "role": self.role, "label": self.label, "other": self.other.to_dict(),
                "speaker": speaker.to_dict() if speaker else None, "contexts": [c.to_dict() for c in self.contexts]}


def graph(events: Events, things: bool = False) -> list[Edge]:
    """The edges of one canto, in reading order."""
    canto = events.canto
    index = events.stage
    company = guide(canto.canticle, canto.number)

    def nodes(f: dc.Figure) -> list[Node]:
        if f.id == TRAVELLERS:
            return [Node(name, name) for name in ("Dante", company) if name]
        return [Node(f.name, f.name) if f.name else Node(f"{canto.canticle} {canto.number}:{f.id}", f.label)]

    out: dict[Edge, None] = {}

    def add(e, doer: dc.Figure, role: str, label: str | None, other: dc.Figure, contexts: tuple[Context, ...]) -> None:
        if doer.id == other.id or not things and not (index.acts(doer) and index.acts(other)):
            return
        lemma = "" if isinstance(e, (Saying, Call)) else e.lemma.split("+")[0]
        for a in nodes(doer):
            for b in nodes(other):
                if a != b:
                    out[Edge(canto.canticle, canto.number, e.at, a, lemma, role, label, b, contexts)] = None

    for e in events.in_order():
        if isinstance(e, Call):
            for f in e.who.figures:
                add(e, e.caller, "vocative", "addresses", f, ())
            continue
        if isinstance(e, Event):
            role = "prohibition" if any(c.kind == NEGATED and c.at == e.at for c in e.contexts) else "imperative"
            for speaker, listener, contexts in _wanted(e, events.poet):
                add(e, speaker, role, None, listener, contexts)
        for p in e.pairs():
            add(e, p.doer, p.role, p.label, p.other, e.contexts)
    return list(out)


def _wanted(e: Event, poet: dc.Figure | None) -> list[tuple[dc.Figure, dc.Figure, tuple[Context, ...]]]:
    """Who tells whom to do it. The contexts are those of the telling."""
    said = max((i for i, c in enumerate(e.contexts) if c.kind == SPEECH), default=None)
    if not any(c.kind == COMMAND and c.at == e.at for c in e.contexts):
        return []
    who = e.contexts[said].who if said is not None else None
    speakers = who.figures if who else (poet,) if said is None and poet else ()
    return [(s, f, e.contexts[:said or 0]) for s in speakers
            for a in e.args if a.role == "subj" and a.who for f in a.who.figures]


def _of(job: tuple[str, int, bool, Path | None]) -> list[Edge]:
    return list(dc.canto(*job[:2], annotation_root=job[3]).graph(things=job[2]))


def poem_graph(things: bool = False, workers: int = 4, *, annotation_root: Path | None = None) -> list[Edge]:
    """The edges of all cantos, in about a quarter of a minute."""
    jobs = [(c, n, things, annotation_root) for c in dc.canticles() for n in dc.cantos(c)]
    with ProcessPoolExecutor(workers) as pool:
        return [e for part in pool.map(_of, jobs) for e in part]


def _line(edges: list[Edge]) -> str:
    """Edges of one predicate and role in one line."""
    e = edges[0]
    doers, others = (" + ".join(dict.fromkeys(n.label for n in ns)) for ns in
                     ([x.doer for x in edges], [x.other for x in edges]))
    role = "" if e.role in ("obj", "addressee", "vocative") else f" ({re.sub('^obl:', '', e.role)})"
    where = " > ".join(map(str, e.contexts)) or "told"
    return f"{e.at[0]}.{e.at[1]} {doers} — {e.lemma or '«»'}{role}{f' [{e.label}]' if e.label else ''} → {others} | {where}"


def grouped(edges: Iterable[Edge]) -> list[tuple[Edge, str]]:
    """The first edge of each predicate and role, with all of them in one line."""
    lines: dict[tuple, list[Edge]] = defaultdict(list)
    for e in edges:
        lines[e.canticle, e.canto, e.at, e.role].append(e)
    return [(group[0], _line(group)) for group in lines.values()]
