#!/usr/bin/env python
"""Ask a model the open questions of a canto, one per call. The answers are the raw material of a draft.

  uv run python coref/ask.py inferno -c 10 --show 3                          # look at prompts, no model
  uv run python coref/ask.py inferno -c 10 -m MODEL                          # asks what is not answered yet
  uv run python coref/ask.py --score tmp/coref/answers                       # Inf. 1 and 5 against coref/key/
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Iterator, TextIO

from dante_corpus import api as dc_api
from dante_corpus._paths import ROOT_DIR
from dante_corpus.coref.answer_key import ANSWERS_DIR
from dante_corpus.coref.index import CantoIndex
from dante_corpus.coref.questions import (
    PROMPTS_PATH, SCHEMA, Question, Questions, Reply, answers_path, load_answers, parse_reply, record,
)
from dante_corpus.coref.scoring import score
from dante_corpus.harness import (
    CantoContext, CorpusRunner, JsonlLog, UnitRunResult, UnitSpec, add_harness_args, config_from_args, load_prompts,
)
from dante_corpus.harness.llm import llm7shi_generate
from dante_corpus.harness.statusline import HarnessStatusLine

PROMPTS = load_prompts(PROMPTS_PATH)
ANSWERS = ROOT_DIR / "tmp" / "coref" / "answers"
STEPS = 3


def step_of(question: Question) -> tuple[int, int]:
    """The questions go over a canto three times: in reading order, those asked again, and who the figures are."""
    return 3 if question.kind == "Identity" else 2 if question.id.endswith(":wide") else 1, STEPS


def accepted(question: Question, old: dict) -> bool:
    """A stored answer is sent back like a new one if a check made since then refuses it."""
    return question.kind != "Identity" or parse_reply(f"Answer: {old['answer']}\nLine: {old['line']}", question)[0] is not None


@dataclass
class _State:
    questions: Questions
    path: Path
    records: list[dict] = field(default_factory=list)
    hashes: dict = field(default_factory=dict)      # of the corpus as it was read at the start
    ahead: dict[str, dict] = field(default_factory=dict)    # stored answers whose questions have not come up yet


class QuestionAdapter:
    """`LayerAdapter` over a stream of questions that grows from the answers."""

    name = "questions"

    def __init__(self, root: Path, *, lines: tuple[int, int] | None = None,
                 screen: TextIO | None = None):
        self.root, self.lines = Path(root), lines
        self.screen = screen            # where each question and its answer are announced

    def system_prompt(self) -> str:
        return PROMPTS["System"]

    def prompt_digest(self) -> str:
        return PROMPTS.digest()

    def load_canto(self, canticle: str, canto: int, *, force: bool = False) -> CantoContext:
        questions = Questions(CantoIndex(canticle, canto), lines=self.lines)
        path = answers_path(self.root, canticle, canto)
        stored = {} if force else load_answers(path)
        state = _State(questions, path, hashes=questions.canto.hashes(), ahead=dict(stored))
        ctx = CantoContext(canticle, canto, list(range(questions.range[0], questions.range[1] + 1)),
                           [], state=state)

        def units() -> Iterator[UnitSpec]:
            for q in questions.ask():
                unit = UnitSpec(canticle, canto, *q.at, payload=q, unit_id=f"{canticle}:{canto}:{q.id}",
                                step=step_of(q))
                old = state.ahead.pop(q.id, None)
                if old and old["digest"] == q.digest and accepted(q, old):
                    reply = Reply(old["answer"], old["line"])
                    questions.answer(q, reply)
                    state.records.append(old)
                    ctx.settled_units.add(unit.unit_id)
                else:
                    self._announce(f"\n=== {canticle} {canto}:{q.at[0]} [{q.kind}{', asked again' if q.id.endswith(':wide') else ''}] "
                                   f"{questions.canto.line(q.at[0]).text}\n{q.heading()}\n")
                yield unit

        ctx.units = units()  # type: ignore[assignment]  # a stream: the next depends on the last
        return ctx

    def _announce(self, text: str) -> None:
        if self.screen:
            print(text, file=self.screen, flush=True)

    def build_user_prompt(self, unit: UnitSpec, current: Any | None, feedback: str | None) -> str:
        q: Question = unit.payload
        text = q.prompt()
        return f"{text}\n\n{feedback}" if feedback else text

    def parse(self, text: str, unit: UnitSpec) -> tuple[Reply | None, str]:
        return parse_reply(text, unit.payload)

    def validate(self, value: Reply, unit: UnitSpec) -> tuple[list, list]:
        return [], []

    def summarize_value(self, value: Reply) -> str:
        return value.choice

    def save_unit(self, ctx: CantoContext, unit: UnitSpec, result: UnitRunResult) -> None:
        if result.value is None:
            return
        state: _State = ctx.state
        q: Question = unit.payload
        state.questions.answer(q, result.value)
        self._announce(f"=> {q.describe(result.value.choice)} (deciding line {result.value.line})")
        state.records.append(record(q, result.value))
        state.path.parent.mkdir(parents=True, exist_ok=True)
        rows = [{"schema": SCHEMA, "canticle": ctx.canticle, "canto": ctx.canto,
                 "lines": list(state.questions.range), "corpus_hashes": state.hashes},
                *state.records, *state.ahead.values()]
        temp = state.path.with_suffix(".tmp")
        temp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        temp.replace(state.path)


# --- Command line -------------------------------------------------------------------------

def line_range(text: str) -> tuple[int, int]:
    first, _, last = text.partition("-")
    found = int(first), int(last or first)
    if not 1 <= found[0] <= found[1]:
        raise argparse.ArgumentTypeError(f"not a line range: {text}")
    return found


def show(args, targets) -> None:
    for canticle, canto in targets:
        for index, q in enumerate(Questions(CantoIndex(canticle, canto), lines=args.lines).ask()):
            if index < args.show:
                print(f"=== {canticle} {canto} {q.id}\n{q.prompt()}\n")


def log_paths(root: Path, canticle: str, canto: int) -> tuple[Path, Path]:
    """The run log and the request log of a canto. They are for debugging; nothing reads them back."""
    folder = Path(root) / "logs" / canticle
    return folder / f"{canto:02d}.run.jsonl", folder / f"{canto:02d}.requests.jsonl"


def ask(args, targets) -> bool:
    """Each canto is a run of its own with its own files, so different cantos can be asked at the same time."""
    status = HarnessStatusLine(run_started_at=args.started_at) if HarnessStatusLine else None
    screen = status.stream if status else sys.stderr
    adapter = QuestionAdapter(args.out, lines=args.lines, screen=screen)
    passed = True
    for canticle, canto in targets:
        run_log, request_log = log_paths(args.out, canticle, canto)
        config = replace(config_from_args(args, prompt_digest=PROMPTS.digest()),
                         log_path=run_log)
        with JsonlLog(request_log, append=config.log_append) as requests:
            generate = llm7shi_generate(
                model=config.model, temperature=config.temperature, quiet=not config.verbose,
                file=screen, request_log=requests.stream,
                min_send_interval=config.min_send_interval, max_length=config.max_length)
            report = CorpusRunner().run(
                [(canticle, canto)], adapter=adapter, config=config, generate=generate, status_line=status)
        passed = report.gate_passed and passed
    return passed


def print_scores(folder: Path) -> None:
    for key in sorted(ANSWERS_DIR.glob("*.tsv")):
        canticle, _, canto = key.stem.rpartition("-")
        path = folder / canticle / f"{canto}.jsonl"
        if not path.exists():
            continue
        found = score(path, canticle, int(canto))
        total: Counter = Counter()
        for (_, state), n in found.answers.items():
            total[state] += n
        print(f"{canticle} {int(canto)}: answers {total['right']} right, {total['wrong']} wrong, "
              f"{total['unscored']} unscored; figures {found.figures['right']} right, "
              f"{found.figures['wrong']} wrong, {found.figures['open']} open")
        for x in found.wrong:
            print(f"  wrong     {x}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("canticles", nargs="*", metavar="canticle", help="inferno / purgatorio / paradiso")
    ap.add_argument("-c", "--cantos", help=dc_api.CANTO_SPEC_HELP)
    ap.add_argument("--lines", type=line_range, help="only questions about these verses, e.g. 82-99")
    ap.add_argument("--out", type=Path, default=ANSWERS, help="folder for answers and logs (default: tmp/coref/answers)")
    ap.add_argument("--show", type=int, default=0, metavar="N", help="print the first N prompts and stop")
    ap.add_argument("--score", type=Path, metavar="DIR", help="score the answers in DIR and stop")
    add_harness_args(ap)
    args = ap.parse_args()

    if args.score:
        print_scores(args.score)
        return 0
    if not args.canticles or set(args.canticles) - set(dc_api.VALID_CANTICLES):
        ap.error("name one or more canticles: " + ", ".join(dc_api.VALID_CANTICLES))
    if err := dc_api.check_canto_spec(args.canticles, args.cantos):
        ap.error(err)
    targets = [(c, n) for c in args.canticles for n in dc_api.select_cantos(c, args.cantos)]
    if args.show:
        show(args, targets)
        return 0
    if args.dry_run or args.log_path:
        ap.error("use --show N to look at prompts; logs go to --out")
    if not args.model:
        ap.error("give -m MODEL (or --show N, or --score DIR)")
    return 0 if ask(args, targets) else 3      # 3: some question stayed unanswered


if __name__ == "__main__":
    raise SystemExit(main())
