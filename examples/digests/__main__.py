"""A retelling of each scene in a few sentences, in English and Japanese, that names nobody whom the scene does not hold."""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import dante_corpus as dc
from dante_corpus.harness import CorpusRunner, FieldAdapter, UnitSpec, add_harness_args, config_from_args, load_prompts
from dante_corpus.morph import Violation

HERE = Path(__file__).resolve().parent
NAME = re.compile(r"\[([^\]]*)\]")


class Digests(FieldAdapter):
    fields = ("en", "ja")
    prompts = load_prompts(HERE / "PROMPT.md")

    def units(self, canticle: str, canto: int) -> tuple[list[int], list[UnitSpec]]:
        text = dc.canto(canticle, canto)
        return ([line.no for line in text.lines()],
                [UnitSpec(canticle, canto, s.first, s.last, payload=(s, text.lines(s.first, s.last))) for s in text.scenes()])

    def prompt_vars(self, unit: UnitSpec) -> dict[str, object]:
        scene, lines = unit.payload
        return {"address": f"{unit.canticle.capitalize()} {unit.canto}:{scene.first}-{scene.last}",
                "names": ", ".join(scene.names), "scene": scene, "verses": "\n".join(f"{line.no} {line.text}" for line in lines)}

    def validate(self, value, unit):
        allowed = unit.payload[0].names
        wrong = {n: f for f in self.fields for n in NAME.findall(value[f]) if n not in allowed}
        hard = [Violation(unit.line_start, "name", f"[{n}] in `{f}:` is not among the names. Copy a name from the list, in the same letters.")
                for n, f in wrong.items()]
        hard += [Violation(unit.line_start, "name", f"`{f}:` marks no name with brackets.") for f in self.fields if not NAME.search(value[f])]
        return hard, []


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m examples.digests", description=__doc__)
    parser.add_argument("canticle", nargs="?", default="all", help=dc.api.CANTICLE_SPEC_HELP)
    parser.add_argument("canto", nargs="?", default="all", help=dc.api.CANTO_SPEC_HELP)
    parser.add_argument("--out", type=Path, default=HERE)
    parser.add_argument("--show", action="store_true", help="print the prompts and stop, without a model")
    add_harness_args(parser, default_model=None)
    args = parser.parse_args()
    try:
        canticles = dc.api.select_canticles(args.canticle)
        targets = [(c, n) for c in canticles for n in dc.api.select_cantos(c, args.canto)]
    except ValueError as exc:
        parser.error(str(exc))
    if not (args.model or args.dry_run or args.show):
        parser.error("Specify --model, --dry-run or --show")
    task = Digests("digests", args.out, args.model or "")
    if args.show:
        for canticle, number in targets:
            for unit in task.load_canto(canticle, number, force=True).units:
                print(f"{task.build_user_prompt(unit, None, None)}\n")
        return 0
    report = CorpusRunner().run(targets, adapter=task, config=config_from_args(args))
    return 0 if report.gate_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
