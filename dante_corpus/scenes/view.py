"""What each scene holds: where, who, and in the order of the verse who does what and who speaks to whom.

Joined by code from the journey and the events each time it is asked for (`docs/SCENES.md`). No model, nothing stored.
"""
from __future__ import annotations

from dataclasses import dataclass

import dante_corpus as dc
from ..events import Event
from .journey import Journey, Scene
from .tables import region_at

Row = dict[str, object]
_NOBODY = frozenset({"-", "(anyone)", "Dante and his company"})


@dataclass(frozen=True)
class SceneView:
    """One scene. `happens` is what the poet tells, in the order of the verse, with every quote as an act of speech; what is said in a
    quote about figures stands under it, as `claims` of the speaker."""
    first: int
    last: int
    region: str                                 # circle, terrace or heaven, and
    cohort: str                                 # the souls there; both empty where the table does not say
    place: str
    reasons: tuple[str, ...]                    # why it begins here
    company: tuple[str, ...]                    # Dante, and his guide until they part
    cast: tuple[str, ...]                       # main figures
    others: tuple[str, ...]                     # who else the poet shows, on stage or only in a picture of the hour or a myth
    aside: tuple[str, ...]                      # who is seen in a dream, a vision or a carving, or only in what the poet says to the reader
    mentioned: tuple[str, ...]                  # who is only spoken of
    happens: tuple[Row, ...]
    similes: tuple[tuple[int, int], ...]        # verses told as a likeness, which are no events
    turns: tuple[tuple[int, str], ...]          # where a long scene could be divided

    @property
    def names(self) -> tuple[str, ...]:
        """The names a retelling of the scene may use: its figures, its place, and whoever takes part in what is told or said."""
        found = [*self.company, *self.cast, *self.others, *self.aside, *self.mentioned, self.place]
        for row in self.happens:
            found += [row.get("speaker", "-"), row.get("addressee", "-")]
            for event in (row, *row.get("claims", ())):
                found += [name for a in event.get("args", ()) if a["role"] not in ("attr", "xcomp") for name in a["who"].split(" + ")]
        return tuple(dict.fromkeys(n for n in found if n and n not in _NOBODY and "«" not in n))

    def to_dict(self) -> Row:
        lists = {k: list(getattr(self, k)) for k in ("company", "cast", "others", "aside", "mentioned", "happens")}
        return {"lines": [self.first, self.last], "region": self.region, "cohort": self.cohort, "place": self.place, "reasons": list(self.reasons),
                **lists, "similes": [list(x) for x in self.similes], "turns": [{"line": n, "reason": why} for n, why in self.turns]}

    def __str__(self) -> str:
        return _text(self)


def _name(who: dc.Referent | None) -> str:
    return str(who) if who and who.figures else "-"


def _is_figure(f: dc.Figure, journey: Journey) -> bool:
    """Somebody, not a thing: one of the company, one with a name, or one who acts on stage."""
    return f.id in journey.company or journey.events.stage.acts(f)


def _event(e: Event, journey: Journey) -> Row:
    """Within a quote the contexts leave out that its speaker says it."""
    args = [{"role": a.role, "who": _name(a.who)} for a in e.args if a.who and a.who.figures]
    args += [{"role": role, "who": journey.canto.line(line).tokens[token - 1]} for role, (line, token) in journey.arguments_at(e)
             if role in ("attr", "xcomp") and not any(a.role == role and a.who and a.who.figures for a in e.args)]   # *Dante: essere carco*
    row = {"line": e.at[0], "kind": "event", "verb": e.lemma, "form": e.form.summary(), "args": args}
    contexts = e.contexts[1:] if e.contexts and e.contexts[0].kind == "speech" else e.contexts
    if contexts:
        row["contexts"] = [str(c) for c in contexts]
    return row


def _spans(lines: set[int]) -> tuple[tuple[int, int], ...]:
    out: list[list[int]] = []
    for n in sorted(lines):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return tuple((a, b) for a, b in out)


