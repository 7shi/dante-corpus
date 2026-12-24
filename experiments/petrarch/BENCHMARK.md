# Stage 5.6 — Held-out morphology on Petrarch, RVF 2

We chose the next sonnet to keep the edition and genre constant while
changing the passage. [RVF 2](rvf02.txt) follows [Italian Wikisource,
Canzoniere II](https://it.wikisource.org/wiki/Canzoniere_%28Rerum_vulgarium_fragmenta%29/Per_fare_una_leggiadra_sua_vendetta)
(revision timestamp 2026-04-24 18:38:53 UTC). The [edition, transcription
and rights notes](README.md#source-and-edition-choice) for RVF 1 apply here.
Only apostrophes change during analysis. Spellings such as `huom` and
`dí` remain intact.

## Reference and controls

The same AI assistant that reviewed RVF 1 prepared [the reference](reference02.tsv)
from RVF 2 before running the proposal engine on this passage. It used
the tokenizer and morphology validator, with the same TSV conventions as
RVF 1. The file was frozen before comparison (SHA-256
`54c19eb7eab8662d94998a8199978b3ed46e913b0ebbba3c9f8cf6ebeb716f84`).
Keep disagreements visible. Any later adjudication should be recorded
separately. This controls for seeing the suggestions during annotation.
A second annotator has yet to assess the readings.

Both policies use the same frozen Inferno dictionary and alternatives.
Neither trains on Petrarch. The baseline prefers a reading only for
unique forms. The combined policy also uses unanimous repeated neighbors.
The scoring unit is a token with all seven morphology fields matching,
including empty fields. Each token falls into one action category.

| Policy | Confirm preferred | Correct preferred | Select alternative without preference | Supply missing reading |
| --- | ---: | ---: | ---: | ---: |
| Unique | 39 | 4 | 22 | 29 |
| Combined | 43 | 4 | 18 | 29 |

Coverage rose from 43/94 (45.7%) to 47/94 (50.0%). Agreement among
preferences rose from 39/43 (90.7%) to 43/47 (91.5%). Both policies
require 42.6 corrections of preferred readings per thousand tokens on
this sample. The four extra confirmations replace four selections. They
provide little evidence about future workloads. The reference reading
appears among the options for 61 tokens. The remaining 33 include all
four conflicts, one ambiguous form and 28 unseen forms.

The [report](results02.json) lists field counts under each policy.
Divide `covered` by `eligible` for coverage of nonempty reference fields.
Divide `matched` by `proposed` for agreement across nonempty predictions,
including any spurious values. Empty pairs contribute no matches.

The *Comedy* now records every feature that the form decides, such as the
plural of *mille* (2.7). The frozen reference left some of these empty, so
scoring fills them by the same [rule](../../docs/NOMINALS.md) without
changing the file or any value given in it.

## Disagreements

- **3.2 Amor** takes up a bow. The reference treats the personified
  agent as a proper noun. The dictionary uses a common noun. A naming
  convention can change this score.
- **6.9 difese** follows feminine plural `sue` in a phrase governed by
  `far`. The reference uses a plural noun. The unique verb reading from
  Inferno misses this local evidence.
- **9.1 Però** draws a conclusion ("therefore"). The reference tags an
  adverb. The dictionary follows the convention of the *Comedy*, where
  *però* is a conjunction.
- **9.2 turbata** describes the state of `virtute` after the attack.
  The reference takes a past participle, while the dictionary prefers
  an adjective. Both analyses merit review under a common guideline.

## Reproduction and cost

Run from the repository root. The first command is deterministic. The
last command adds machine-dependent timings to stdout.

```sh
uv run python -m experiments.petrarch.benchmark > tmp/rvf02-results.json
cmp tmp/rvf02-results.json experiments/petrarch/results02.json
uv run python -m experiments.petrarch.benchmark --repeats 100
```

One local run took 0.637 seconds to load Inferno and build the rules.
Across 100 warm repetitions, median draft time was 1.11 ms and median
replay with all decisions supplied was 3.91 ms. These timings exclude
manual work, source preparation, reference creation and scoring.
Both policies share the same draft. Scoring suppresses neighbor preferences
for the baseline, so these timings cannot isolate the cost of that rule.
The benchmark runs offline with zero model calls. The AI work to create
the reference is outside that measurement.

Action counts are proxies. No human review time or monetary savings can
be inferred. For a timed comparison, assign fresh passages to two reviewers
with policy assignments reversed across passages. Each reviewer should
see each passage once. Record active seconds, corrections, unresolved
items, model usage and applicable rates per passage. Have a separate
reviewer adjudicate without seeing policy labels. Compare cost per
thousand tokens alongside agreement before making a workflow decision.
The harness-backed [timing study driver](TIMING_STUDY.md) implements this
protocol offline and for live operator runs on arbitrary held-out passages.
