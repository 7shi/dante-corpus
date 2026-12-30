"""What a reader adds to the rules: exceptions of the journey, and the regions with their souls (`resources/scenes/`)."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import cache

from .._paths import ROOT_DIR

EXCEPTIONS = ROOT_DIR / "resources" / "scenes" / "exceptions.tsv"
REGIONS = ROOT_DIR / "resources" / "scenes" / "regions.tsv"
KINDS = frozenset({"place", "aside", "vision", "apart", "enter", "among", "leave", "turn"})
NONE = "-"                                      # as a value: what the rules find here does not hold


@dataclass(frozen=True)
class Override:
    canto: int
    first: int
    last: int
    kind: str
    value: str
    words: str                                  # how the first verse begins, so that a change of the text is noticed
    reason: str


@dataclass(frozen=True)
class Region:
    """Where the travellers are from this verse on: a circle, a terrace or a heaven, and the souls there."""
    canto: int
    line: int
    name: str
    cohort: str
    basis: str                                  # the verses that say so


def _rows(path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


@cache
def exceptions(canticle: str) -> tuple[Override, ...]:
    out = []
    for row in _rows(EXCEPTIONS):
        if row["canticle"] != canticle:
            continue
        first, _, last = row["lines"].partition("-")
        if row["kind"] not in KINDS:
            raise ValueError(f"{EXCEPTIONS}: {canticle} {row['canto']}:{row['lines']}: unknown kind {row['kind']}")
        out.append(Override(int(row["canto"]), int(first), int(last or first), row["kind"], row["value"], row["words"], row["reason"]))
    return tuple(out)


@cache
def regions(canticle: str) -> tuple[Region, ...]:
    return tuple(Region(int(r["canto"]), int(r["line"]), r["region"], r["cohort"], r["basis"]) for r in _rows(REGIONS) if r["canticle"] == canticle)


def region_at(canticle: str, canto: int, line: int) -> Region | None:
    """`None` where the table does not say."""
    return next((r for r in reversed(regions(canticle)) if (r.canto, r.line) <= (canto, line)), None)


def stale(canto) -> tuple[str, ...]:
    """Exceptions of this canto whose verse does not begin as the table says."""
    out = []
    for e in exceptions(canto.canticle):
        if e.canto == canto.number and not (e.words and canto.line(e.first).text.startswith(e.words)):
            out.append(f"scenes: {e.first} {e.kind} {e.value}: the verse reads {canto.line(e.first).text!r}")
    return tuple(out)
