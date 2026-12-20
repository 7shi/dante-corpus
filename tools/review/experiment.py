"""Compare reviews of the same Dante passages with and without a fixed guide."""

import argparse
import csv
import json
import time
from dataclasses import dataclass, replace
from pathlib import Path

from dante_corpus._transaction import _replace
from dante_corpus.harness import CorpusRunner, add_harness_args, config_from_args, load_log, prompt_digest
from .driver import PROMPTS, ReviewAdapter


@dataclass(frozen=True)
class Probe:
    canticle: str
    canto: int
    line: int
    token: int
    word: str
    field: str
    original: object
    change: object


PROBES = (
    Probe("inferno", 4, 1, 1, "Ruppemi", "case", ["dative"], ["accusative"]),
    Probe("purgatorio", 8, 61, 3, "fu", "dep.rel", "aux:pass", "aux"),
    Probe("paradiso", 3, 1, 3, "che", "case", ["nominative"], ["accusative"]),
    Probe("inferno", 26, 49, 6, "udirti", "person", None, "2"),
)
HOLDOUT_PROBES = (
    Probe("inferno", 12, 32, 6, "è", "dep.rel", "aux:pass", "aux"),
    Probe("paradiso", 8, 64, 1, "Fulgeami", "case", ["dative"], ["accusative"]),
    Probe("purgatorio", 2, 77, 2, "abbracciarmi", "person", None, "1"),
    Probe("inferno", 9, 18, 1, "che", "case", ["nominative"], ["accusative"]),
)
SUITES = {"pilot": PROBES, "holdout": HOLDOUT_PROBES}
GUIDE = Path(__file__).with_name("GUIDE.md").read_text(encoding="utf-8").strip()


class Trial(ReviewAdapter):
    name = "paired_review"

    def __init__(self, probe, seeded, guided, directory, model):
        self.probe = probe
        self.seeded = seeded
        self.arm = "guided" if guided else "baseline"
        self.variant = "seeded" if seeded else "control"
        self.root = directory
        super().__init__(probe.line, GUIDE if guided else "", directory / self.arm / self.variant, model)

    def prepare_records(self, records):
        p = self.probe
        row = next(r for r in records if (r["line"], r["token"]) == (p.line, p.token))
        owner = row["dep"] if p.field == "dep.rel" else row
        key = p.field.split(".")[-1]
        if row["word"] != p.word or owner.get(key) != p.original:
            raise ValueError(f"Accepted reading changed at {p.canticle} {p.canto}:{p.line}.{p.token}")
        if self.seeded:
            owner[key] = p.change
        return records


def trials(config, out, count, *, suite="pilot"):
    if suite not in SUITES:
        raise ValueError(f"Unknown probe suite: {suite}")
    probes = SUITES[suite]
    if not 1 <= count <= len(probes):
        raise ValueError(f"Count must be between 1 and {len(probes)} for suite {suite}")
    settings = dict(model=config.model, temperature=config.temperature, max_turns=config.max_turns,
                    max_length=config.max_length, prompt=PROMPTS.digest(), guide=prompt_digest(GUIDE),
                    suite=suite)
    if not GUIDE:
        raise ValueError("Missing experimental guidance")
    root = out / prompt_digest(json.dumps(settings, sort_keys=True))
    for index, probe in enumerate(probes[:count]):
        # Alternate presentation order. Neither condition label enters the payload.
        for seeded in (bool(index % 2), not bool(index % 2)):
            first = bool(index % 2) ^ seeded
            for guided in (first, not first):
                yield Trial(probe, seeded, guided, root, config.model)


def measure(trial, path):
    saved = json.loads(path.read_bytes())
    p = trial.probe
    positions = {(r["line"], r["token"]) for r in saved["findings"]}
    target = (p.line, p.token)
    turns = saved["turn_seconds"]
    responses = [r for r in load_log(path.with_suffix(".log")) if r.get("record") == "llm_response"]
    # Earlier unsuccessful runs can precede the completed attempt in this log.
    responses = responses[-len(turns):]
    row = dict(arm=trial.arm, seeded=trial.seeded, unit=saved["identity"]["unit"],
               change=(f"{p.line}.{p.token} {p.word} {p.field}: {p.original} -> {p.change}"
                       if trial.seeded else "Unchanged"),
               target=[p.line, p.token], field=p.field, hit=trial.seeded and target in positions,
               extra_positions=len(positions - ({target} if trial.seeded else set())),
               seconds=sum(turns), turns=len(turns), artifact=str(path))
    for key in ("input_tokens", "output_tokens", "thought_tokens", "total_tokens"):
        values = [r.get(key) for r in responses]
        row[key] = sum(values) if len(values) == len(turns) and None not in values else None
    return row


def summarize(rows):
    summary = {}
    for arm in ("baseline", "guided"):
        group = [r for r in rows if r["arm"] == arm]
        summary[arm] = dict(
            seeded_units=sum(r["seeded"] for r in group),
            misses=sum(r["seeded"] and not r["hit"] for r in group),
            control_units_flagged=sum(not r["seeded"] and bool(r["extra_positions"]) for r in group),
            extra_positions=sum(r["extra_positions"] for r in group),
            seconds=round(sum(r["seconds"] for r in group), 3),
            turns=sum(r["turns"] for r in group),
        )
        for key in ("input_tokens", "output_tokens", "thought_tokens", "total_tokens"):
            values = [r[key] for r in group]
            summary[arm][key] = sum(values) if None not in values else None
    return summary


