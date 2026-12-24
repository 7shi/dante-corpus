"""Compare frozen morphology policies on RVF 2 with a proposal-blind reference."""

import argparse
import csv
import json
from collections import Counter
from statistics import median
from time import perf_counter

from dante_corpus import italian, transfer
from .evaluate import ROOT, completed


def reference():
    rows = {}
    with (ROOT / "reference02.tsv").open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            key = f"{row.pop('line')}.{row.pop('token')}"
            if key in rows:
                raise ValueError(key)
            rows[key] = {k: v for k, v in row.items() if v != "-"}
    return rows


def score(pairs, neighbor):
    fields = {field: Counter(eligible=0, covered=0, proposed=0, matched=0) for field in italian.FEATURES}
    effort = Counter()
    conflicts = []
    for key, token, accepted in pairs:
        target = {field: accepted[field] for field in fields}
        preferred = token["preferred"] if neighbor or token["basis"] == "unique" else None
        if preferred == target:
            effort["confirm"] += 1
        elif preferred:
            effort["correct"] += 1
            conflicts.append(dict(key=key, word=token["word"], basis=token["basis"],
                                  differences={k: [preferred[k], v] for k, v in target.items()
                                               if preferred[k] != v}))
        elif any(option["features"] == target for option in token["options"]):
            effort["select"] += 1
        else:
            effort["supply"] += 1
        for field, counts in fields.items():
            value = preferred[field] if preferred else ""
            counts["eligible"] += bool(target[field])
            if value:
                counts["proposed"] += 1
                counts["covered"] += bool(target[field])
                counts["matched"] += value == target[field]
    return dict(fields=fields, actions=effort, conflicts=conflicts)


def benchmark(repeats=0):
    source = (ROOT / "rvf02.txt").read_text(encoding="utf-8").replace("’", "'")
    start = perf_counter()
    rules = transfer.train()
    training = perf_counter() - start
    initial = rules.draft(source)
    decisions = reference()
    checked = rules.draft(source, decisions)
    pairs = []
    for line, reviewed in zip(initial, checked, strict=True):
        for token, row in zip(line["tokens"], reviewed["tokens"], strict=True):
            key = f"{line['line']}.{token['token']}"
            if "accepted" not in row:
                raise ValueError(f"Missing reference at {key}")
            pairs.append((key, token, completed(token["word"], row["accepted"])))
    report = dict(tokens=len(pairs), basis=Counter(t["basis"] for _, t, _ in pairs),
                  unique=score(pairs, False), combined=score(pairs, True))
    if repeats:
        timings = {"draft": [], "reviewed_replay": []}
        for _ in range(repeats):
            for name, values in [("draft", None), ("reviewed_replay", decisions)]:
                start = perf_counter()
                rules.draft(source, values)
                timings[name].append(perf_counter() - start)
        report["seconds"] = dict(training=training, repeats=repeats,
                                 warm_medians={k: median(v) for k, v in timings.items()})
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, choices=range(0, 10001), metavar="N", default=0)
    print(json.dumps(benchmark(parser.parse_args().repeats), ensure_ascii=False,
                     sort_keys=True, indent=2))
