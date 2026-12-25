"""Hand-edited facts the coreference layer uses: which nouns are persons, and who guides Dante."""
from __future__ import annotations

import csv
from functools import cache

from .._paths import ROOT_DIR

NOUNS = ROOT_DIR / "resources" / "coref" / "nouns.tsv"


@cache
def noun_kinds() -> dict[str, str]:
    """Noun lemma -> person | creature | either. A noun that is not listed is a thing."""
    with NOUNS.open(encoding="utf-8", newline="") as f:
        return {row["lemma"]: row["kind"] for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}


def guide(canticle: str, canto: int) -> str:
    """Who goes with Dante: like the narrator's *io*, a convention of the work and not grammar."""
    if canticle == "inferno" or canticle == "purgatorio" and canto <= 30:
        return "Virgilio"
    return "Beatrice" if canticle == "purgatorio" or canto <= 30 else "Bernardo di Chiaravalle"
