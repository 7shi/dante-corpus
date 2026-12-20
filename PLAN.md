# Maintenance priorities

See the [architecture](ARCHITECTURE.md) for scope and the [review workflow](docs/WORKFLOW.md#evaluate-a-proposed-reading) for evaluating proposed changes.

## Annotation review

- Follow up on the [voice and fused-slot review](docs/history/REFLEXIVES.md#voice-and-fused-slot-follow-up).
  Check the remaining voice notes and fused verb forms in context.
  Review mixed fused markers and the displayed component of a
  token-level argument.
- Check disagreements reported by readers against the source. A report
  should include an address, the observed reading and the proposed
  interpretation. Compare similar constructions before changing a rule.
- Continue screening overlapping gaps with the
  [bracket census](tools/dep/bracket_census.py). The
  [review of Purgatorio 10](docs/history/skel/CORRECTIONS.md#46-the-two-senses-and-the-bracket-census)
  records the finite quote and the first two attachment corrections.

## Evaluation

- Expand the [paired review pilot](tools/review/EXPERIMENT.md) with independent
  passages and measure reviewer time alongside missed errors and false positives.
- Keep experiments on transfer separate from Dante's accepted text.
  The [Petrarch benchmark](experiments/petrarch/BENCHMARK.md) describes the
  remaining independent timing study.

## Consumer responsibilities

Translation choices, discourse-wide coreference, semantic graphs,
thematic roles, allegorical interpretation and theological commentary
belong to downstream projects. Consumers can use the stable token
coordinates and view hashes to identify the readings they evaluated.
