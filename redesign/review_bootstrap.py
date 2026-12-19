"""Replay separate token edits for a full pilot without changing the experiment."""

import argparse
import json
from pathlib import Path

from . import bootstrap as pilot


def review(root, mode):
    folder = root / mode
    source = pilot.api.canto("inferno", 1)
    edits = json.loads((folder / "review-edits.json").read_text(encoding="utf-8"))
    units = []
    for i, nos in enumerate(pilot.groups(source), 1):
        history = json.loads((folder / f"{i:03}.json").read_text(encoding="utf-8"))
        reply = history[-1]["reply"]
        if any(key.split(".")[0] in {str(n) for n in nos} for key in edits):
            rows = pilot.parse_reply(reply)
            for row in rows:
                key = ".".join(map(str, row["id"]))
                if key in edits:
                    row.update(edits.pop(key))
            reply = pilot.dump(rows)
        units.append(pilot.build(source.lines(nos[0], nos[-1]), reply))
    if edits:
        raise ValueError(f"Unused edits: {list(edits)}")
    model = pilot.analysis.CantoAnalysis(source, tuple(units), {})
    data = pilot.checked_bytes(model)
    pilot.save(folder / "reviewed.jsonl", data.decode())
    return model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("tmp/bootstrap"))
    args = parser.parse_args()
    models = {mode: review(args.out, mode) for mode in "AB"}
    reference = pilot.analysis.load("inferno", 1)
    results = {}
    for mode, model in models.items():
        results[mode] = pilot.metrics()
        for unit, gold in zip(model.units, reference.units, strict=True):
            pilot.compare(results[mode], unit, gold)
    pilot.save(args.out / "reviewed-score.json", json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
