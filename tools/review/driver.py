"""Review a Dante dependency unit against selected notes without editing the corpus."""

import argparse
import json
from pathlib import Path

from dante_corpus import api
from dante_corpus._transaction import _replace
from dante_corpus.annotations import AnnotationStore
from dante_corpus.harness import (
    CantoContext, CorpusRunner, UnitSpec, add_harness_args, config_from_args,
    load_prompts, prompt_digest,
)
from dante_corpus.morph import Violation

PROMPTS = load_prompts(Path(__file__).resolve().parent)


class ReviewAdapter:
    name = "annotation_review"

    def __init__(self, line, notes, output, model):
        self.line = line
        self.notes = notes
        self.output = output
        self.model = model

    def system_prompt(self):
        return PROMPTS["System Prompt"]

    def prompt_digest(self):
        return PROMPTS.digest()

    def prepare_records(self, records):
        """Customize the detached input before computing its checkpoint identity."""
        return records

    def load_canto(self, canticle, canto, *, force=False):
        snapshot = AnnotationStore().read(canticle, canto)
        try:
            lines = snapshot.model.unit(self.line).lines
        except KeyError as exc:
            raise ValueError(f"No line {self.line} in {canticle} {canto}") from exc
        verses = {line.source.no: line.source.text for line in lines}
        records = [r for r in map(json.loads, snapshot.data.splitlines()) if r["line"] in verses]
        payload = dict(canticle=canticle, canto=canto, notes=self.notes, verses=verses, tokens=self.prepare_records(records))
        unit = UnitSpec(canticle, canto, min(verses), max(verses), payload=payload)
        identity = dict(unit=unit.unit_id, model=self.model, prompt=self.prompt_digest(),
                        input=prompt_digest(self.build_user_prompt(unit, None, None)))
        key = prompt_digest(json.dumps(identity, sort_keys=True))
        path = self.output / canticle / f"{canto:02d}" / f"{unit.line_start}-{unit.line_end}-{key}.json"
        ctx = CantoContext(canticle, canto, list(verses), [unit], state=(path, identity))
        if path.exists() and not force:
            stored = json.loads(path.read_bytes())
            if not isinstance(stored, dict) or stored.get("identity") != identity:
                raise ValueError(f"Review identity mismatch in {path}")
            findings, error = self.parse(json.dumps(stored.get("findings")), unit)
            if error or self.validate(findings, unit)[0]:
                raise ValueError(f"Invalid saved review in {path}")
            ctx.settled_units.add(unit.unit_id)
        return ctx

    def build_user_prompt(self, unit, current, feedback):
        body = json.dumps(unit.payload, ensure_ascii=False)
        return PROMPTS["User Prompt"] + "\n" + body + ("\n" + feedback if feedback else "")

    def parse(self, text, unit):
        try:
            rows = json.loads(text)
        except (ValueError, RecursionError):
            return None, "Expected a JSON array."
        if not isinstance(rows, list):
            return None, "Expected a JSON array."
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"line", "token", "word", "reason"}:
                return None, "Each finding needs line, token, word and reason."
            if any(type(row[k]) is not int for k in ("line", "token")):
                return None, "Coordinates must be integers."
            if any(not isinstance(row[k], str) or not row[k].strip() for k in ("word", "reason")):
                return None, "Supply a surface word and an explanation."
        return rows, ""

    def validate(self, value, unit):
        words = {(r["line"], r["token"]): r["word"] for r in unit.payload["tokens"]}
        hard = []
        for row in value:
            pos = row["line"], row["token"]
            if words.get(pos) != row["word"]:
                hard.append(Violation(pos[0], "citation", f"Check the token and spelling at {pos}."))
        return hard, []

    def save_unit(self, ctx, unit, result):
        if not result.passed or result.value is None:
            return
        path, identity = ctx.state
        path.parent.mkdir(parents=True, exist_ok=True)
        record = dict(identity=identity, findings=result.value, turn_seconds=result.turn_seconds)
        _replace(path, (json.dumps(record, ensure_ascii=False, indent=2) + "\n").encode())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("canticle", choices=api.VALID_CANTICLES)
    parser.add_argument("canto", type=int)
    parser.add_argument("line", type=int, help="Select the complete unit containing this verse")
    parser.add_argument("--guide", type=Path, required=True, help="Reference excerpt to send")
    parser.add_argument("--out", type=Path, default=Path("tmp/reviews"))
    add_harness_args(parser, default_model=None)
    args = parser.parse_args()
    if not args.dry_run and not args.model:
        parser.error("Specify --model or --dry-run")
    if args.max_turns < 1:
        parser.error("--max-turns must be positive")
    config = config_from_args(args)
    try:
        notes = args.guide.read_text(encoding="utf-8").strip()
        if not notes:
            parser.error("The reference excerpt is empty")
        adapter = ReviewAdapter(args.line, notes, args.out, config.model)
        report = CorpusRunner().run([(args.canticle, args.canto)], adapter=adapter, config=config)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0 if report.gate_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
