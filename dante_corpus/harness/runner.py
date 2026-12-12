"""Corpus-wide LLM execution runner (`HARNESS.md` §4, §5, §6, §9).

Unifies the outer "run every canto and unit through an LLM" skeleton across
layer build drivers (`entity/`, `case/`, `dep/`, `morph/`, `np/`, `skel/`,
`proper_noun/`). A layer supplies a `LayerAdapter`; `CorpusRunner` supplies
everything `HARNESS.md` mandates:

- Lazy `llm7shi_generate` wiring (model access never runs at import time).
- `[index/total]` major separators, per-canto `{canticle} {canto}` Rich status
  bar walking Dante line numbers, run/canto two-clock display (`--started-at`), and 429
  `api_retries` / `api_retry_seconds` tracking.
- Per-unit settlement durability: `adapter.save_unit()` and `JsonlLog.append()`
  run immediately as each unit settles — never buffered to a canto boundary.
- Atomic JSONL resume (`JsonlLog`) with `summary` completion marker and summed
  (never wall-span) timings.
- Standard CLI header, `try/finally` sink close, `records written to ...`, and
  `RunReport.summary()`.
"""

from __future__ import annotations

import contextlib
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Protocol, Sequence

from .llm import DEFAULT_MODEL
from .log import JsonlLog
from .loop import DEFAULT_MAX_TURNS, UnitRunResult, UnitSpec, Violation, run_unit_loop
from .prompts import prompt_digest
from .report import RunReport
from .statusline import (
    HarnessStatusLine,
    progress_separator,
    retry_delta,
    retry_snapshot,
)

__all__ = [
    "CantoContext",
    "CorpusRunner",
    "LayerAdapter",
    "RunConfig",
]


@dataclass
class CantoContext:
    """Per-canto inputs and mutable working state prepared by `LayerAdapter.load_canto`."""

    canticle: str
    canto: int
    nos: list[int]
    units: list[UnitSpec]
    settled_units: set[str] = field(default_factory=set)
    state: Any = None


class LayerAdapter(Protocol):
    """Contract a layer driver implements to plug into `CorpusRunner`."""

    name: str

    def system_prompt(self) -> str: ...

    def load_canto(
        self, canticle: str, canto: int, *, force: bool = False
    ) -> CantoContext: ...

    def build_user_prompt(
        self, unit: UnitSpec, current: Any | None, feedback: str | None
    ) -> str: ...

    def parse(self, text: str, unit: UnitSpec) -> tuple[Any | None, str]: ...

    def validate(
        self, value: Any, unit: UnitSpec
    ) -> tuple[Sequence[Violation], Sequence[Violation]]: ...

    def save_unit(
        self, ctx: CantoContext, unit: UnitSpec, result: UnitRunResult
    ) -> None: ...


@dataclass
class RunConfig:
    """Operator-supplied runtime configuration (populated by `cli.config_from_args`)."""

    model: str = DEFAULT_MODEL
    temperature: float | None = None
    max_turns: int = DEFAULT_MAX_TURNS
    log_path: str | Path | None = None
    resume: bool = True
    verbose: bool = False
    started_at: float | None = None
    min_send_interval: float = 0.0
    max_length: int | None = None
    dry_run: bool = False
    force: bool = False
    reset_per_turn: bool = True
    use_statusline: bool = True
    prompt_digest: str | None = None


