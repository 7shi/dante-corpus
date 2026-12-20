# Harness Guide: Writing LLM-in-the-Loop Layer Drivers

Use this guide for **every new script that calls a model**, including
annotation review and knowledge-assisted correction. The current
[review driver](tools/review/driver.py), [prompts](tools/review/PROMPT.md),
[Makefile](tools/review/Makefile) and [offline tests](tests/test_review_driver.py)
show the complete structure. See [KNOWLEDGE.md](KNOWLEDGE.md) for the
Dante-specific review workflow.

A driver lives outside `dante_corpus/`. It supplies a `LayerAdapter` for
the task and uses `CorpusRunner`, `add_harness_args` and `config_from_args`.
The adapter may work with multiple annotation views in a single unit.
It owns parsing, domain checks, checkpoint identity and persistence.
The harness owns model access, retries, progress and telemetry.

The original six per-layer drivers are available at `541aca1`. See the
[retirement record](redesign/RETIREMENT.md). The earlier pilot scripts
are historical experiments with their own request loops. Do not use
those loops as templates for new drivers.

---

## 1. Design Philosophy & Architectural Boundaries

### Why a dedicated batch harness exists

Running an LLM over the entire *Divina Commedia* takes minutes to hours per
layer. Ad-hoc scripts routinely fail in the same five ways:

1. **Inconsistent or silent operator UI** — each script invents its own
   progress bar format, labels, or raw `print()` calls that clobber the bar or
   stay silent until a canto finishes, making multi-hour runs hard to monitor
   consistently across layers.
2. **Expensive interruptions** — buffering results until a canto completes turns
   a Ctrl+C or transient crash into a full re-run (and full API re-cost) of
   already-finished units.
3. **Unmeasured hidden latency** — HTTP 429 retries, thinking tokens, and slow
   outlier turns inflate wall clock invisibly unless instrumented at the single
   send seam.
4. **Exception-driven control flow** — raising on malformed model output aborts
   the loop instead of feeding structured diagnostics back to the model for
   self-correction.
5. **Untestable drivers** — hardcoding `llm7shi.Client` inside build loops
   prevents deterministic CI tests over real frozen corpus data.

`dante_corpus.harness` eliminates all five structurally and gives every layer
driver one uniform terminal UI.

### Package boundary invariant

[`tests/test_harness_boundary.py`](tests/test_harness_boundary.py) enforces a
strict two-way import boundary via AST inspection:

- **Nothing under `dante_corpus/harness/` may import anything else from
  `dante_corpus`.** The harness knows nothing about `MorphRow`, `DepRow`,
  `SkelRow`, or `EntityMention` — it operates generically on any layer's value
  type `T`.
- **Nothing in `dante_corpus/` outside `harness/` may import
  `dante_corpus.harness`.** This keeps `llm7shi`, Rich, and network libraries
  completely off the runtime corpus API's import path (`dante_corpus.api` stays
  fast, deterministic, and zero-model at query time).

Layer drivers (`<layer>/<layer>.py`) sit *outside* `dante_corpus/` and bridge
the two: they import the layer's data/validation module from `dante_corpus` and
the execution engine from `dante_corpus.harness`.

---

## 2. Quickstart: Anatomy of a Compliant Driver

A layer directory needs three files:

```text
<layer>/
├── PROMPT.md        # Prompt(s) declared under L1 headings (# System Prompt, ...)
├── <layer>.py       # LayerAdapter + CLI (add_harness_args / CorpusRunner)
└── Makefile         # .PRECIOUS: %.log and STARTED_AT wiring
```

### Minimal driver skeleton

