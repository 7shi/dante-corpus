# Stage 8 — Dante annotation knowledge

## Purpose

A reviewer should be able to start with a linguistic problem, find the
current convention and see previous mistakes across all affected views.
The [integrated annotation store](ARCHITECTURE.md) remains authoritative.
This plan leaves source text, quotes and accepted annotations in place.

## Proposed organization

| Destination | Responsibility |
| --- | --- |
| `docs/rules/` | Current conventions, mechanical derivation, normalization, validation and reviewed exceptions |
| `docs/pitfalls/` | Cross-view cases organized by linguistic phenomenon |
| `docs/history/` | Original correction records, experiments and migration history |
| `resources/` | Shared linguistic resources, including entity dictionaries and review decisions |
| `tools/<task>/` | Task-specific driver, prompt, Makefile and optional reference examples |

Keep each driver's executable prompt beside its adapter. Shared knowledge
can be selected as input without copying it into every prompt. Defer
relocation of existing files until references and provenance are mapped.

## Work sequence

1. **8.1 [Inventory](docs/INVENTORY.md).** Map all six correction histories to phenomena,
   decisions, passage coordinates, tests and unresolved questions.
2. **8.2 [Audit](docs/SKELETON_AUDIT.md).** Compare the skeleton registry, implementation, generator
   and census. Distinguish registered, enabled and observed rules. Measure
   validation results instead of printing a fixed success statement.
3. **8.3 [Predicate specification](skel/RULES.md).** Preserve D, S, N and V identifiers.
   Explain the conditions under which a dependency `xcomp` yields a skeleton
   `attr` or a separate predicate. Check D4 and D7 together.
4. **8.4 [Other conventions](docs/rules/ANNOTATION.md).** Document morphology, pronoun slots,
   dependencies, nominal spans, mentions and cross-view checks.
5. **8.5 [Pitfalls](docs/pitfalls/README.md).** Give each case a stable identifier, scope, passage,
   misleading reading, diagnosis, accepted analysis, review checklist and
   links to its evidence. Distinguish general, historical Italian,
   Dante-specific and passage-specific observations.
6. **8.6 [Verification](docs/VERIFICATION.md).** Check references, token addresses, quotations,
   examples, rule counts and regression tests against the current corpus.
7. **8.7 Reorganization.** Move materials after checking links, prompt
   discovery, scripts and tests. Preserve the original decision records.
8. **8.8 Review experiment.** Compare model findings with and without
   selected guidance on the same held-out passages. Keep the model and
   settings fixed. Exclude examples that disclose the held-out answers.
   Measure missed errors, false positives, review time and model usage.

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

## Reference implementation

The [review adapter](tools/review/driver.py) takes one verse and selects its
complete dependency unit. It sends the entire supplied guide, source verses
and token records. It checks the cited coordinates and spelling. A human
reviewer evaluates the reasoning and uses [EditSession](redesign/INCREMENTAL_UPDATES.md)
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

This driver demonstrates the execution contract. Automatic guide selection
and the comparative experiment remain future work.
