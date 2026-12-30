# Annotation history

For the storage transition, see the [conversion](migration/MIGRATION.md),
[retirement](migration/RETIREMENT.md) and [checkout checks](migration/VERIFICATION.md).

See the [paired review follow-up](REVIEW_PILOT.md) and the
[reflexive review](REFLEXIVES.md) for corrections after the layer histories.

Start with the [current conventions](../rules/ANNOTATION.md) and
[worked examples](../pitfalls/README.md). Use the [inventory](../INVENTORY.md)
to locate the original interventions. Pattern numbers are local to each
history. A later decision can supersede an earlier one.

| View | Decisions | Original workflow | Prompt |
| --- | --- | --- | --- |
| Morphology | [M](morph/CORRECTIONS.md) | [Notes](morph/README.md) | [Archived](morph/PROMPT.md) |
| Pronoun case | [C](case/CORRECTIONS.md) | [Notes](case/README.md) | [Archived](case/PROMPT.md) |
| Dependencies | [D](dep/CORRECTIONS.md) | [Notes](dep/README.md) | [Archived](dep/PROMPT.md) |
| Nominal spans | [P](np/CORRECTIONS.md) | [Notes](np/README.md) | [Archived](np/PROMPT.md) |
| Predicate arguments | [S](skel/CORRECTIONS.md) | [Notes](skel/README.md) and [experiments](skel/HISTORY.md) | [Used by the review module](../../tools/skel/PROMPT.md) |
| Entity mentions | [E](entity/CORRECTIONS.md) | [Notes](entity/README.md) | [Archived](entity/PROMPT.md) |
| Coreference | [By pattern](coref/CORRECTIONS.md), without numbers | [Notes](coref/README.md) and [plan](coref/PLAN.md) | [In use](../../experiments/coref/QUESTIONS.md) |

Events, the graph of figures and presence are derived, not annotated. Their [notes](events/README.md) describe the graph made
with a model before them and the comparison with it.

The [scenes](../SCENES.md) are derived too. The [first analysis](pipeline/README.md), a pipeline of fifteen passes with a model, is what
coreference, events and scenes replaced.

The original generation drivers and their paths are available at
`541aca1`. Commands in the historical records may depend on those drivers
or on former TSV layouts. The [retirement record](migration/RETIREMENT.md)
lists their replacements. Use [the harness guide](../HARNESS.md) for new
model calls.

The [case pilot](case/pilot.py) stays with its original population and
three sets of saved responses because its defaults resolve files beside the
script. To summarize the saved experiment offline, run
`uv run docs/history/case/report.py` from the repository root.
The [entity decisions](../../resources/entity/review.tsv) remain available
alongside the [gazetteer](../../resources/entity/gazetteer.py) and
[derived catalog](../../resources/entity/index.tsv).
