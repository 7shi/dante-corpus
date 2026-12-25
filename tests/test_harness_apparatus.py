"""Deterministic tests for the generic `dante_corpus.harness` framework.

Exercises skills, streaming JSONL logs & atomic resume, reporting (`metrics()`
and `summary()`), bounded unit loops with structured error feedback,
`CorpusRunner` per-unit durability & mid-run interruption recovery, and CLI
argument wiring — all with `StubGenerate` and zero network/model access.
"""

from __future__ import annotations

import argparse
import io
import json
from dataclasses import dataclass, replace
from pathlib import Path

import pytest

from dante_corpus.harness import (
    SLOW_TURN_SECONDS,
    CantoContext,
    CorpusRunner,
    JsonlLog,
    PromptError,
    RunConfig,
    RunReport,
    StubGenerate,
    UnitSpec,
    add_harness_args,
    config_from_args,
    is_log_complete,
    load_log,
    load_prompts,
    run_unit_loop,
)


@dataclass(frozen=True)
class _V:
    line: int
    kind: str
    detail: str


# --- 1. Prompts (`prompts.py`) -----------------------------------------------------------


def test_load_prompts_parses_multiple_l1_sections_and_preserves_l2_and_fences(tmp_path):
    md = tmp_path / "PROMPT.md"
    md.write_text(
        "# System Prompt\n\n"
        "Main instructions.\n\n"
        "## Rules\n\n"
        "```python\n"
        "# not a heading inside code fence\n"
        "x = 1\n"
        "```\n\n"
        "# User Prompt Template\n\n"
        "Solve: {input}\n",
        encoding="utf-8",
    )
    prompts = load_prompts(tmp_path)
    assert list(prompts) == ["System Prompt", "User Prompt Template"]
    assert "## Rules" in prompts["System Prompt"]
    assert "# not a heading inside code fence" in prompts["System Prompt"]
    assert prompts["User Prompt Template"] == "Solve: {input}"

    before = prompts.digest()
    assert load_prompts(md).digest() == before
    md.write_text(md.read_text("utf-8") + "\nExtra.\n", encoding="utf-8")
    assert load_prompts(tmp_path).digest() != before


def test_load_prompts_errors(tmp_path):
    with pytest.raises(PromptError, match="not found"):
        load_prompts(tmp_path / "missing")

    no_h1 = tmp_path / "no_h1.md"
    no_h1.write_text("## Only L2\n\nBody.\n", encoding="utf-8")
    with pytest.raises(PromptError, match="no L1 heading"):
        load_prompts(no_h1)

    dup = tmp_path / "dup.md"
    dup.write_text("# System Prompt\nA\n# System Prompt\nB\n", encoding="utf-8")
    with pytest.raises(PromptError, match="duplicate"):
        load_prompts(dup)

    ok = tmp_path / "ok.md"
    ok.write_text("# System Prompt\nBody.\n", encoding="utf-8")
    with pytest.raises(PromptError, match="missing prompt section"):
        _ = load_prompts(ok)["Unknown"]


# --- 2. Streaming JSONL log (`log.py`) ---------------------------------------------------


def test_jsonl_log_appends_runs_and_survives_torn_tail(tmp_path):
    log_path = tmp_path / "run.log"
    with JsonlLog(log_path) as log:
        log.append({"record": "unit", "unit_id": "inferno:1:1-3", "passed": True})
        assert not is_log_complete(log_path)
        log.write_summary({"units": 1})
    assert is_log_complete(log_path)

    # Simulate a torn trailing line from an interrupted run.
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write('{"record": "unit", "unit_id": "trun')

    # A new run appends after the earlier records (each run keeps its own summary);
    # the torn line is closed off so the next record is not glued onto it.
    with JsonlLog(log_path) as log:
        log.append({"record": "unit", "unit_id": "inferno:1:4-6", "passed": True})
        log.write_summary({"units": 1})

    records = load_log(log_path)
    assert [r["record"] for r in records] == ["unit", "summary", "unit", "summary"]
    assert records[2]["unit_id"] == "inferno:1:4-6"
    assert is_log_complete(log_path)


def test_jsonl_log_truncate_mode_starts_fresh(tmp_path):
    log_path = tmp_path / "run.log"
    with JsonlLog(log_path, append=False) as log:
        log.append({"record": "unit", "unit_id": "a"})
    with JsonlLog(log_path, append=False) as log:
        log.append({"record": "unit", "unit_id": "b"})
    assert [r["unit_id"] for r in load_log(log_path)] == ["b"]


# --- 3. Reporting (`report.py`) ----------------------------------------------------------


