# How the coreference layer was made

The [current description](../../COREFERENCE.md) says what the layer is. This folder keeps how it came about.

| Record | Content |
| --- | --- |
| [Plan](PLAN.md) | pilot, generation, share right before correction for each canto, samples, integration |
| [Corrections](CORRECTIONS.md) | what drafts got wrong, by pattern, with the places and the commentaries |
| [Prompts](../../../experiments/coref/QUESTIONS.md) | what the model is asked, still in use |

Mistakes of the grammar found on the way are patterns 59 to 67 of [morphology](../morph/CORRECTIONS.md) and 53 of the [dependencies](../dep/CORRECTIONS.md), those of the names in the
[entity corrections](../entity/CORRECTIONS.md#3-post-adoption-review-december-2026).

## The tables

The layer was built in `coref/<canticle>/NN.tsv`, apart from the annotations, and moved into `annotations/` on 2026-12-29. Commit
`6c5e674` is the last that has the tables. On that day the exported view equalled them byte for byte in all 100 cantos. To
compare them again, with two unused paths:

```bash
mkdir tmp/coref-tables
git archive 6c5e674 -- 'coref/*/??.tsv' | tar -x -C tmp/coref-tables
uv run python -m tools.migration.migrate export tmp/current-tsv
diff -r tmp/coref-tables/coref tmp/current-tsv/coref
```

Later corrections of the annotations show up as differences.
