"""What verbs relate: the hand-edited table `resources/events/verbs.tsv`."""
from __future__ import annotations

import csv
from functools import cache

from .._paths import ROOT_DIR

VERBS = ROOT_DIR / "resources" / "events" / "verbs.tsv"

# The closed list of relation labels, taken over from the first knowledge graph of `dante-analyze`.
LABELS = frozenset({
    "speaks-to", "addresses", "asks", "answers", "tells", "commands", "warns", "rebukes", "praises", "prophesies",
    "calls", "pleads-with", "names", "sees", "hears", "meets", "recognizes", "guides", "follows", "brings", "sends",
    "gives", "shows", "touches", "strikes", "defeats", "chases", "punishes", "protects", "compares", "opposes",
})


@cache
def verb_labels() -> dict[tuple[str, str], str]:
    """(verb lemma, obj | to | con | dietro) -> one of `LABELS`, for verbs that have one meaning."""
    with VERBS.open(encoding="utf-8", newline="") as f:
        return {(row["lemma"], row["role"]): row["label"]
                for row in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}
