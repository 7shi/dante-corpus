# Stage 5 — Pre-annotation and reviewed reconstruction

Steps 5.1–5.4 cover a within-work experiment. We train on all 34 cantos of
Inferno and freeze the rules before processing the 33 cantos each of
Purgatorio and Paradiso. This split keeps entire passages out of the
training dictionary and makes the results comparable across two targets.
Earlier rule design used the full corpus, so this measures reuse within
Dante. An independent work remains necessary to assess transfer.

## 5.1 Separate responsibilities

- [The lexicon](../dante_corpus/preannotation.py) consumes sequences of
  surface forms and hashable readings. Sequence boundaries limit context.
  It has no knowledge of Italian tags, editions, or directory layout.
- [Italian rules](../dante_corpus/italian.py) use the current tokenizer,
  morphology checks, pronoun scope and clitic conventions. The inventory
  and reconstruction reports share the reading, case key and nominal
  span definitions to keep comparisons consistent.
- [The Dante driver](../dante_corpus/transfer.py) selects training data,
  reads plain text, and runs the six-layer replay through the integrated
  analysis adapters. A different edition needs explicit normalization
  and tokenization checks before reusing these rules.

## 5.2 Draft from normalized text

Run from the repository root. The draft command reads UTF-8 text and
Inferno training tables. It needs no annotations for the target.

```sh
uv run python -m dante_corpus.transfer draft src/purgatorio/01.txt
printf 'la casa.\n' > tmp/example.txt
printf '%s\n' '{"1.1":{"word":"la","lemma":"il","pos":"article","gender":"f.","number":"sg."}}' > tmp/review.json
uv run python -m dante_corpus.transfer draft tmp/example.txt --decisions tmp/review.json
```

JSON output preserves physical line numbers including blank lines. Line
and token coordinates start at one. Character offsets within each line
start at zero and exclude the end. Each option has a frequency. A preferred
reading remains provisional. Supply reviewed rows keyed by `line.token`
with the verbatim word, lemma, POS and applicable features. Omitted fields
default to empty strings. The driver checks coordinates, spelling and
morphology. Keep decisions paired with their source version because
repeated words can agree in spelling after a shift.

Reviewed pronouns expose case slots and observed values. A fully reviewed
line enables adjacent dependency hints and clitic mentions. This gate
limits propagation of uncertain readings. The draft writes JSON to stdout
and never updates the training dictionary or corpus.

## 5.3 Reuse decisions and grammar

The dictionary keeps exact spelling and case because normalization could
merge distinct readings. A reading comprises lemma, POS, gender, number,
person, tense and mood. Notes stay independent. A unique reading is the
baseline. For ambiguous forms, a left or right neighbor must have occurred
with the form at least twice with a single reading. Conflicting votes,
insufficient evidence and unseen forms leave the preference empty.
Repetition filters single examples while preserving every alternative.

Case lookup uses word, lemma and POS. Replay proposes a value only when
the complete stored case string is unique for that key. Dependency rules
use the previous, current and next POS with explicit line boundaries.
At least two observations must agree on an adjacent head direction and
one of `case`, `det`, `det:poss`, `amod` or `nummod`. Nonlocal examples
count against agreement. These narrow rules prioritize reviewable hints.

## 5.4 Rebuild after simulated review

```sh
uv run python -m dante_corpus.transfer evaluate > tmp/transfer.json
cmp tmp/transfer.json experiments/transfer-5d243c4.json
```

The [reference report](transfer-5d243c4.json) records each target separately.
The following totals combine both targets. Coverage divides proposals by
eligible tokens. Agreement divides exact matches by proposals.

| Proposal | Eligible | Proposed | Exact | Coverage | Agreement |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unique morphology | 67,462 | 31,978 | 30,504 | 47.4% | 95.4% |
| Additional neighbor choices | 67,462 | 5,354 | 4,805 | 7.9% | 89.7% |
| Combined morphology | 67,462 | 37,332 | 35,309 | 55.3% | 94.6% |
| Pronoun case after morphology review | 8,803 | 2,807 | 2,749 | 31.9% | 97.9% |
| Dependencies after morphology review | 67,462 | 3,185 | 3,140 | 4.7% | 98.6% |

Neighbor choices add 4,805 exact readings and 549 conflicts. Keep their
basis visible for review. Across both morphology rules, 30,130 tokens
receive no preference and 2,023 preferences need correction.

Replay substitutes accepted values for conflicts and abstentions before
each dependent step. It proposes bare nominal heads, contiguous modifier
spans and clitics from reviewed inputs, then derives skeleton rows using
the integrated unit. Exact row comparisons account for duplicates.

| Layer | Matched | Proposed only | Stored only |
| --- | ---: | ---: | ---: |
| NP | 17,346 | 11,300 | 6,770 |
| Skeleton | 23,583 | 810 | 1,577 |

Replay drops surplus rows, supplies missing rows and retains accepted
order. It preserves 17,106 morphology notes, 1,938 entity decisions,
checkpoints, unit boundaries and export layout. Entity text comes from
source spans. All 396 reviewed exports match the stored bytes. This
checks lossless integration after simulated review. Downstream scores
depend on corrected inputs and cannot estimate unattended accuracy.
The large NP surplus warrants review before automating span acceptance.

Step 5.5 now includes a [Petrarch pilot](petrarch/README.md) on RVF 1.
Step 5.6 compares [two proposal policies on RVF 2](petrarch/BENCHMARK.md)
against a reference prepared before seeing the proposals. Independent
human review, timing and cost comparisons remain open.
