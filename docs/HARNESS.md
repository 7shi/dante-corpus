# Harness Guide: Writing Model-Assisted Corpus Tools

Use this guide for **every new script that calls a model**, including
annotation review and knowledge-assisted correction. The current
[review driver](../tools/review/driver.py), [prompts](../tools/review/PROMPT.md),
[Makefile](../tools/review/Makefile) and [offline tests](../tests/test_review_driver.py)
show the complete structure. See the [review workflow](WORKFLOW.md#evaluate-a-proposed-reading)
for linguistic decisions and the [driver instructions](../tools/review/README.md)
for running a passage review.

The operator controls credentials and live model runs. Keep deterministic
inventory, validation and document generation offline.

The [examples](../examples/README.md) show a smaller driver, one call for each scene.

A driver lives outside `dante_corpus/`. It supplies a `LayerAdapter` for
the task and uses `CorpusRunner`, `add_harness_args` and `config_from_args`.
The adapter may work with multiple annotation views in a single unit.
It owns parsing, domain checks, checkpoint identity and persistence.
The harness owns model access, retries, progress and telemetry.

The original six per-layer drivers are available at `541aca1`. See the
[retirement record](history/migration/RETIREMENT.md). The earlier pilot scripts
are historical experiments with their own request loops. Do not use
those loops as templates for new drivers.

---

## 1. Design Philosophy & Architectural Boundaries

### Why a dedicated batch harness exists

Running an LLM over the entire *Divina Commedia* takes minutes to hours per
task. Ad-hoc scripts routinely fail in the same five ways:

1. **Inconsistent or silent operator UI** — each script invents its own
   progress bar format, labels, or raw `print()` calls that clobber the bar or
   stay silent until a canto finishes, making multi-hour runs hard to monitor
   consistently across tasks.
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

`dante_corpus.harness` eliminates all five structurally and gives every
driver one uniform terminal UI.

### Package boundary invariant

[`tests/test_harness_boundary.py`](../tests/test_harness_boundary.py) enforces a
strict two-way import boundary via AST inspection:

- **Nothing under `dante_corpus/harness/` may import anything else from
  `dante_corpus`.** The harness knows nothing about `MorphRow`, `DepRow`,
  `SkelRow`, or `EntityMention` — it operates generically on any adapter's value
  type `T`.
- **Nothing in `dante_corpus/` outside `harness/` may import
  `dante_corpus.harness`.** This keeps `llm7shi`, Rich, and network libraries
  completely off the runtime corpus API's import path (`dante_corpus.api` stays
  fast, deterministic, and zero-model at query time).

Task drivers live in `tools/<task>/` and import both the corpus API and
the execution engine. `LayerAdapter` is the protocol name. One adapter
can inspect all decisions in a dependency unit.

## 2. Start from the review driver

The [review task](../tools/review/driver.py) shows how to build a driver
around a single snapshot. Run its plan and tests offline from the root.

```sh
make -C tools/review plan PASSAGE="paradiso 20 105"
uv run pytest -q tests/test_review_driver.py
```

| File | Responsibility |
| --- | --- |
| [driver.py](../tools/review/driver.py) | Implement the adapter and connect the CLI to the harness |
| [PROMPT.md](../tools/review/PROMPT.md) | Keep the system instructions and user template under named headings |
| [Makefile](../tools/review/Makefile) | Provide a dry run and a separate explicit execution target |
| [test_review_driver.py](../tests/test_review_driver.py) | Check retries, citations, checkpoint identity and empty results offline |

### Read a complete unit

```python
import json
from dante_corpus.annotations import AnnotationStore

snapshot = AnnotationStore().read("paradiso", 20)
unit = snapshot.model.unit(105)
verses = {line.source.no: line.source.text for line in unit.lines}
records = [row for row in map(json.loads, snapshot.data.splitlines())
           if row["line"] in verses]
```

The request for verse 105 includes 103–105. Pass the verses and detached
records to a `UnitSpec`. A review may question a reading in another verse
of that unit. Validate each citation against the same snapshot. Save the
findings separately from accepted annotations. Use an
[editing session](EDITING.md) for accepted corrections.

### Connect the CLI

Use `add_harness_args` and `config_from_args` in the driver entry point.
Pass the targets, adapter and configuration to `CorpusRunner().run`.
Return success only when the report's gate passes. See the
[review driver](../tools/review/driver.py) for an example. Earlier
experiments and prompts are indexed in the [history](history/README.md).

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

