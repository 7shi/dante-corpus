"""What both examples share: one call for each scene of a canto, answers as `label: text` lines, and one JSON and Markdown file per canto."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import dante_corpus as dc
from dante_corpus._transaction import _replace
from dante_corpus.harness import CantoContext, CorpusRunner, PromptSet, UnitSpec, add_harness_args, config_from_args, prompt_digest
from dante_corpus.morph import Violation
from dante_corpus.scenes import SceneView

_NOBODY = frozenset({"-", "(anyone)", "Dante and his company"})


def names(scene: SceneView) -> list[str]:
    """The names a retelling of the scene may use: its figures, its place, and whoever takes part in what is told or said."""
    found = [*scene.company, *scene.cast, *scene.others, *scene.aside, *scene.mentioned, scene.place]
    for row in scene.happens:
        found += [row.get("speaker", "-"), row.get("addressee", "-")]
        for event in (row, *row.get("claims", ())):
            found += [name for a in event.get("args", ()) if a["role"] not in ("attr", "xcomp") for name in a["who"].split(" + ")]
    return list(dict.fromkeys(n for n in found if n and n not in _NOBODY and "«" not in n))


class SceneAdapter:
    """Asks for `fields` of every scene. Where the scene lies, who is there and what they do comes from the corpus."""
    fields: tuple[str, ...]
    prompts: PromptSet

    def __init__(self, name: str, output: Path, model: str):
        self.name, self.output, self.model = name, output, model

    def system_prompt(self) -> str:
        return self.prompts["System Prompt"]

    def prompt_digest(self) -> str:
        return self.prompts.digest()

    def load_canto(self, canticle: str, canto: int, *, force: bool = False) -> CantoContext:
        text = dc.canto(canticle, canto)
        units = [UnitSpec(canticle, canto, s.first, s.last, payload=(s, text.lines(s.first, s.last))) for s in text.scenes()]
        path = self.output / canticle / f"{canto:02d}.json"
        stored = {r["lines"][0]: r for r in json.loads(path.read_text(encoding="utf-8"))} if path.exists() and not force else {}
        # an answer is kept as long as the scene, the prompt and the model are the same
        kept = {u.line_start: stored[u.line_start] for u in units if stored.get(u.line_start, {}).get("asked") == self._asked(u)}
        return CantoContext(canticle, canto, [line.no for line in text.lines()], units,
                            settled_units={u.unit_id for u in units if u.line_start in kept}, state=(path, kept))

    def _asked(self, unit: UnitSpec) -> str:
        return prompt_digest("\n".join((self.model, self.prompt_digest(), self.build_user_prompt(unit, None, None))))

    def build_user_prompt(self, unit: UnitSpec, current, feedback: str | None) -> str:
        scene, lines = unit.payload
        body = self.prompts["User Prompt"].format(
            address=f"{unit.canticle.capitalize()} {unit.canto}:{scene.first}-{scene.last}", names=", ".join(names(scene)), scene=scene,
            verses="\n".join(f"{line.no} {line.text}" for line in lines))
        return body + (f"\n\n{feedback}" if feedback else "")

    def parse(self, text: str, unit: UnitSpec):
        found: dict[str, str] = {}
        for line in text.splitlines():
            m = re.fullmatch(r"[\s*]*(\w+)[\s*]*:[\s*]*(.*?)[\s*]*", line)
            if m and m[1] in self.fields:
                if m[1] in found:
                    return None, f"`{m[1]}:` is there more than once."
                found[m[1]] = m[2]
        missing = [f for f in self.fields if not found.get(f)]
        return (None, "Missing or empty: " + ", ".join(f"`{f}:`" for f in missing)) if missing else (found, "")

    def validate(self, value, unit: UnitSpec) -> tuple[list[Violation], list[Violation]]:
        return [], []

    def save_unit(self, ctx: CantoContext, unit: UnitSpec, result) -> None:
        if not result.passed or result.value is None:
            return
        path, kept = ctx.state
        kept[unit.line_start] = {"lines": [unit.line_start, unit.line_end], **result.value, "asked": self._asked(unit)}
        rows = [kept[n] for n in sorted(kept)]
        path.parent.mkdir(parents=True, exist_ok=True)
        _replace(path, (json.dumps(rows, ensure_ascii=False, indent=1) + "\n").encode())
        _replace(path.with_suffix(".md"), self.markdown(ctx, rows).encode())

    def markdown(self, ctx: CantoContext, rows: list[dict]) -> str:
        scenes = {u.line_start: u.payload[0] for u in ctx.units}
        out = [f"# {ctx.canticle.capitalize()} {ctx.canto}"]
        for r in rows:
            out += [f"## {r['lines'][0]}–{r['lines'][1]}", f"*{scenes[r['lines'][0]].place or '?'}*", *(r[f] for f in self.fields)]
        return "\n\n".join(out) + "\n"


def run(adapter: type[SceneAdapter], name: str, doc: str | None) -> int:
    parser = argparse.ArgumentParser(prog=f"python -m examples.scenes.{name}", description=doc)
    parser.add_argument("canticle", choices=dc.canticles())
    parser.add_argument("canto", help=dc.api.CANTO_SPEC_HELP)
    parser.add_argument("--out", type=Path, default=Path("tmp/examples") / name)
    parser.add_argument("--show", action="store_true", help="print the prompts and stop, without a model")
    add_harness_args(parser, default_model=None)
    args = parser.parse_args()
    try:
        cantos = dc.api.select_cantos(args.canticle, args.canto)
    except ValueError as exc:
        parser.error(str(exc))
    if not (args.model or args.dry_run or args.show):
        parser.error("Specify --model, --dry-run or --show")
    task = adapter(name, args.out, args.model or "")
    if args.show:
        for number in cantos:
            for unit in task.load_canto(args.canticle, number, force=True).units:
                print(f"{task.build_user_prompt(unit, None, None)}\n")
        return 0
    report = CorpusRunner().run([(args.canticle, n) for n in cantos], adapter=task, config=config_from_args(args))
    return 0 if report.gate_passed else 1
