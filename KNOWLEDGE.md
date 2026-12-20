# Reviewing Dante annotations

## Evaluate a proposed reading

1. Locate the canto, line and token. Read the complete dependency unit
   and check mentions that cross its boundaries. Record the current
   reading and the proposed alternative.
2. Check the [annotation conventions](docs/rules/ANNOTATION.md) and
   predicate rules in [English](docs/rules/RULES.md) or
   [Japanese](docs/rules/RULES-ja.md). Use the [skeleton audit](docs/SKELETON_AUDIT.md)
   to distinguish mechanical predictions from reviewed exceptions.
3. Compare [worked examples](docs/pitfalls/README.md) and consult the
   [inventory](docs/INVENTORY.md) and [decision history](docs/history/README.md)
   for context. Check historical claims against the current token records.
4. Inspect the [affected fields](docs/WORKFLOW.md#shared-correction-cycle)
   together. Preview accepted corrections in an [editing session](docs/EDITING.md).
   Keep unresolved findings separate. Follow the [verification guide](docs/VERIFICATION.md)
   when updating rules, examples or tests.

## Select review context

Supply only guidance relevant to the construction. For an independent
evaluation, exclude examples and historical notes that reveal the answer.
Keep the passage, model and settings fixed when comparing guides. Record
missed errors, false positives, review time and usage.

## Model execution contract

All new model-backed tasks follow [HARNESS.md](HARNESS.md). Driver code
bridges the corpus and the harness outside the library. Deterministic
inventory, validation and document generation remain offline.

- Load the task's `PROMPT.md` with `load_prompts()` and report its digest.
- Use `CorpusRunner` with a task-specific `LayerAdapter` and the shared
  CLI configuration. Keep provider clients, retry loops and usage accounting
  in the harness.
- Give each unit stable source coordinates. Return structured diagnostics
  for invalid answers. Persist validated results immediately, including
  explicit empty results. Resume from artifacts independently of logs.
- Test with `StubGenerate`. The operator controls credentials and live
  model runs. Keep proposed findings separate from accepted annotations.

## Run a passage review

The [review adapter](tools/review/driver.py) takes one verse and selects its
complete dependency unit. It sends the entire supplied guide, source verses
and token records. It checks the cited coordinates and spelling. A human
reviewer evaluates the reasoning and uses [EditSession](docs/EDITING.md)
for any accepted changes.

Run an offline preview from the repository root.

```bash
make -C tools/review plan
uv run pytest -q tests/test_review_driver.py tests/test_harness_boundary.py
```

The following command makes live calls when run by the operator. Paths
are relative to the repository root. Supply a configured model identifier
in `MODEL` and select only reference material intended for the provider.

```bash
make -C tools/review run MODEL="$MODEL" PASSAGE="paradiso 20 105" GUIDE=tools/review/EXAMPLE.md
```

The default output is `tmp/reviews/<canticle>/NN/<start>-<end>-<digest>.json`.
Its identity includes the unit, model, prompt digest and rendered input
digest. Changing the guide or passage data creates a different checkpoint.
Use separate output directories for independent repetitions or different
sampling settings. The module CLI accepts `--out`, `--force`, `--log` and
the other harness flags. Logs can include prompts and responses.

The [paired review pilot](tools/review/EXPERIMENT.md) reuses this adapter
for four held-out passages with unchanged and deliberately altered inputs.
It compares empty notes with a fixed, example-free guide and supports
offline grading. A live comparison requires an operator-selected model.
