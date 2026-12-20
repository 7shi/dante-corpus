"""Measure frozen Inferno proposals against a single assisted review."""

import csv
import json
from collections import Counter
from pathlib import Path

from dante_corpus import transfer

ROOT = Path(__file__).parent


def evaluate():
    rules = transfer.train()
    source = (ROOT / "rvf01.txt").read_text(encoding="utf-8")
    with (ROOT / "review.tsv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    decisions = {}
    for row in rows:
        key = f"{row.pop('line')}.{row.pop('token')}"
        if key in decisions:
            raise ValueError(key)
        decisions[key] = {k: v for k, v in row.items() if v != "-"}
    raw = rules.draft(source)
    normalized = source.replace("’", "'")
    initial = rules.draft(normalized)
    draft = rules.draft(normalized, decisions)
    counts = Counter()
    conflicts = []
    hints = []
    for before, line in zip(initial, draft, strict=True):
        for proposal, token in zip(before["tokens"], line["tokens"], strict=True):
            key = f"{line['line']}.{token['token']}"
            accepted = token["accepted"]
            counts[proposal["basis"]] += 1
            preferred = proposal["preferred"]
            if preferred:
                if all(accepted[k] == v for k, v in preferred.items()):
                    counts["matched"] += 1
                else:
                    conflicts.append([key, token["word"], preferred, decisions[key]])
            elif any(all(accepted[k] == v for k, v in option["features"].items())
                     for option in proposal["options"]):
                counts["available_without_preference"] += 1
            for field in ("edge_proposal", "case_options", "clitics"):
                if field in token:
                    hints.append([key, field, token[field]])
    return dict(raw_basis=Counter(t["basis"] for line in raw for t in line["tokens"]),
                normalized=counts, tokens=len(rows), conflicts=conflicts, hints=hints)


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2, ensure_ascii=False, sort_keys=True))