```python
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from dante_corpus import api, dep
from dante_corpus.harness import (
    CantoContext,
    CorpusRunner,
    UnitRunResult,
    UnitSpec,
    add_harness_args,
    config_from_args,
    load_prompts,
)

PROMPTS = load_prompts(Path(__file__).resolve().parent)
SYSTEM_PROMPT = PROMPTS["System Prompt"]


class MyLayerAdapter:
    name = "my_layer"

    def system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def prompt_digest(self) -> str:
        return PROMPTS.digest()

    def load_canto(
        self, canticle: str, canto: int, *, force: bool = False
    ) -> CantoContext:
        lines = api.canto(canticle, canto).lines()
        nos = [line.no for line in lines]
        texts = [line.text for line in lines]
        text_by_no = dict(zip(nos, texts))
        committed = {} if force else load_existing(canticle, canto)

        units: list[UnitSpec] = []
        settled: set[str] = set()
        for group in dep.sentence_groups(nos, texts, dep.MAX_UNIT_LINES):
            spec = UnitSpec(
                canticle=canticle,
                canto=canto,
                line_start=group[0],
                line_end=group[-1],
                payload={"nos": group, "text_by_no": text_by_no},
            )
            units.append(spec)
            if all(no in committed for no in group):
                settled.add(spec.unit_id)

        return CantoContext(
            canticle=canticle,
            canto=canto,
            nos=nos,
            units=units,
            settled_units=settled,
            state={"committed": committed},
        )

    def build_user_prompt(self, unit: UnitSpec, current, feedback: str | None) -> str:
        body = format_unit_lines(unit.payload["nos"], unit.payload["text_by_no"])
        return f"{body}\n\n{feedback}" if feedback else body

    def parse(self, text: str, unit: UnitSpec) -> tuple[dict | None, str]:
        # Return (parsed_value, "") on success, or (None, "reason") on failure.
        return parse_reply(text, unit.payload["nos"])

    def validate(self, value: dict, unit: UnitSpec) -> tuple[Sequence, Sequence]:
        # Return (hard_violations, soft_violations). Each violation has .line/.kind/.detail.
        return classify_violations(value, unit.payload["nos"])

    def summarize_value(self, value: dict) -> str:
        return f"{sum(len(v) for v in value.values())} row(s)"

    def save_unit(self, ctx: CantoContext, unit: UnitSpec, result: UnitRunResult) -> None:
        # Structural durability: persist to disk immediately when a unit settles.
        if not result.passed or result.value is None:
            return
        ctx.state["committed"].update(result.value)
        write_artifact(ctx.canticle, ctx.canto, ctx.state["committed"])


def main() -> int:
    parser = argparse.ArgumentParser(prog="my_layer.py")
    parser.add_argument("canticles", nargs="+", choices=["inferno", "purgatorio", "paradiso"])
    parser.add_argument("-c", "--canto", help=api.CANTO_SPEC_HELP)
    add_harness_args(parser, default_model=None, default_max_turns=3)
    args = parser.parse_args()

    if err := api.check_canto_spec(args.canticles, args.canto):
        parser.error(err)
    if not args.model and not args.dry_run:
        parser.error("--model is required (or pass --dry-run)")

    targets = [
        (canticle, number)
        for canticle in args.canticles
        for number in api.select_cantos(canticle, args.canto)
    ]
    report = CorpusRunner().run(
        targets,
        adapter=MyLayerAdapter(),
        config=config_from_args(args),
    )
    return 0 if report.gate_passed else 1


if __name__ == "__main__":
    sys.exit(main())
```

### Current drivers

- [Annotation review](tools/review/driver.py) processes a complete dependency
  unit and saves findings independently of the accepted corpus.
- [Proper nouns](proper_noun/proper_noun.py) builds the separate historical seed.

### Historical driver examples at `541aca1`

| Layer | Driver | Prompt File | Notes |
|---|---|---|---|
| Morphology | `morph/morph.py` | [`docs/history/morph/PROMPT.md`](docs/history/morph/PROMPT.md) | Fixed-size line chunks, Markdown table alignment |
| Pronoun case | `case/case.py` | [`docs/history/case/PROMPT.md`](docs/history/case/PROMPT.md) | Sentence-merged chunks, skips chunks with no pronouns |
| Noun phrases | `np/np.py` | [`docs/history/np/PROMPT.md`](docs/history/np/PROMPT.md) | Single `NpAdapter` serving both build and `--fix` |
| Dependencies | `dep/dep.py` | [`docs/history/dep/PROMPT.md`](docs/history/dep/PROMPT.md) | Single `DepAdapter` serving both build and `--fix` |
| Skeleton | `skel/driver_build.py` | [`tools/skel/PROMPT.md`](tools/skel/PROMPT.md) | `SkelAdapter` for build; `skel/driver_fix.py` for 3-stage `--fix` |
| Entities | `entity/entity.py` | [`docs/history/entity/PROMPT.md`](docs/history/entity/PROMPT.md) | Multi-line spans, gazetteer seed as `UnitSpec.initial` fallback |
| Proper nouns | [`proper_noun/proper_noun.py`](proper_noun/proper_noun.py) | [`proper_noun/PROMPT.md`](proper_noun/PROMPT.md) | Multi-section `PROMPT.md` (`# System Prompt` + `# User Prompt Template`) |

---

## 3. Managing Prompts with `PROMPT.md` (`prompts.py`)

### Why `PROMPT.md` instead of Python strings or `SKILL.md`

- **Domain knowledge, not code**: prompts live in Markdown so wording changes
  review and diff independently of Python control flow, and the file text is
  verbatim what the model receives.
