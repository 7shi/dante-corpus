# Maintenance priorities

See the [architecture](ARCHITECTURE.md) for scope and the [review workflow](docs/WORKFLOW.md#evaluate-a-proposed-reading) for evaluating proposed changes.

## Annotation review

- Follow up on the [reflexive review](docs/history/REFLEXIVES.md).
  Examine the six nominative pronouns attached as `expl`. Compare passive,
  reflexive and impersonal uses of *si* and check fused pronoun slots.
- Check disagreements reported by readers against the source. A report
  should include an address, the observed reading and the proposed
  interpretation. Compare similar constructions before changing a rule.
- Revisit the finite remnant in Purgatorio 10:60 and check overlapping
  gaps with the [bracket census](tools/dep/bracket_census.py). The
  [dependency history](docs/history/dep/CORRECTIONS.md) records earlier
  decisions about coordination and discontinuous constituents.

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
