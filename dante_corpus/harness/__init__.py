"""Generic LLM-in-the-loop corpus processing framework (`docs/HARNESS.md`).

A task implements `LayerAdapter` to use shared execution and reporting.
The review task reads complete units and writes independent checkpoints.

- `llm.py` — stateful `llm7shi.Client` adapter (`llm7shi_generate`), quality
  retry, session-boundary spacing, pacing, `max_length` cap, and `token_usage`.
- `loop.py` — layer-agnostic bounded `run_unit_loop` with non-raising error
  discipline and structured `<verdict>` feedback.
- `runner.py` — `CorpusRunner` driving cantos and units with per-unit immediate
  persistence, `[index/total]` separators, status bar, and streaming JSONL logs.
- `log.py` — `JsonlLog` enforcing append+flush durability and a `summary`
  record per run; write-only (resume is decided from task checkpoints).
- `report.py` — `RunReport` shipping both `metrics()` and `summary()` with gate
  thresholds and summed per-turn/per-canto timings.
- `statusline.py` — `HarnessStatusLine` with 429 retry accounting and a two-clock
  display (run elapsed beside the label from `--started-at` or process start,
  canto elapsed at the far right).
- `cli.py` — standard CLI flags (`add_harness_args`, `config_from_args`).
- `prompts.py` — `load_prompts()` for L1-heading-sectioned `PROMPT.md` files
  with automatic SHA-256 `prompt_digest` recording.
- `fields.py` — `parse_fields()` and `FieldAdapter` for `label: text` answers
  persisted as one JSONL row per unit.
- `testing.py` — `StubGenerate` for deterministic, zero-network testing.

Boundary rule: **nothing under `dante_corpus/harness/` may import anything else
from `dante_corpus`** (`tests/test_harness_boundary.py` enforces this).
"""

from __future__ import annotations

from .cli import add_harness_args, config_from_args
from .fields import FieldAdapter, parse_fields
from .llm import DEFAULT_MODEL, USAGE_PREFIXES, llm7shi_generate, request_context, token_usage
from .log import JsonlLog, is_log_complete, load_log
from .loop import (
    DEFAULT_MAX_TURNS,
    SAMPLE_VIOLATIONS,
    AttemptRecord,
    UnitRunResult,
    UnitSpec,
    Violation,
    format_feedback,
    run_unit_loop,
    violation_dict,
)
from .prompts import PromptError, PromptSet, load_prompts, prompt_digest
from .report import SLOW_TURN_SECONDS, RunReport
from .runner import CantoContext, CorpusRunner, LayerAdapter, RunConfig
from .statusline import (
    HarnessStatusLine,
    progress_separator,
    progress_subseparator,
    retry_delta,
    retry_snapshot,
)
from .testing import StubGenerate

__all__ = [
    "DEFAULT_MAX_TURNS",
    "DEFAULT_MODEL",
    "SAMPLE_VIOLATIONS",
    "SLOW_TURN_SECONDS",
    "USAGE_PREFIXES",
    "AttemptRecord",
    "CantoContext",
    "CorpusRunner",
    "FieldAdapter",
    "HarnessStatusLine",
    "JsonlLog",
    "LayerAdapter",
    "PromptError",
    "PromptSet",
    "RunConfig",
    "RunReport",
    "StubGenerate",
    "UnitRunResult",
    "UnitSpec",
    "Violation",
    "add_harness_args",
    "config_from_args",
    "format_feedback",
    "is_log_complete",
    "llm7shi_generate",
    "load_log",
    "load_prompts",
    "parse_fields",
    "progress_separator",
    "progress_subseparator",
    "prompt_digest",
    "request_context",
    "retry_delta",
    "retry_snapshot",
    "run_unit_loop",
    "token_usage",
    "violation_dict",
]