class CorpusRunner:
    """Drives a `LayerAdapter` across any selection of `(canticle, canto)` targets."""

    def run(
        self,
        targets: Sequence[tuple[str, int]],
        *,
        adapter: LayerAdapter,
        config: RunConfig,
        generate: Callable[[list[dict]], str] | None = None,
        status_line=None,
        stream=None,
    ) -> RunReport:
        if (
            status_line is None
            and config.use_statusline
            and HarnessStatusLine is not None
            and generate is None
            and not config.dry_run
        ):
            status_line = HarnessStatusLine(run_started_at=config.started_at)
        elif status_line is not None and config.started_at is not None:
            status_line.run_started_at = config.started_at

        out_stream = (
            status_line.stream
            if status_line is not None
            else (stream if stream is not None else sys.stderr)
        )

        gate_rate = float(getattr(adapter, "gate_pass_rate", 1.0))
        report = RunReport(layer=adapter.name, gate_pass_rate=gate_rate)

        mode_tag = " [dry-run]" if config.dry_run else ""
        print(
            f"=== {adapter.name}{mode_tag}: {len(targets)} canto(s), "
            f"model={config.model}, max_turns={config.max_turns} ===",
            file=out_stream,
            flush=True,
        )

        log: JsonlLog | None = None
        logged_units: set[str] = set()
        logged_cantos: set[tuple[str, int]] = set()

        if config.log_path is not None and not config.dry_run:
            log = JsonlLog(config.log_path, resume=config.resume and not config.force)

        try:
            if log is not None:
                prior = log.open()
                for rec in prior:
                    kind = rec.get("record")
                    if kind == "unit":
                        uid = rec.get("unit_id")
                        if uid:
                            logged_units.add(str(uid))
                        report.add_unit(rec)
                    elif kind == "canto_complete":
                        key = (str(rec.get("canticle", "")), int(rec.get("canto", 0)))
                        logged_cantos.add(key)
                        report.add_canto(rec)

            live_generate = generate
            if live_generate is None and not config.dry_run:
                from .llm import llm7shi_generate

                live_generate = llm7shi_generate(
                    model=config.model,
                    temperature=config.temperature,
                    quiet=not config.verbose,
                    file=out_stream,
                    request_log=log.stream if log is not None else None,
                    min_send_interval=config.min_send_interval,
                    max_length=config.max_length,
                )

            sys_prompt = adapter.system_prompt()
            summarize_fn = getattr(adapter, "summarize_value", None)
            equal_fn = getattr(adapter, "equal", None)
            finalize_fn = getattr(adapter, "finalize_canto", None)

            for index, (canticle, canto) in enumerate(targets, start=1):
                progress_separator(
                    f"{canticle} {canto}", index, len(targets), stream=out_stream
                )
                ctx = adapter.load_canto(canticle, canto, force=config.force)
                canto_started = time.monotonic()
                snap = retry_snapshot(status_line)
                canto_passed = True
                ran_any = False

                bar = (
                    status_line.progress(len(ctx.nos), label=f"{canticle} {canto}")
                    if status_line is not None
                    else contextlib.nullcontext()
                )
                with bar as prog:
                    for unit in ctx.units:
                        if prog is not None:
                            prog.update(unit.line_start)

                        already_in_log = not config.force and unit.unit_id in logged_units
                        already_in_artifact = (
                            not config.force and unit.unit_id in ctx.settled_units
                        )
                        if already_in_log or already_in_artifact:
                            if not already_in_log:
                                report.add_unit(
                                    {
                                        "record": "unit",
                                        **unit.coords(),
                                        "passed": True,
                                        "stop_reason": "replayed",
                                        "replayed": True,
                                    }
                                )
                            continue

                        if config.dry_run:
                            print(
                                f"  [dry-run] {canticle} {canto} "
                                f"L{unit.line_start}-{unit.line_end}",
                                file=out_stream,
                                flush=True,
                            )
                            continue

                        assert live_generate is not None
                        result = run_unit_loop(
                            unit=unit,
                            generate=live_generate,
                            system_prompt=sys_prompt,
                            build_user_prompt=adapter.build_user_prompt,
                            parse=adapter.parse,
                            validate=adapter.validate,
                            summarize_value=summarize_fn,
                            equal=equal_fn,
                            max_turns=config.max_turns,
                            reset_per_turn=config.reset_per_turn,
                            progress_stream=out_stream,
                        )
                        ran_any = True
                        if not result.passed:
                            canto_passed = False

                        # §5 structural durability: persist the unit to disk immediately.
                        adapter.save_unit(ctx, unit, result)

                        rec = result.to_record()
                        if log is not None:
                            log.append(rec)
                        report.add_unit(rec)

                if ran_any and callable(finalize_fn):
                    finalize_fn(ctx)

                if not config.dry_run and (
                    ran_any or (canticle, canto) not in logged_cantos
                ):
                    canto_elapsed = round(time.monotonic() - canto_started, 3)
                    canto_rec: dict[str, Any] = {
                        "record": "canto_complete",
                        "canticle": canticle,
                        "canto": canto,
                        "passed": canto_passed,
                        "elapsed_seconds": canto_elapsed,
                    }
                    r_delta = retry_delta(snap, status_line)
                    if r_delta is not None:
                        canto_rec["api_retries"] = r_delta[0]
                        canto_rec["api_retry_seconds"] = round(r_delta[1], 3)
                    if log is not None:
                        log.append(canto_rec)
                    report.add_canto(canto_rec)

            if log is not None and not config.dry_run:
                digest = config.prompt_digest
                if digest is None:
                    digest_fn = getattr(adapter, "prompt_digest", None)
                    digest = digest_fn() if callable(digest_fn) else prompt_digest(sys_prompt)
                extra: dict[str, Any] = {
                    "model": config.model,
                    "prompt_digest": digest,
                }
                log.write_summary(report.metrics(), **extra)
        finally:
            if log is not None:
                log.close()

        if log is not None and not config.dry_run:
            print(f"records written to {log.path}", file=out_stream, flush=True)
        print(report.summary(), file=out_stream, flush=True)
        return report
