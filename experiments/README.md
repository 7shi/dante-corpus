# Annotation experiments

Use the [workflow](../docs/WORKFLOW.md) for a fresh draft and the
[editing guide](../docs/EDITING.md) for corrections. These studies explain
the choices behind those procedures.

| Question | Study |
| --- | --- |
| Which fields can be recovered from other decisions? | [Inventory](INVENTORY.md) and [reconstruction](RECONSTRUCTION.md) |
| Which proposals transfer to unseen passages? | [Dante](TRANSFER.md), [Petrarch sources and pilot](petrarch/README.md) and [second sonnet](petrarch/BENCHMARK.md) |
| How local are corrections in each format? | [Verse storage](STORAGE.md) and [token benchmark](TOKEN_BENCHMARK.md) |
| What can be built from the source alone? | [Inferno 1 with and without dictionary hints](BOOTSTRAP.md) and [refinement](REFINE.md) |

[`coref/`](coref/) holds the questions, the drafting of the answers and the scoring for [coreference](../docs/WORKFLOW.md#coreference).

Run commands from the repository root. Reports named for `5d243c4` describe
that snapshot. Later corrections can change counts and hashes, so a comparison
against the current corpus can legitimately differ. Keep fresh results in
`tmp/`. The [migration record](../docs/history/migration/MIGRATION.md)
documents independent checks against historical exports.

The Inferno pilot shares the [generation code](bootstrap.py)
with the current draft runner. Keep the original prompts fixed for comparisons.
Use the [harness](../docs/HARNESS.md) for new model tasks. The [paired review
experiment](../tools/review/EXPERIMENT.md) uses the current review driver.