def scene_view(journey: Journey, scene: Scene, everything: bool = False) -> SceneView:
    """With `everything`, also events without a figure, such as the scenery."""
    canto, inside = journey.canto, range(scene.first, scene.last + 1)
    happens, similes = [], set()
    claims: dict[str, list[Row]] = {}
    bringing_in = {s.verb for s in journey.events.sayings if s.verb}        # *disse*: the quote has its own row
    for e in journey.events:
        if e.at[0] not in inside:
            continue
        kinds = [c.kind for c in e.contexts]
        if "compared" in kinds and "speech" not in kinds:
            similes.add(e.at[0])
            continue
        if not everything and not any(_is_figure(f, journey) for f in e.figures):
            continue
        if e.at in bringing_in:
            continue
        quote = canto.enclosing_quote(e.at)
        if quote is None:
            happens.append((e.at, _event(e, journey)))
        elif everything or e.pairs():
            claims.setdefault(quote.quote_id, []).append(_event(e, journey))
    for s in journey.events.sayings:
        if s.at[0] in inside:
            q = next(q for q in _quotes(canto.quotes()) if q.quote_id == s.quote_id)
            row = {"line": s.at[0], "kind": "speech", "last": q.end_line, "quote": s.quote_id, "speaker": _name(s.speaker),
                   "addressee": _name(s.addressee)}
            if s.contexts:
                row["contexts"] = [str(c) for c in s.contexts]
            if s.quote_id in claims:
                row["claims"] = claims[s.quote_id]
            happens.append((s.at, row))
    seen = {*scene.cast, *scene.others}
    named = [p.figure.label for p in canto.presence() if any(n in inside for n in p.mentioned) and p.figure.label not in seen
             and p.figure.id not in journey.company]
    aside = [p.figure.label for p in canto.presence() if any(n in inside and journey.off_stage(n) for n in p.shown)
             and p.figure.label not in seen and p.figure.id not in journey.company]
    region = region_at(canto.canticle, canto.number, scene.first)
    with_guide = journey.guide and (journey.guide in scene.cast or all(s.name != journey.guide for s in journey.stays))    # until he is gone
    return SceneView(
        scene.first, scene.last, region.name if region else "", region.cohort if region else "", scene.place, scene.reasons,
        ("Dante", journey.guide) if with_guide else ("Dante",), tuple(n for n in scene.cast if n != journey.guide), scene.others,
        tuple(aside), tuple(n for n in named if n not in aside), tuple(row for _, row in sorted(happens, key=lambda x: x[0])),
        _spans(similes), scene.turns)


def _quotes(quotes):
    for q in quotes:
        yield q
        yield from _quotes(q.children)


def views(journey: Journey, everything: bool = False) -> tuple[SceneView, ...]:
    return tuple(scene_view(journey, s, everything) for s in journey.scenes)


def _line(row: Row) -> str:
    args = {a["role"]: a["who"] for a in row["args"]}
    subject = args.pop("subj", "")
    rest = ", ".join(f"{who}" if role == "obj" else f"{role} {who}" for role, who in args.items())
    where = f"  ({' > '.join(row['contexts'])})" if row.get("contexts") else ""
    return f"{subject + ': ' if subject else ''}{row['verb']}{' → ' + rest if rest else ''}{where}"


def _text(view: SceneView) -> str:
    region = " · ".join(filter(None, (view.region, view.cohort)))
    out = [f"{view.first}-{view.last}  {view.place or '?'}{f'  [{region}]' if region else ''}", f"  cast       {', '.join([*view.company, *view.cast])}"]
    out += [f"  {key:10} {', '.join(getattr(view, key))}" for key in ("others", "aside", "mentioned") if getattr(view, key)]
    if view.similes:
        out.append(f"  similes    {', '.join(str(a) if a == b else f'{a}-{b}' for a, b in view.similes)}")
    for row in view.happens:
        if row["kind"] == "event":
            out.append(f"  {row['line']:4} {_line(row)}")
        else:
            where = f"  ({' > '.join(row['contexts'])})" if row.get("contexts") else ""
            out.append(f"  {row['line']:4} «» {row['speaker']} to {row['addressee']}, {row['line']}-{row['last']}{where}")
            out += [f"           {c['line']:4} {_line(c)}" for c in row.get("claims", ())]
    return "\n".join(out)