- **Provenance via SHA-256**: `load_prompts()` hashes the raw bytes of
  `PROMPT.md`. `CorpusRunner` stamps `prompt_digest` onto every JSONL `summary`
  record so every run is permanently tied to the exact prompt wording that
  produced it.
- **Why not `SKILL.md`?** The Agent Skills (`SKILL.md`) specification is
  designed for general-purpose autonomous agents that dynamically select and
  load skills based on `name`/`description`. A corpus build driver executes a
  fixed, known batch task; keeping plain `PROMPT.md` files avoids conflating
  batch prompt templates with agent skill discovery.

### Format rules

Each prompt in `PROMPT.md` begins with a **level-1 heading** (`# <Name>`).
Headings *inside* a prompt body must use level 2 (`##`) or deeper. Lines
starting with `# ` inside fenced code blocks (```` ``` ```` or `~~~`) are
ignored and preserved as body text.

```markdown
# System Prompt

Instructions for the model...

## Rules

* Rule 1
* Rule 2

# User Prompt Template

Solve this passage:
{passage}
```

Load it with `dante_corpus.harness.load_prompts`:

```python
PROMPTS = load_prompts(Path(__file__).resolve().parent)  # reads PROMPT.md in that dir
SYSTEM_PROMPT = PROMPTS["System Prompt"]
USER_TEMPLATE = PROMPTS["User Prompt Template"]
```

`load_prompts` raises `PromptError` on missing files, missing L1 headings,
duplicate L1 headings, or lookups of undeclared section names.

---

## 4. Implementing `LayerAdapter` & the Bounded Unit Loop (`loop.py`, `runner.py`)

### The bounded loop: fixed context by default

[`dante_corpus/harness/loop.py`](dante_corpus/harness/loop.py) drives each unit
through `run_unit_loop`:

```text
build_user_prompt(unit, current, feedback)
        │
        ▼
   generate([system, user])      ← reset() before each turn (fixed context)
        │
        ▼
   parse(reply, unit)            ── parse error ──▶ <verdict> feedback ──┐
        │                                                                 │
        ▼                                                                 │
   validate(parsed, unit)        ── hard error  ──▶ <verdict> feedback ──┤
        │                                                                 │
        ▼                                                                 │
   accept (update `current`)     ── soft error  ──▶ <verdict> feedback ──┘
        │                                             (stops on fixed point
        ▼                                              or max_turns budget)
   0 hard & 0 soft ──▶ settled
```

**Why fixed-context iteration (`reset_per_turn=True`, the default)?**
Accumulating failed attempts in a multi-turn chat transcript grows request size
linearly with turn count and keeps broken earlier outputs in the model's
attention window. Resetting the backend before each turn and sending only
`[system, user]` (with the current accepted value and `<verdict>` diagnostics)
keeps per-request size a bounded function of the unit alone. Drivers that
explicitly want conversational history within a unit can set
`reset_per_turn=False` on `RunConfig`.

### Error discipline & refusal-is-identity

- **Never raise across loop boundaries**: `parse()` returns `(value | None, error_message)`
  and `validate()` returns `(hard_violations, soft_violations)` where each
  violation structurally matches `Violation` (`.line: int`, `.kind: str`,
  `.detail: str` — `dante_corpus.morph.Violation` matches out of the box).
  Even if `parse()` unexpectedly raises an exception, `run_unit_loop` catches it
  and converts it into `<verdict>` feedback rather than crashing the run.
- **Refusal is the identity morphism**: a parse failure or hard-validation
  failure *never* overwrites `current` (or `UnitSpec.initial`). If the turn
  budget expires without a valid answer, the unit keeps its prior/seed value
  (`result.used_fallback = True`) and `save_unit()` can either preserve the seed
  or leave the unit unwritten for the next run.

### Per-unit durability (`save_unit`)

`CorpusRunner` calls `adapter.save_unit(ctx, unit, result)` **immediately after
each unit settles**, before moving to the next unit. Never accumulate a canto's
rows in memory and flush only at the canto boundary — doing so defeats
interruption resilience.

---

## 5. What the Harness Handles Automatically

By running through `CorpusRunner`, every driver automatically inherits all of
the following without writing a line of boilerplate:

### Model access, quality retry, and pacing (`llm.py`)

- **Lazy `llm7shi` import**: `llm7shi` is imported only inside
  `llm7shi_generate()`, so importing any driver module touches no model or
  network.
- **Stateful `llm7shi.Client` adapter**: mirrors the message prefix by content
  fingerprint so every call rides `Client`'s built-in quality-retry loop
  (automatically regenerating empty or repetitive outputs). `generate.reset()`
  re-creates the `Client` at session boundaries while deliberately preserving
  cross-session pacing (`--min-send-interval`).
- **Session-boundary spacing**: prints one blank line to the shared stream
  before constructing each fresh `Client`, preventing output from colliding with
  the previous turn's final line.
- **Per-call telemetry**: `run_unit_loop` binds `request_context(canticle, canto,
  line_start, line_end, unit_id)` around each call so `llm7shi_generate` logs
  paired `llm_request` / `llm_response` records (including `context_bytes`,
  `output_bytes`, `thought_bytes`, `paced_seconds`, `max_length_retries`, and
  provider-reported `token_usage`) into the shared JSONL log.

### Unified operator UI & live-run observability (`statusline.py`)

Unifying the terminal UI across every layer driver is a primary goal of the
harness: whether an operator runs `morph`, `case`, `np`, `dep`, `skel`,
`entity`, or `proper_noun`, the display layout, progress bar, clocks, and
turn-by-turn feedback look and behave identically. Drivers must **never**
instantiate `llm7shi.statusline.StatusLine` directly or write ad-hoc progress
`print()` calls during a run — `CorpusRunner` owns the entire console lifecycle:

- **One shared Rich console**: streamed model output, `[index/total]` canto
  separators (`progress_separator`), one-line per-turn progress summaries
  (`[inferno 1 L1-3] turn 1: accepted (3 row(s)) (4.2s)`), and the live status
  bar all write through `HarnessStatusLine.stream` so output never clobbers the
  bar. Rich markup parsing stays off (corpus text routinely contains bracket
  fragments).
- **Corpus-grounded progress bar**: one bar per canto labeled
  `{canticle} {canto}` whose numerator walks that canto's Dante line numbers
  (`1..len(nos)`) as each unit starts, rather than an opaque run-level counter.
  Whole-run positions stay on the `[index/total]` major separators.
- **Two elapsed clocks (`--started-at`)**: the label-side column shows the
  run's elapsed time — measured from `--started-at` when a Makefile passes it,
  otherwise from the current process's start — and the far-right column shows
  the current canto's elapsed time, restarting with each canto's bar
  (`dual=True`).
- **429 retry accounting**: `HarnessStatusLine` hooks `wait_retry` to count
  silent API backoff retries (`api_retries`, `api_retry_seconds`) per canto and
  roll them into `RunReport`.

### Resume from the artifact, never from the log

Whether a unit still needs work is decided **only from the layer's own output**:
`LayerAdapter.load_canto()` reads the artifact (e.g. `<layer>/<canticle>/NN.tsv`)
and reports the units it already holds in `CantoContext.settled_units`;
`CorpusRunner` skips exactly those (unless `--force`). The artifact must
therefore record every processed unit, including one whose result is empty —
use a sentinel row where the layer's format would otherwise leave no trace
(`np/`: `start == 0`; `entity/`: `start_token == 0`). A unit that failed its
gate is not written, so the next run retries it.

### Streaming JSONL logs (`log.py`)

When `--log FILE` is passed:

- Each settled unit appends a `{"record": "unit", ...}` line and flushes
  immediately; each canto appends `{"record": "canto_complete", ...}`.
- Each run ends with a `{"record": "summary", "model": ...,
  "prompt_digest": ..., ...metrics}` line (`is_log_complete(path)` checks the
  last record).
- The log is a record, not state: the runner never reads it back. By default a
  new run appends after earlier runs' records (`--truncate` starts the file
  afresh); deleting or editing the log never changes what gets processed.
- **Summed timings only**: summary timings sum per-turn and per-canto durations
  — never a start-to-end wall span, because interruptions make wall spans
  meaningless.

### Two-face reporting (`report.py`) & CLI skeleton (`cli.py`)

- `RunReport` feeds both `metrics()` (embedded in the JSONL `summary` record)
  and `summary()` (printed to the operator) from the same accumulator, showing
  gate status against thresholds (e.g. `gate >= 100% & 0 hard: PASS`), per-turn
  mean/max/`slow_turns` (`SLOW_TURN_SECONDS = 300`), summed canto time, and API
  retries.
- `add_harness_args()` attaches the standard operator flags (`-m`/`--model`,
  `--max-turns`, `--temperature`, `--log`, `--truncate`, `--verbose`,
  `--started-at`, `--min-send-interval`, `--max-length`, `-n`/`--dry-run`,
  `--force`).
- `CorpusRunner.run()` prints the run header, guarantees `log.close()` in a
  `try/finally` block, prints `records written to <path>`, and prints
  `report.summary()`.

---

## 6. Makefile Integration

Any `Makefile` wrapping a harness CLI must include two directives:

```makefile
include ../model.mk

CANTICLES = inferno purgatorio paradiso
STARTED_AT ?= $(shell date +%s)
export STARTED_AT

.PRECIOUS: %.log

all:
	uv run python3 my_layer.py $(CANTICLES) -m $(MODEL) --log my_layer.log --started-at $(STARTED_AT)
```

1. **`.PRECIOUS: %.log` (critical for durability)**: GNU Make deletes the target
   file a recipe was updating when Make itself receives SIGINT/SIGTERM (Ctrl+C).
   Without `.PRECIOUS`, interrupting `make` silently deletes the streamed JSONL
   log, losing the record of the interrupted run.
2. **`STARTED_AT ?= $(shell date +%s)` + `export STARTED_AT`**: computes the run
   start timestamp once and propagates it across recursive `$(MAKE)` calls so
   the status bar's cumulative run clock stays accurate across processes.

---

## 7. Deterministic Testing (`testing.py`)

No test in `tests/` may touch a live model or network. Use `StubGenerate` to
feed scripted raw string replies through your real `LayerAdapter`, real
`PROMPT.md`, real parser, real validator, and real `JsonlLog`:

```python
import io
from dante_corpus.harness import CorpusRunner, RunConfig, StubGenerate, is_log_complete

def test_my_layer_adapter_with_self_correction_and_resume(tmp_path):
    log_path = tmp_path / "my_layer.log"
    adapter = MyLayerAdapter(base_dir=tmp_path, max_units=1)
    # Turn 1 fails parsing -> <verdict> feedback -> Turn 2 succeeds.
    stub = StubGenerate(["malformed output", VALID_REPLY_FOR_UNIT_1])
    cfg = RunConfig(
        model="stub:test",
        max_turns=2,
        log_path=log_path,
        use_statusline=False,
    )
    report = CorpusRunner().run(
        [("inferno", 1)], adapter=adapter, config=cfg, generate=stub, stream=io.StringIO()
    )
    assert report.gate_passed is True
    assert len(stub.calls) == 2
    assert is_log_complete(log_path)

    # Second run resumes from the artifact and makes zero model calls.
    stub2 = StubGenerate([])
    CorpusRunner().run(
        [("inferno", 1)], adapter=adapter, config=cfg, generate=stub2, stream=io.StringIO()
    )
    assert stub2.calls == []
```

See [`tests/test_drivers_harness.py`](tests/test_drivers_harness.py) and
[`tests/test_harness_apparatus.py`](tests/test_harness_apparatus.py) for full
examples of the independent seed driver and shared execution machinery.

---

## 8. Pre-Ship Checklist

### Automatically satisfied by `CorpusRunner` + `add_harness_args`
- [x] Lazy `llm7shi` import; backend injected as a `generate` callable.
- [x] Stateful `Client` adapter with quality retry, pacing, session-boundary
      blank line, and `llm_request`/`llm_response` + `token_usage` logging.
- [x] Bounded `run_unit_loop` with `<verdict>` error feedback and refusal-is-identity.
- [x] `[index/total]` separators, per-turn progress lines, `{canticle} {canto}`
      `HarnessStatusLine`, `--started-at` run/canto two-clock display, and 429 retry counts.
- [x] Streaming JSONL log (`JsonlLog`) with per-unit flush, a per-run summary,
      summed timings, and `prompt_digest`; never read back by the runner.
- [x] `RunReport` shipping `metrics()` and `summary()` with gate thresholds and
      `slow_turns` tracking.
- [x] Standard CLI flags, run header, `try/finally` sink close, and final summary.

### Driver author's checklist
- [ ] Prompts live in `<layer>/PROMPT.md` under L1 headings (`# System Prompt`, ...)
      and are loaded via `load_prompts()`.
- [ ] `LayerAdapter.prompt_digest()` returns `PROMPTS.digest()`.
- [ ] `LayerAdapter.parse()` and `validate()` return structured errors/violations
      without raising across boundaries.
- [ ] `LayerAdapter.save_unit()` writes settled work to disk immediately (never
      buffered until canto end), skips failed units, and leaves a trace for every
      processed unit — even an empty one — so `load_canto()` can resume from the
      artifact alone.
- [ ] `<layer>/Makefile` defines `STARTED_AT`, exports it, passes `--log` and
      `--started-at`, and marks `.PRECIOUS: %.log`.
- [ ] Deterministic `StubGenerate` tests cover the adapter over frozen corpus
      data in `tests/` (zero model/network calls, `uv run pytest` passes).