def test_run_report_metrics_and_summary():
    report = RunReport(layer="demo", gate_pass_rate=0.95)
    report.add_unit(
        {
            "passed": True,
            "stop_reason": "settled",
            "hard_violations": 0,
            "soft_violations": 0,
            "turn_seconds": [1.5, SLOW_TURN_SECONDS + 5.0],
            "elapsed_seconds": 306.5,
        }
    )
    report.add_canto(
        {
            "passed": True,
            "elapsed_seconds": 310.0,
            "api_retries": 2,
            "api_retry_seconds": 12.5,
        }
    )

    m = report.metrics()
    assert m["units"] == 1
    assert m["passed_units"] == 1
    assert m["gate_passed"] is True
    assert m["slow_turns"] == 1
    assert m["turn_count"] == 2
    assert m["api_retries"] == 2
    assert m["api_retry_seconds"] == 12.5

    text = report.summary()
    assert "layer: demo" in text
    assert "gate >= 95% & 0 hard: PASS" in text
    assert "slow >= 300s: 1" in text
    assert "api retries: 2" in text


# --- 4. Generic unit loop (`loop.py`) ----------------------------------------------------


def test_unit_loop_self_corrects_parse_and_hard_errors():
    unit = UnitSpec(canticle="inferno", canto=1, line_start=1, line_end=3, initial=["seed"])
    stub = StubGenerate(
        [
            "not valid json",
            json.dumps(["bad"]),
            json.dumps(["good"]),
        ]
    )

    def build_prompt(u: UnitSpec, current, feedback: str | None) -> str:
        return f"solve {u.unit_id}\n{feedback or ''}"

    def parse(text: str, _u: UnitSpec):
        data = json.loads(text)  # raises JSONDecodeError on turn 1 -> caught by loop (§7)
        return data, ""

    def validate(val: list[str], _u: UnitSpec):
        if val == ["bad"]:
            return [_V(1, "value", "bad value")], []
        return [], []

    stream = io.StringIO()
    res = run_unit_loop(
        unit=unit,
        generate=stub,
        system_prompt="SYS",
        build_user_prompt=build_prompt,
        parse=parse,
        validate=validate,
        max_turns=3,
        reset_per_turn=True,
        progress_stream=stream,
    )
    assert res.passed is True
    assert res.stop_reason == "settled"
    assert res.value == ["good"]
    assert len(res.attempts) == 3
    assert [a.reason for a in res.attempts] == ["parse_error", "hard_invalid", "accepted"]
    # Fixed-context reset before every turn.
    assert stub.resets == 3
    assert all(len(call) == 2 for call in stub.calls)
    assert "<verdict>" in stub.calls[1][1]["content"]
    assert "bad value" in stub.calls[2][1]["content"]
    assert "turn 3: accepted" in stream.getvalue()


def test_unit_loop_refusal_preserves_initial_on_budget_exhaustion():
    unit = UnitSpec(canticle="inferno", canto=1, line_start=1, line_end=3, initial=["seed"])
    stub = StubGenerate(["bad", "still bad"])

    res = run_unit_loop(
        unit=unit,
        generate=stub,
        system_prompt="SYS",
        build_user_prompt=lambda u, cur, fb: f"{u.unit_id} {fb or ''}",
        parse=lambda text, u: (None, "bad format"),
        max_turns=2,
    )
    assert res.passed is False
    assert res.used_fallback is True
    assert res.value == ["seed"]
    assert res.stop_reason == "budget"


def test_unit_loop_multi_turn_session_mode_keeps_history():
    unit = UnitSpec(canticle="inferno", canto=1, line_start=1, line_end=3)
    stub = StubGenerate(["nope", "ok"])

    res = run_unit_loop(
        unit=unit,
        generate=stub,
        system_prompt="SYS",
        build_user_prompt=lambda u, cur, fb: f"task {u.unit_id}",
        parse=lambda text, u: (text, "") if text == "ok" else (None, "try again"),
        max_turns=2,
        reset_per_turn=False,
    )
    assert res.passed is True
    assert stub.resets == 1
    assert len(stub.calls[0]) == 2  # [system, user]
    assert len(stub.calls[1]) == 4  # [system, user, assistant, feedback-user]


# --- 5. CorpusRunner: per-unit durability, interruption & resume (`runner.py`, `cli.py`) -