def run(config, out, count, *, score_only=False, generate=None, suite="pilot"):
    rows = []
    jobs = list(trials(config, out, count, suite=suite))
    # Preflight all expected readings before the first paid call.
    pending = []
    for trial in jobs:
        p = trial.probe
        address = (p.canticle, p.canto)
        ctx = trial.load_canto(*address)
        path, _ = ctx.state
        pending.append((trial, address, path))
        print(trial.arm, trial.variant, ctx.units[0].unit_id,
              "saved" if ctx.settled_units else "pending")
    for trial, address, path in pending:
        if not score_only and (config.dry_run or not path.exists()):
            current = replace(config, log_path=path.with_suffix(".log"))
            report = CorpusRunner().run([address], adapter=trial, config=current, generate=generate)
            if not report.gate_passed:
                raise ValueError(f"Unsettled review for {address}. Resume with the same settings.")
            if not config.dry_run and config.min_send_interval > 0:
                time.sleep(config.min_send_interval)
        if config.dry_run:
            continue
        ctx = trial.load_canto(*address)
        if not ctx.settled_units or ctx.state[0] != path:
            raise ValueError(f"Missing or changed review: {path}")
        rows.append(measure(trial, path))
    if config.dry_run:
        return
    result = dict(suite=suite, model=config.model, temperature=config.temperature, max_length=config.max_length,
                  max_turns=config.max_turns, guide=prompt_digest(GUIDE), prompt=PROMPTS.digest(),
                  summary=summarize(rows), trials=rows)
    batch = prompt_digest(json.dumps([row["artifact"] for row in rows]))[:12]
    report_path = jobs[0].root / f"comparison-{count}-{batch}.json"
    write_sheet(report_path, rows)
    _replace(report_path, (json.dumps(result, indent=2) + "\n").encode())
    print(json.dumps(result["summary"], indent=2), report_path)
    return result


def write_sheet(report_path, rows):
    """Sort by digest so the grader sees the injected change but not the arm."""
    sheet = report_path.with_suffix(".tsv")
    entries = []
    for row in rows:
        data = Path(row["artifact"]).read_bytes()
        row["id"] = prompt_digest(data.decode())
        entries.append((row["id"], row["unit"], row["change"], json.dumps(json.loads(data)["findings"], ensure_ascii=False)))
    if sheet.exists():
        with sheet.open(encoding="utf-8", newline="") as stream:
            ids = [entry["id"] for entry in csv.DictReader(stream, delimiter="\t")]
        if sorted(ids) != sorted(row["id"] for row in rows):
            raise ValueError(f"Review contents changed. Preserve the old sheet and move it aside: {sheet}")
        return
    with sheet.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t")
        writer.writerow(["id", "unit", "change", "findings", "diagnosed", "false_positives", "review_seconds"])
        for entry in sorted(entries):
            writer.writerow([*entry, "", "", ""])


def grade(report_path):
    """Aggregate a manually checked sheet without contacting a provider."""
    rows = json.loads(report_path.read_bytes())["trials"]
    with report_path.with_suffix(".tsv").open(encoding="utf-8", newline="") as stream:
        entries = list(csv.DictReader(stream, delimiter="\t"))
    grades = {entry["id"]: entry for entry in entries}
    if len(entries) != len(rows) or set(grades) != {row["id"] for row in rows}:
        raise ValueError("Grading sheet does not match these reviews")
    results = summarize(rows)
    for totals in results.values():
        totals.update(reviewed_misses=0, false_positives=0, review_seconds=0)
    for row in rows:
        entry = grades[row["id"]]
        artifact = Path(row["artifact"]).read_bytes()
        if (prompt_digest(artifact.decode()) != row["id"] or entry["unit"] != row["unit"] or entry["change"] != row["change"]
                or json.loads(entry["findings"]) != json.loads(artifact)["findings"]):
            raise ValueError("Review changed after export")
        diagnosed = int(entry["diagnosed"])
        false = int(entry["false_positives"])
        seconds = int(entry["review_seconds"])
        if (diagnosed not in (0, 1) or (diagnosed and not row["seeded"]) or seconds < 0
                or not 0 <= false <= len(json.loads(entry["findings"])) - diagnosed):
            raise ValueError(f"Invalid grades for {row['id']}")
        totals = results[row["arm"]]
        totals["reviewed_misses"] += int(row["seeded"]) - diagnosed
        totals["false_positives"] += false
        totals["review_seconds"] += seconds
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("tmp/review-experiment"))
    parser.add_argument("--suite", choices=sorted(SUITES), default="pilot")
    parser.add_argument("--count", type=int, default=4)
    parser.add_argument("--grade", type=Path, help="Read a comparison JSON and its completed TSV offline")
    parser.add_argument("--score-only", action="store_true")
    add_harness_args(parser, default_model=None)
    args = parser.parse_args()
    if args.grade:
        try:
            print(json.dumps(grade(args.grade), indent=2))
        except (KeyError, TypeError, OSError, ValueError) as exc:
            parser.error(str(exc))
        return
    if not args.model and not args.dry_run:
        parser.error("Specify --model or --dry-run")
    if args.force or args.truncate or args.log_path:
        parser.error("Each trial owns its log. Use a fresh --out for repetitions.")
    if args.max_turns < 1 or (args.dry_run and args.score_only):
        parser.error("Use positive --max-turns and select only one offline mode")
    try:
        run(config_from_args(args), args.out, args.count, score_only=args.score_only, suite=args.suite)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
