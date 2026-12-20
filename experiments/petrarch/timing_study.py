"""Harness-backed independent timing study for Petrarch morphology proposals.

Compares `unique` vs `combined` (unique + unanimous neighbor) transfer policies
across fresh held-out passages using `dante_corpus.harness`, records per-turn
latency and token usage, and exports a blind adjudication TSV for third-party
scoring without policy labels.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import time
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path

from dante_corpus import italian, morph, transfer
from dante_corpus._transaction import _replace
from dante_corpus.harness import (
    CantoContext,
    CorpusRunner,
    UnitRunResult,
    UnitSpec,
    add_harness_args,
    config_from_args,
    load_log,
    load_prompts,
    prompt_digest,
)

ROOT = Path(__file__).parent
PROMPTS = load_prompts(ROOT)
SYSTEM_PROMPT = PROMPTS["System Prompt"]
USER_TEMPLATE = PROMPTS["User Prompt Template"]
POLICIES = ("unique", "combined")
MORPH_FIELDS = italian.FEATURES  # (lemma, pos, gender, number, person, tense, mood)
ALL_RECORD_FIELDS = ("line", "token", "word", *MORPH_FIELDS, "note")
_JSON_FENCE_RE = re.compile(r"```(?:json)?\s*\n(.*?)\n```", re.DOTALL)


def _strip_json(reply: str) -> str:
    m = _JSON_FENCE_RE.search(reply)
    return m.group(1).strip() if m else reply.strip()


def _normalize_source(text: str) -> str:
    return text.replace("’", "'")


def _filter_proposals(draft_lines: list[dict], policy: str) -> list[dict]:
    """Build policy-specific proposal payload without exposing the policy name."""
    out = []
    for line in draft_lines:
        tokens = []
        for tok in line["tokens"]:
            preferred = tok["preferred"] if (policy == "combined" or tok["basis"] == "unique") else None
            entry: dict[str, object] = {
                "token": tok["token"],
                "word": tok["word"],
                "preferred": preferred,
                "options": [opt["features"] for opt in tok["options"]],
            }
            tokens.append(entry)
        out.append({"line": line["line"], "text": line["text"], "tokens": tokens})
    return out


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class PassageSpec:
    name: str
    path: Path
    source: str
    source_sha256: str


def load_passage(path: Path) -> PassageSpec:
    raw = path.read_text(encoding="utf-8")
    normalized = _normalize_source(raw).strip()
    if not normalized:
        raise ValueError(f"Empty passage file: {path}")
    return PassageSpec(
        name=path.stem,
        path=path,
        source=normalized,
        source_sha256=_sha256_text(raw),
    )


class MorphTimingAdapter:
    """LayerAdapter running one passage under one proposal policy."""

    name = "petrarch_timing"
    required_ok_rate = 1.0

    def __init__(
        self,
        passage: PassageSpec,
        policy: str,
        proposals: list[dict],
        artifact_path: Path,
        model: str,
    ) -> None:
        self.passage = passage
        self.policy = policy
        self.proposals = proposals
        self.artifact_path = artifact_path
        self.model = model
        self._payload = json.dumps(proposals, ensure_ascii=False, indent=2)
        self._input_digest = prompt_digest(f"{passage.source_sha256}\n{self._payload}")
        self._expected_tokens: dict[int, list[str]] = {
            line["line"]: [t["word"] for t in line["tokens"]] for line in proposals
        }
        self._line_texts: dict[int, str] = {line["line"]: line["text"] for line in proposals}

    def prompt_digest(self) -> str:
        return PROMPTS.digest()

    def identity(self) -> dict[str, str]:
        return {
            "passage": self.passage.name,
            "source_sha256": self.passage.source_sha256,
            "model": self.model,
            "prompt_digest": self.prompt_digest(),
            "input_digest": self._input_digest,
        }

    def load_canto(self, canticle: str, number: int, *, force: bool = False) -> CantoContext:
        nos = sorted(self._expected_tokens)
        unit_id = f"{self.passage.name}:L{nos[0]}-{nos[-1]}"
        unit = UnitSpec(
            canticle=canticle,
            canto=number,
            line_start=nos[0],
            line_end=nos[-1],
            payload=self.proposals,
            unit_id=unit_id,
        )
        settled: set[str] = set()
        if not force and self.artifact_path.exists():
            saved = json.loads(self.artifact_path.read_text(encoding="utf-8"))
            if saved.get("identity") == self.identity():
                settled.add(unit_id)
        return CantoContext(
            canticle=canticle,
            canto=number,
            nos=nos,
            units=[unit],
            settled_units=settled,
            state=(self.artifact_path, self.identity()),
        )

    def system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def build_user_prompt(
        self,
        unit: UnitSpec,
        current: list[dict] | None,
        feedback: str | None,
    ) -> str:
        passage_block = "\n".join(
            f"{no}: {self._line_texts[no]}" for no in sorted(self._line_texts)
        )
        fb = f"\n## Feedback on previous attempt\n\n{feedback}\n" if feedback else ""
        return USER_TEMPLATE.format(
            passage=passage_block,
            proposals=self._payload,
            feedback_block=fb,
        )

    def parse(self, reply: str, unit: UnitSpec) -> tuple[list[dict] | None, str | None]:
        try:
            data = json.loads(_strip_json(reply))
        except json.JSONDecodeError as exc:
            return None, f"Invalid JSON: {exc}"
        if not isinstance(data, list):
            return None, "Expected a JSON array of token objects"
        rows: list[dict] = []
        for idx, item in enumerate(data, start=1):
            if not isinstance(item, dict):
                return None, f"Element {idx} is not an object"
            missing = [k for k in ("line", "token", "word", "lemma", "pos") if k not in item]
            if missing:
                return None, f"Element {idx} missing keys: {', '.join(missing)}"
            try:
                line_no = int(item["line"])
                tok_no = int(item["token"])
            except (TypeError, ValueError):
                return None, f"Element {idx} has non-integer line/token"
            word = str(item["word"]).strip()
            expected_words = self._expected_tokens.get(line_no)
            if expected_words and 1 <= tok_no <= len(expected_words):
                fixed = morph.strip_word_punct(word, expected_words[tok_no - 1])
                if fixed is not None:
                    word = fixed
            row = {
                "line": line_no,
                "token": tok_no,
                "word": word,
                "note": str(item.get("note", "") or "").strip(),
            }
            for field in MORPH_FIELDS:
                val = str(item.get(field, "") or "").strip()
                row[field] = "" if val == "-" else val
            rows.append(row)
        return rows, None

    def validate(
        self,
        value: list[dict],
        unit: UnitSpec,
    ) -> tuple[list[morph.Violation], list[morph.Violation]]:
        hard: list[morph.Violation] = []
        soft: list[morph.Violation] = []
        by_line: dict[int, list[dict]] = {}
        seen: set[tuple[int, int]] = set()
        for row in value:
            key = (row["line"], row["token"])
            if key in seen:
                hard.append(morph.Violation(row["line"], "duplicate", f"duplicate token {key[0]}.{key[1]}"))
                continue
            seen.add(key)
            by_line.setdefault(row["line"], []).append(row)

        for no, expected_words in self._expected_tokens.items():
            line_rows = sorted(by_line.get(no, ()), key=lambda r: r["token"])
            if len(line_rows) != len(expected_words):
                hard.append(
                    morph.Violation(
                        no, "count",
                        f"expected {len(expected_words)} tokens, got {len(line_rows)}",
                    )
                )
                continue
            morph_rows: list[morph.MorphRow] = []
            for idx, (row, expected) in enumerate(zip(line_rows, expected_words), start=1):
                if row["token"] != idx:
                    hard.append(morph.Violation(no, "token", f"expected token {idx}, got {row['token']}"))
                if row["word"] != expected:
                    hard.append(
                        morph.Violation(no, "word", f"token {idx}: expected {expected!r}, got {row['word']!r}")
                    )
                morph_rows.append(
                    morph.MorphRow(
                        word=row["word"],
                        lemma=row["lemma"],
                        pos=row["pos"],
                        gender=row["gender"],
                        number=row["number"],
                        person=row["person"],
                        tense=row["tense"],
                        mood=row["mood"],
                        note=row["note"],
                    )
                )
            for v in morph.validate_line(no, self._line_texts[no], morph_rows):
                hard.append(v)

        extra_lines = sorted(set(by_line) - set(self._expected_tokens))
        for no in extra_lines:
            hard.append(morph.Violation(no, "line", f"unexpected line {no}"))
        return hard, soft

    def save_unit(self, ctx: CantoContext, unit: UnitSpec, result: UnitRunResult) -> None:
        if not result.passed or result.value is None:
            return
        payload = {
            "identity": self.identity(),
            "passage": self.passage.name,
            "policy": self.policy,
            "tokens": len(result.value),
            "turn_seconds": list(result.turn_seconds),
            "turns": len(result.turn_seconds),
            "rows": result.value,
        }
        self.artifact_path.parent.mkdir(parents=True, exist_ok=True)
        _replace(
            self.artifact_path,
            (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
        )


def _trial_jobs(passages: list[PassageSpec], rules, config, out: Path):
    settings = {
        "model": config.model,
        "temperature": config.temperature,
        "max_turns": config.max_turns,
        "max_length": config.max_length,
        "prompt": PROMPTS.digest(),
    }
    root = out / prompt_digest(json.dumps(settings, sort_keys=True))
    jobs: list[MorphTimingAdapter] = []
    for index, passage in enumerate(passages):
        draft_lines = rules.draft(passage.source)
        # Alternate policy order across passages to balance presentation order.
        order = POLICIES if index % 2 == 0 else (POLICIES[1], POLICIES[0])
        for policy in order:
            proposals = _filter_proposals(draft_lines, policy)
            artifact = root / policy / f"{passage.name}.json"
            jobs.append(MorphTimingAdapter(passage, policy, proposals, artifact, config.model))
    return root, jobs


def _measure_trial(adapter: MorphTimingAdapter) -> dict[str, object]:
    saved = json.loads(adapter.artifact_path.read_text(encoding="utf-8"))
    turns = saved["turn_seconds"]
    log_path = adapter.artifact_path.with_suffix(".log")
    responses = [
        r for r in (load_log(log_path) if log_path.exists() else [])
        if r.get("record") == "llm_response"
    ]
    responses = responses[-len(turns):] if turns else []
    row: dict[str, object] = {
        "passage": adapter.passage.name,
        "policy": adapter.policy,
        "tokens": saved["tokens"],
        "seconds": round(sum(turns), 4),
        "turns": len(turns),
        "artifact": str(adapter.artifact_path),
    }
    for key in ("input_tokens", "output_tokens", "thought_tokens", "total_tokens"):
        values = [r.get(key) for r in responses]
        row[key] = sum(values) if len(values) == len(turns) and None not in values else None
    return row


def summarize(
    trials: list[dict[str, object]],
    *,
    input_rate_per_1m: float | None = None,
    output_rate_per_1m: float | None = None,
) -> dict[str, dict[str, object]]:
    out: dict[str, dict[str, object]] = {}
    for policy in POLICIES:
        group = [t for t in trials if t["policy"] == policy]
        tokens = sum(int(t["tokens"]) for t in group)
        seconds = round(sum(float(t["seconds"]) for t in group), 4)
        entry: dict[str, object] = {
            "passages": len(group),
            "tokens": tokens,
            "seconds": seconds,
            "turns": sum(int(t["turns"]) for t in group),
            "seconds_per_1k_tokens": round(seconds * 1000.0 / tokens, 3) if tokens else None,
        }
        for key in ("input_tokens", "output_tokens", "thought_tokens", "total_tokens"):
            values = [t[key] for t in group]
            total = sum(values) if values and None not in values else None
            entry[key] = total
        if (
            tokens
            and input_rate_per_1m is not None
            and output_rate_per_1m is not None
            and entry["input_tokens"] is not None
            and entry["output_tokens"] is not None
        ):
            cost = (
                entry["input_tokens"] * input_rate_per_1m / 1_000_000.0
                + entry["output_tokens"] * output_rate_per_1m / 1_000_000.0
            )
            entry["cost"] = round(cost, 6)
            entry["cost_per_1k_tokens"] = round(cost * 1000.0 / tokens, 6)
        else:
            entry["cost"] = None
            entry["cost_per_1k_tokens"] = None
        out[policy] = entry
    return out


def _features_dict(row: dict) -> dict[str, str]:
    return {field: row[field] for field in MORPH_FIELDS}


def _option_order(passage: str, key: str) -> tuple[str, str]:
    """Deterministic blind assignment of policies to Option A / Option B."""
    digest = hashlib.sha256(f"{passage}:{key}".encode("utf-8")).digest()
    return ("unique", "combined") if digest[0] % 2 == 0 else ("combined", "unique")


def write_adjudication_sheet(report_path: Path, trials: list[dict[str, object]]) -> Path:
    """Write a blind TSV of disagreements between policies without policy labels."""
    sheet = report_path.with_suffix(".tsv")
    by_passage: dict[str, dict[str, dict]] = {}
    for trial in trials:
        saved = json.loads(Path(str(trial["artifact"])).read_text(encoding="utf-8"))
        by_passage.setdefault(str(trial["passage"]), {})[str(trial["policy"])] = {
            f"{r['line']}.{r['token']}": r for r in saved["rows"]
        }

    entries: list[tuple[str, str, str, str, str, str]] = []
    for passage, policies in sorted(by_passage.items()):
        if set(policies) != set(POLICIES):
            continue
        u_rows, c_rows = policies["unique"], policies["combined"]
        for key in sorted(u_rows, key=lambda k: tuple(map(int, k.split(".")))):
            u_feat = _features_dict(u_rows[key])
            c_feat = _features_dict(c_rows[key])
            if u_feat == c_feat:
                continue
            first_pol, second_pol = _option_order(passage, key)
            opt_a = json.dumps(_features_dict(policies[first_pol][key]), ensure_ascii=False, sort_keys=True)
            opt_b = json.dumps(_features_dict(policies[second_pol][key]), ensure_ascii=False, sort_keys=True)
            item_id = prompt_digest(f"{passage}|{key}|{opt_a}|{opt_b}")
            entries.append((item_id, passage, key, u_rows[key]["word"], opt_a, opt_b))

    if sheet.exists():
        with sheet.open(encoding="utf-8", newline="") as stream:
            existing_ids = [row["id"] for row in csv.DictReader(stream, delimiter="\t")]
        if sorted(existing_ids) != sorted(e[0] for e in entries):
            raise ValueError(f"Adjudication sheet does not match current trials: {sheet}")
        return sheet

    with sheet.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t")
        writer.writerow([
            "id", "passage", "key", "word", "option_a", "option_b",
            "chosen", "other_json", "adjudication_seconds",
        ])
        for entry in sorted(entries):
            writer.writerow([*entry, "", "", ""])
    return sheet


def adjudicate(
    report_path: Path,
    *,
    input_rate_per_1m: float | None = None,
    output_rate_per_1m: float | None = None,
) -> dict[str, object]:
    """Score both policies against agreed tokens plus a completed blind adjudication TSV."""
    report = json.loads(report_path.read_text(encoding="utf-8"))
    trials = report["trials"]
    sheet = report_path.with_suffix(".tsv")
    with sheet.open(encoding="utf-8", newline="") as stream:
        decisions = {row["id"]: row for row in csv.DictReader(stream, delimiter="\t")}

    by_passage: dict[str, dict[str, dict]] = {}
    for trial in trials:
        saved = json.loads(Path(str(trial["artifact"])).read_text(encoding="utf-8"))
        by_passage.setdefault(str(trial["passage"]), {})[str(trial["policy"])] = {
            f"{r['line']}.{r['token']}": r for r in saved["rows"]
        }

    summary = summarize(
        trials,
        input_rate_per_1m=input_rate_per_1m,
        output_rate_per_1m=output_rate_per_1m,
    )
    for policy in POLICIES:
        summary[policy].update(
            matched_tokens=0,
            disagreements=0,
            corrections=0,
            agreement=0.0,
            corrections_per_1k_tokens=0.0,
        )
    adjudication_seconds = 0
    adjudicated_items = 0
    seen_ids: set[str] = set()

    for passage, policies in sorted(by_passage.items()):
        u_rows, c_rows = policies["unique"], policies["combined"]
        for key in sorted(u_rows, key=lambda k: tuple(map(int, k.split(".")))):
            u_feat = _features_dict(u_rows[key])
            c_feat = _features_dict(c_rows[key])
            if u_feat == c_feat:
                summary["unique"]["matched_tokens"] += 1
                summary["combined"]["matched_tokens"] += 1
                continue

            first_pol, second_pol = _option_order(passage, key)
            opt_a_dict = _features_dict(policies[first_pol][key])
            opt_b_dict = _features_dict(policies[second_pol][key])
            opt_a = json.dumps(opt_a_dict, ensure_ascii=False, sort_keys=True)
            opt_b = json.dumps(opt_b_dict, ensure_ascii=False, sort_keys=True)
            item_id = prompt_digest(f"{passage}|{key}|{opt_a}|{opt_b}")
            if item_id not in decisions:
                raise ValueError(f"Missing adjudication decision for {passage} {key} ({item_id})")
            seen_ids.add(item_id)
            row = decisions[item_id]
            if row["passage"] != passage or row["key"] != key or row["option_a"] != opt_a or row["option_b"] != opt_b:
                raise ValueError(f"Adjudication sheet modified after export at {passage} {key}")
            chosen = row["chosen"].strip().lower()
            if chosen == "a":
                gold = opt_a_dict
            elif chosen == "b":
                gold = opt_b_dict
            elif chosen == "other":
                gold = json.loads(row["other_json"])
                if set(gold) != set(MORPH_FIELDS):
                    raise ValueError(f"Invalid other_json fields at {passage} {key}")
            else:
                raise ValueError(f"Invalid choice {row['chosen']!r} at {passage} {key} (expected a, b, or other)")
            secs = int(row["adjudication_seconds"])
            if secs < 0:
                raise ValueError(f"Negative adjudication_seconds at {passage} {key}")
            adjudication_seconds += secs
            adjudicated_items += 1

            for policy, feat in (("unique", u_feat), ("combined", c_feat)):
                summary[policy]["disagreements"] += 1
                if feat == gold:
                    summary[policy]["matched_tokens"] += 1
                else:
                    summary[policy]["corrections"] += 1

    if seen_ids != set(decisions):
        raise ValueError("Adjudication sheet contains extra rows not matching this report")

    for policy in POLICIES:
        tokens = int(summary[policy]["tokens"])
        matched = int(summary[policy]["matched_tokens"])
        corr = int(summary[policy]["corrections"])
        summary[policy]["agreement"] = round(matched / tokens, 4) if tokens else 0.0
        summary[policy]["corrections_per_1k_tokens"] = round(corr * 1000.0 / tokens, 2) if tokens else 0.0

    return {
        "report": str(report_path),
        "adjudicated_items": adjudicated_items,
        "adjudication_seconds": adjudication_seconds,
        "summary": summary,
    }


def run(
    config,
    passages: list[Path],
    out: Path,
    *,
    score_only: bool = False,
    generate=None,
    rules=None,
    input_rate_per_1m: float | None = None,
    output_rate_per_1m: float | None = None,
) -> dict[str, object] | None:
    specs = [load_passage(p) for p in passages]
    if len({s.name for s in specs}) != len(specs):
        raise ValueError("Passage filenames must have distinct stems")
    trained = rules if rules is not None else transfer.train()
    root, jobs = _trial_jobs(specs, trained, config, out)

    for idx, adapter in enumerate(jobs, start=1):
        ctx = adapter.load_canto("petrarch", idx)
        print(adapter.policy, ctx.units[0].unit_id, "saved" if ctx.settled_units else "pending")

    rows: list[dict[str, object]] = []
    for idx, adapter in enumerate(jobs, start=1):
        if not score_only and (config.dry_run or not adapter.artifact_path.exists()):
            if not config.dry_run:
                adapter.artifact_path.parent.mkdir(parents=True, exist_ok=True)
            current = replace(config, log_path=adapter.artifact_path.with_suffix(".log"))
            report = CorpusRunner().run(
                [("petrarch", idx)], adapter=adapter, config=current, generate=generate
            )
            if not report.gate_passed:
                raise ValueError(f"Unsettled review for {adapter.passage.name} ({adapter.policy})")
            if not config.dry_run and config.min_send_interval > 0:
                time.sleep(config.min_send_interval)
        if config.dry_run:
            continue
        ctx = adapter.load_canto("petrarch", idx)
        if not ctx.settled_units:
            raise ValueError(f"Missing or changed review: {adapter.artifact_path}")
        rows.append(_measure_trial(adapter))

    if config.dry_run:
        return None

    result: dict[str, object] = {
        "model": config.model,
        "temperature": config.temperature,
        "max_length": config.max_length,
        "max_turns": config.max_turns,
        "prompt": PROMPTS.digest(),
        "passages": [{"name": s.name, "path": str(s.path), "sha256": s.source_sha256} for s in specs],
        "summary": summarize(
            rows,
            input_rate_per_1m=input_rate_per_1m,
            output_rate_per_1m=output_rate_per_1m,
        ),
        "trials": rows,
    }
    batch = prompt_digest(json.dumps([r["artifact"] for r in rows]))[:12]
    report_path = root / f"timing-{len(specs)}-{batch}.json"
    sheet_path = write_adjudication_sheet(report_path, rows)
    result["adjudication_sheet"] = str(sheet_path)
    _replace(report_path, (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    print(json.dumps(result["summary"], indent=2), report_path)
    return result


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="python -m experiments.petrarch.timing_study",
        description=__doc__,
    )
    parser.add_argument(
        "--passages", nargs="+", type=Path, default=[ROOT / "rvf02.txt"],
        help="Held-out Italian verse text files to compare across policies",
    )
    parser.add_argument("--out", type=Path, default=Path("tmp/petrarch-timing"))
    parser.add_argument("--score-only", action="store_true")
    parser.add_argument("--adjudicate", type=Path, help="Score a timing JSON using its completed blind TSV")
    parser.add_argument("--input-rate", type=float, default=None, help="Input token rate per 1M tokens")
    parser.add_argument("--output-rate", type=float, default=None, help="Output token rate per 1M tokens")
    add_harness_args(parser, default_model=None)
    args = parser.parse_args(argv)

    if args.adjudicate:
        try:
            print(json.dumps(
                adjudicate(
                    args.adjudicate,
                    input_rate_per_1m=args.input_rate,
                    output_rate_per_1m=args.output_rate,
                ),
                ensure_ascii=False, indent=2,
            ))
        except (KeyError, TypeError, OSError, ValueError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            raise SystemExit(1) from None
        return

    if not args.model and not args.dry_run:
        parser.error("Specify --model or --dry-run")
    if args.force or args.truncate or args.log_path:
        parser.error("Each trial owns its log. Use a fresh --out for repetitions.")
    if args.max_turns < 1 or (args.dry_run and args.score_only):
        parser.error("Use positive --max-turns and select only one offline mode")
    try:
        run(
            config_from_args(args),
            args.passages,
            args.out,
            score_only=args.score_only,
            input_rate_per_1m=args.input_rate,
            output_rate_per_1m=args.output_rate,
        )
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