class _DemoAdapter:
    name = "demo"

    def __init__(self, out_dir: Path, fail_on_unit: str | None = None):
        self.out_dir = out_dir
        self.fail_on_unit = fail_on_unit
        self.saved_calls: list[str] = []

    def _path(self, canticle: str, canto: int) -> Path:
        return self.out_dir / f"{canticle}_{canto:02d}.json"

    def system_prompt(self) -> str:
        return "SYSTEM"

    def load_canto(self, canticle: str, canto: int, *, force: bool = False) -> CantoContext:
        path = self._path(canticle, canto)
        data = {} if (force or not path.exists()) else json.loads(path.read_text("utf-8"))
        units = [
            UnitSpec(canticle=canticle, canto=canto, line_start=1, line_end=3),
            UnitSpec(canticle=canticle, canto=canto, line_start=4, line_end=6),
        ]
        settled = {u.unit_id for u in units if u.unit_id in data}
        return CantoContext(
            canticle=canticle,
            canto=canto,
            nos=[1, 2, 3, 4, 5, 6],
            units=units,
            settled_units=settled,
            state=data,
        )

    def build_user_prompt(self, unit: UnitSpec, current, feedback: str | None) -> str:
        return f"{unit.unit_id}\n{feedback or ''}"

    def parse(self, text: str, unit: UnitSpec):
        if not text.startswith("OK:"):
            return None, "missing OK prefix"
        return text, ""

    def validate(self, value: str, unit: UnitSpec):
        return [], []

    def save_unit(self, ctx: CantoContext, unit: UnitSpec, result) -> None:
        if self.fail_on_unit == unit.unit_id:
            raise KeyboardInterrupt("simulated mid-canto kill")
        ctx.state[unit.unit_id] = result.value
        path = self._path(ctx.canticle, ctx.canto)
        path.write_text(json.dumps(ctx.state, sort_keys=True), encoding="utf-8")
        self.saved_calls.append(unit.unit_id)


def test_corpus_runner_mid_canto_interrupt_and_resume(tmp_path):
    log_path = tmp_path / "demo.log"
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    runner = CorpusRunner()
    config = RunConfig(
        model="stub:test",
        max_turns=2,
        log_path=log_path,
        use_statusline=False,
    )

    # First run: unit 1 settles and persists immediately; simulated kill on unit 2.
    adapter1 = _DemoAdapter(out_dir, fail_on_unit="inferno:1:4-6")
    stub1 = StubGenerate(["OK:u1", "OK:u2"])
    with pytest.raises(KeyboardInterrupt):
        runner.run(
            [("inferno", 1)],
            adapter=adapter1,
            config=config,
            generate=stub1,
            stream=io.StringIO(),
        )

    # Unit 1 is already durable on disk AND in the JSONL log (without summary marker).
    assert json.loads((out_dir / "inferno_01.json").read_text("utf-8")) == {
        "inferno:1:1-3": "OK:u1"
    }
    assert not is_log_complete(log_path)
    assert [r["unit_id"] for r in load_log(log_path) if r["record"] == "unit"] == [
        "inferno:1:1-3"
    ]

    # Second run: resumes from the artifact, skips unit 1, runs only unit 2, writes summary.
    adapter2 = _DemoAdapter(out_dir)
    stub2 = StubGenerate(["OK:u2"])
    stream = io.StringIO()
    report = runner.run(
        [("inferno", 1)],
        adapter=adapter2,
        config=config,
        generate=stub2,
        stream=stream,
    )
    assert len(stub2.calls) == 1
    assert adapter2.saved_calls == ["inferno:1:4-6"]
    assert report.units == 2
    assert report.passed_units == 2
    assert is_log_complete(log_path)
    assert f"records written to {log_path}" in stream.getvalue()


def test_corpus_runner_ignores_log_when_deciding_what_to_run(tmp_path):
    """The log is only a record: a unit logged as done but absent from the artifact reruns."""
    log_path = tmp_path / "demo.log"
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    config = RunConfig(model="stub:test", log_path=log_path, use_statusline=False)

    CorpusRunner().run(
        [("inferno", 1)],
        adapter=_DemoAdapter(out_dir),
        config=config,
        generate=StubGenerate(["OK:u1", "OK:u2"]),
        stream=io.StringIO(),
    )
    assert len([r for r in load_log(log_path) if r["record"] == "unit"]) == 2

    (out_dir / "inferno_01.json").unlink()
    stub = StubGenerate(["OK:u1", "OK:u2"])
    report = CorpusRunner().run(
        [("inferno", 1)],
        adapter=_DemoAdapter(out_dir),
        config=config,
        generate=stub,
        stream=io.StringIO(),
    )
    assert len(stub.calls) == 2
    assert report.resumed_units == 0


def test_corpus_runner_dry_run_makes_zero_model_calls(tmp_path):
    adapter = _DemoAdapter(tmp_path)
    stub = StubGenerate([])
    stream = io.StringIO()
    report = CorpusRunner().run(
        [("inferno", 1)],
        adapter=adapter,
        config=RunConfig(dry_run=True, use_statusline=False),
        generate=stub,
        stream=stream,
    )
    assert stub.calls == []
    assert report.units == 0
    assert "[dry-run] inferno 1 L1-3" in stream.getvalue()


