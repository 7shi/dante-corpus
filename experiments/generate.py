"""Generate integrated Dante drafts from source with resumable checkpoints.

The grammar and the entities come first, one parse unit per call. Then come the questions of coreference,
one judgement per call, which are built from the grammar in the draft, and last those about the subjects of infinitives and
gerunds, which are built from the coreference.
"""

import argparse
import json
from pathlib import Path

from dante_corpus import api
from dante_corpus.annotations import AnnotationStore, Conflict, relative_path
from . import bootstrap
from .coref import stage as coref


STAGES = ("all", "grammar", "coref", "subjects")


def grammar(root, canticle, number, action, model=None, limit=None, attempts=3,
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


def execute(root, canticle, number, action, model=None, limit=None, attempts=3, budget=3,
            send=bootstrap.cloud, *, stage="all", **how):
    """`stage="coref"` and `"subjects"` go on from the draft as it is, for instance after it was corrected."""
    if stage not in STAGES or action not in ("plan", "run", "replay"):
        raise ValueError(f"Unknown stage or action: {stage} {action}")
    if action == "run" and not model:
        raise ValueError("run requires --model")
    if stage in ("coref", "subjects") and limit is not None:
        raise ValueError("--units selects units of the grammar")
    store = AnnotationStore(root / "annotations")
    ready = store.path(canticle, number).exists
    if stage in ("coref", "subjects"):
        if not ready():
            raise ValueError(f"No draft of the grammar at {store.path(canticle, number)}")
        result = {}
    else:
        result = grammar(root, canticle, number, action, model, limit, attempts, budget, send)
        if stage == "grammar" or limit is not None:
            return result
        if result["validated"] < result["selected"] and action != "plan" or not ready():
            return dict(result, coref="waits for the grammar")
    folder = root / "checkpoints" / relative_path(canticle, number).with_suffix("")
    budget -= result.get("calls", 0)
    if stage != "subjects":
        result = dict(result, coref=coref.execute(store, folder, canticle, number, action, model, attempts, budget, **how))
        if stage == "coref":
            return result
        if "draft" not in result["coref"]:
            return dict(result, subjects="waits for the coreference")
        budget -= result["coref"]["calls"]
    return dict(result, subjects=coref.execute_subjects(store, folder, canticle, number, action, model, attempts,
                                                        budget, **how))


def complete(result):
    """Whether everything that was selected is done."""
    if result.get("validated", 0) < result.get("selected", 0):
        return False
    return all("draft" in result[stage] for stage in ("coref", "subjects") if stage in result)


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
    parser.add_argument("--stage", choices=STAGES, default="all",
                        help="coref and subjects go on from the draft as it is, with the corrections made in it")
    args = parser.parse_args()
    try:
        result = execute(args.out, args.canticle, args.number, args.action, args.model,
                         args.units, args.attempts, args.max_calls, stage=args.stage)
    except (OSError, ValueError, Conflict) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(args.action != "plan" and not complete(result))


if __name__ == "__main__":
    raise SystemExit(main())
