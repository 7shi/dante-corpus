# Maintenance priorities

`dante-corpus` has achieved its primary goal as a complete, reviewed
six-layer corpus of Dante's *Divina Commedia* and as a prototype for
token-owned annotation, deterministic derivation and transactional
editing. The repository is now in maintenance mode. See the
[architecture](ARCHITECTURE.md) for scope and the [review workflow](docs/WORKFLOW.md#evaluate-a-proposed-reading)
for evaluating proposed changes.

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
- Proper names and demonyms now derive directly from reviewed entity
  mentions via `Canto.proper_nouns()`, retiring the standalone
  `proper_noun/` seed (preserved at `37936fc`), adding nested names and
  origin adjectives inside longer descriptions across 31 cantos, and
  preserving intrinsic leading function words in verbatim work incipits.

## Evaluation

- The [paired review pilot](tools/review/EXPERIMENT.md) was expanded with
  four fresh held-out passages (`--suite holdout`) under the revised
  [guide](tools/review/GUIDE.md) (3/4 vs 1/4 diagnoses, 3 vs 7 unsupported
  findings, and one independent corpus fix at *Purg.* 2:76.6 *trarresi*).
- Keep experiments on transfer separate from Dante's accepted text.
  The [Petrarch pilot](experiments/petrarch/README.md),
  [RVF 2 benchmark](experiments/petrarch/BENCHMARK.md) and harness-backed
  [RVF 3–4 timing study](experiments/petrarch/TIMING_STUDY.md) complete
  the bounded transfer check in this repository: one-shot lexicon and
  LLM drafts supply a useful starting baseline but still require
  contextual revision. Generalizing the pipeline to other works and
  streamlining the post-draft review and correction loop belong to
  separate projects.

## Consumer responsibilities

Translation choices, discourse-wide coreference, semantic graphs,
thematic roles, allegorical interpretation and theological commentary
belong to downstream projects. Consumers can use the stable token
coordinates and view hashes to identify the readings they evaluated.
