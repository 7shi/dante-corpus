"""Generate integrated Dante drafts from source with resumable unit checkpoints."""

import argparse
import json
from pathlib import Path

from dante_corpus import api
from dante_corpus.annotations import AnnotationStore, Conflict, relative_path
from . import bootstrap


def execute(root, canticle, number, action, model=None, limit=None, attempts=3,
            budget=3, send=bootstrap.cloud):
    folder = root / "checkpoints" / relative_path(canticle, number).with_suffix("")
    edits = None
    edits_path = folder / "review-edits.json"
    if edits_path.exists() and action != "plan":
        if action != "replay" or limit is not None:
            raise ValueError("With review edits use replay on the entire canto")
        edits = json.loads(edits_path.read_text(encoding="utf-8"))
        if not isinstance(edits, dict) or not all(isinstance(v, dict) for v in edits.values()):
            raise ValueError("Expected a mapping of token addresses to edits")
    if action == "replay":
        model = json.loads((folder / "config.json").read_text(encoding="utf-8"))["model"]
        budget = 0
    elif action == "run":
        if not model:
            raise ValueError("run requires --model")
    elif action != "plan":
        raise ValueError(f"Unknown action {action}")
    return bootstrap.generate(api.source_canto(canticle, number), folder, "A", model, limit,
                              attempts, budget, send, action == "plan",
                              store=AnnotationStore(root / "annotations"), edits=edits)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("plan", "run", "replay"))
    parser.add_argument("canticle", choices=api.canticles())
    parser.add_argument("number", type=bootstrap.positive)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--model")
    parser.add_argument("--units", type=bootstrap.positive)
    parser.add_argument("--attempts", type=bootstrap.positive, default=3)
    parser.add_argument("--max-calls", type=bootstrap.positive, default=3)
    args = parser.parse_args()
    try:
        result = execute(args.out, args.canticle, args.number, args.action, args.model,
                         args.units, args.attempts, args.max_calls)
    except (OSError, ValueError, Conflict) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(args.action != "plan" and result["validated"] < result["selected"])


if __name__ == "__main__":
    raise SystemExit(main())