def test_cli_harness_args_round_trip():
    parser = argparse.ArgumentParser()
    add_harness_args(parser, default_max_turns=4)
    args = parser.parse_args(
        ["-m", "ollama:test", "--max-turns", "5", "--log", "a.log", "--truncate", "--started-at", "1234.5",
         "--step", "2/6"]
    )
    cfg = config_from_args(args)
    assert cfg.model == "ollama:test"
    assert cfg.max_turns == 5
    assert cfg.log_path == "a.log"
    assert cfg.log_append is False
    assert cfg.started_at == 1234.5
    assert cfg.step == (2, 6)
    assert config_from_args(parser.parse_args([])).step is None
    for bad in ("0/6", "7/6", "2", "a/b"):
        with pytest.raises(SystemExit):
            parser.parse_args(["--step", bad])


@pytest.mark.parametrize("step, label", [
    (None, "inferno 1"), ((1, 1), "inferno 1"), ((2, 6), "inferno 1 (2/6)"),
])
def test_progress_bar_shows_the_step(tmp_path, step, label):
    from dante_corpus.harness import HarnessStatusLine

    status = HarnessStatusLine()
    seen = []

    class Watching(_DemoAdapter):
        def build_user_prompt(self, unit, current, feedback):
            seen.extend(task.description for task in status.active_progress.tasks)
            return super().build_user_prompt(unit, current, feedback)

    CorpusRunner().run([("inferno", 1)], adapter=Watching(tmp_path), config=RunConfig(step=step),
                       generate=StubGenerate(lambda messages: "OK:x"), status_line=status)
    assert seen and set(seen) == {label}


def test_progress_bar_follows_the_step_of_each_unit(tmp_path):
    from dante_corpus.harness import HarnessStatusLine

    status = HarnessStatusLine()
    seen = []

    class Passes(_DemoAdapter):
        def load_canto(self, canticle, canto, *, force=False):
            ctx = super().load_canto(canticle, canto, force=force)
            unit = ctx.units[0]
            ctx.units = [replace(unit, unit_id=str(i), step=(i, 3)) for i in (1, 2, 3)]
            return ctx

        def build_user_prompt(self, unit, current, feedback):
            seen.extend(task.description for task in status.active_progress.tasks)
            return super().build_user_prompt(unit, current, feedback)

    CorpusRunner().run([("inferno", 1)], adapter=Passes(tmp_path), config=RunConfig(),
                       generate=StubGenerate(lambda messages: "OK:x"), status_line=status)
    assert seen == ["inferno 1 (1/3)", "inferno 1 (2/3)", "inferno 1 (3/3)"]


def test_relocated_annotation_prompts(monkeypatch, tmp_path):
    """Prompt discovery must work independently of the caller's directory."""
    from pathlib import Path

    from dante_corpus.harness import load_prompts
    from tools.skel import review

    root = Path(__file__).resolve().parents[1]
    monkeypatch.chdir(tmp_path)
    for name in ("morph", "case", "dep", "np", "entity"):
        assert load_prompts(root / "docs/history" / name)["System Prompt"]
    assert review.SYSTEM_PROMPT == load_prompts(root / "tools/skel")["System Prompt"]


@pytest.mark.parametrize("nos, lines, shown", [
    (range(1, 137), (1, 90, 136), ["1/136   1%", "90/136  66%", "136/136 100%"]),
    (range(82, 100), (82, 90, 99), ["82/99   6%", "90/99  50%", "99/99 100%"]),
    (range(88, 100), (82, 99), ["82/99   0%", "99/99 100%"]),      # a quote that starts before the part
])
def test_progress_bar_shows_the_line_and_the_last_line(tmp_path, nos, lines, shown):
    import re

    from dante_corpus.harness import HarnessStatusLine

    status = HarnessStatusLine()
    seen = []

    class Part(_DemoAdapter):
        def load_canto(self, canticle, canto, *, force=False):
            units = [UnitSpec(canticle=canticle, canto=canto, line_start=n, line_end=n) for n in lines]
            return CantoContext(canticle, canto, list(nos), units, state={})

        def build_user_prompt(self, unit, current, feedback):
            progress = status.active_progress
            with status.console.capture() as text:
                status.console.print(progress.make_tasks_table(progress.tasks), width=200)
            seen.append(re.sub(r"\x1b\[[0-9;]*m|[━╸╺]+", "", text.get()))
            return "ask"

    CorpusRunner().run([("inferno", 1)], adapter=Part(tmp_path), config=RunConfig(),
                       generate=StubGenerate(lambda messages: "OK:x"), status_line=status)
    found = [re.search(r"(\d+/\d+)\s+(\d+)%", x).groups() for x in seen]
    assert found == [tuple(re.match(r"(\S+)\s+(\d+)%", x).groups()) for x in shown]
