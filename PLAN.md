# Maintenance priorities

See the [architecture](ARCHITECTURE.md) for scope and the [review workflow](docs/WORKFLOW.md#evaluate-a-proposed-reading) for evaluating proposed changes.

## Annotation review

- Check disagreements reported by readers against the source. A report
  should include an address, the observed reading and the proposed
  interpretation. Compare similar constructions before changing a rule.
- The [voice and fused-slot follow-up](docs/history/REFLEXIVES.md#voice-and-fused-slot-follow-up)
  and the [bracket-census triage](docs/history/skel/CORRECTIONS.md#46-the-two-senses-and-the-bracket-census)
  resolved read-time component span selection, passive/impersonal D11
  obliques, remaining passive voice notes on separate and fused `si`
  forms, and seven overlapping-gap attachment errors (70 hyperbaton and
  quoted-speech flags remain).

## Evaluation

- The [paired review pilot](tools/review/EXPERIMENT.md) was expanded with
  four fresh held-out passages (`--suite holdout`) under the revised
  [guide](tools/review/GUIDE.md) (3/4 vs 1/4 diagnoses, 3 vs 7 unsupported
  findings, and one independent corpus fix at *Purg.* 2:76.6 *trarresi*).
- Keep experiments on transfer separate from Dante's accepted text.
  The [Petrarch benchmark](experiments/petrarch/BENCHMARK.md) and its
  harness-backed [timing study driver](experiments/petrarch/TIMING_STUDY.md)
  record the RVF 3–4 pilot comparison on fresh passages.

## Consumer responsibilities

Translation choices, discourse-wide coreference, semantic graphs,
thematic roles, allegorical interpretation and theological commentary
belong to downstream projects. Consumers can use the stable token
coordinates and view hashes to identify the readings they evaluated.