[`dante_corpus/harness/loop.py`](../dante_corpus/harness/loop.py) drives each unit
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

Unifying the terminal UI across every task driver is a primary goal of the
harness: whether an operator runs `morph`, `case`, `np`, `dep`, `skel`,
or `entity`, the display layout, progress bar, clocks, and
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
  For a part of a canto it reads `90/99`: the line being worked on and the last
  line of the part. The bar fills by the position within the part.
  Whole-run positions stay on the `[index/total]` major separators.
- **Steps (`--step I/N`)**: when a Makefile or driver goes over the same cantos
  several times (conditions, passages, repetitions), it passes the position of
  each run, and the label reads `inferno 5 (2/6)`. A driver that repeats runs
  itself sets `RunConfig.step`. With one step the label stays `inferno 5`.
  A driver that goes over a canto several times within one run sets
  `UnitSpec.step` on each unit. The label then follows the unit, and the bar
  starts over with each step.
- **Two elapsed clocks (`--started-at`)**: the label-side column shows the
  run's elapsed time — measured from `--started-at` when a Makefile passes it,
  otherwise from the current process's start — and the far-right column shows
  the current canto's elapsed time, restarting with each canto's bar
  (`dual=True`).
- **429 retry accounting**: `HarnessStatusLine` hooks `wait_retry` to count
  silent API backoff retries (`api_retries`, `api_retry_seconds`) per canto and
  roll them into `RunReport`.

### Resume from the artifact, never from the log

`LayerAdapter.load_canto()` reports matching checkpoints in
`CantoContext.settled_units`. The runner skips these units unless
`--force` is set. The review driver checks the unit, model, prompt
digest and rendered input digest. A successful empty list of findings
is a complete result. A failed gate leaves the unit eligible for retry.
Keep checkpoints outside `annotations/`. A log is only an execution record.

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
include ../../model.mk
STARTED_AT ?= $(shell date +%s)
export STARTED_AT
.PRECIOUS: %.log
```

See the [review Makefile](../tools/review/Makefile) for the command that
passes `--started-at` and `--log` to the module from the repository root.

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
from tools.review.driver import ReviewAdapter
from dante_corpus.harness import CorpusRunner, RunConfig, StubGenerate, is_log_complete

def test_review_adapter_with_self_correction_and_resume(tmp_path):
    log_path = tmp_path / "review.log"
    adapter = ReviewAdapter(105, "Check ellipsis.", tmp_path, "stub:test")
    # Turn 1 fails parsing -> <verdict> feedback -> Turn 2 succeeds.
    stub = StubGenerate(["malformed output", "[]"])
    cfg = RunConfig(
        model="stub:test",
        max_turns=2,
        log_path=log_path,
        use_statusline=False,
    )
    report = CorpusRunner().run(
        [("paradiso", 20)], adapter=adapter, config=cfg, generate=stub, stream=io.StringIO()
    )
    assert report.gate_passed is True
    assert len(stub.calls) == 2
    assert is_log_complete(log_path)

    # Second run resumes from the artifact and makes zero model calls.
    stub2 = StubGenerate([])
    CorpusRunner().run(
        [("paradiso", 20)], adapter=adapter, config=cfg, generate=stub2, stream=io.StringIO()
    )
    assert stub2.calls == []
```

See [`tests/test_review_driver.py`](../tests/test_review_driver.py) and
[`tests/test_harness_apparatus.py`](../tests/test_harness_apparatus.py) for full
examples of the review driver and shared execution machinery.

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
- [ ] Prompts live in `tools/<task>/PROMPT.md` under L1 headings (`# System Prompt`, ...)
      and are loaded via `load_prompts()`.
- [ ] `LayerAdapter.prompt_digest()` returns `PROMPTS.digest()`.
- [ ] `LayerAdapter.parse()` and `validate()` return structured errors/violations
      without raising across boundaries.
- [ ] `LayerAdapter.save_unit()` writes settled work to disk immediately (never
      buffered until canto end), skips failed units, and leaves a trace for every
      processed unit — even an empty one — so `load_canto()` can resume from the
      artifact alone.
- [ ] `tools/<task>/Makefile` defines `STARTED_AT`, exports it, passes `--log` and
      `--started-at`, and marks `.PRECIOUS: %.log`.
- [ ] Deterministic `StubGenerate` tests cover the adapter over frozen corpus
      data in `tests/` (zero model/network calls, `uv run pytest` passes).
