# Stage 7.2 — Review the Inferno 1 draft

[Script](refine.py) · [Offline tests](../tests/test_refine.py) ·
[Stage 7.1 inputs](BOOTSTRAP.md)

Use the reviewed B draft from the dictionary-assisted run. It had the
higher morphology agreement. Keep its words, morphology, case and
dependencies fixed so we can measure changes to NP spans, predicates
and entity mentions. The two review tasks use separate prompts and
the same initial analysis. A structural edit cannot change the entity
prompt. A dependency error that blocks a good patch remains a review
item for a later pass.

## Run from the repository root

The default input is `tmp/bootstrap/B/reviewed.jsonl`. Local experiment
data is ignored by Git. This requires the previous experiment files.
Only `run` sends model requests. Use the provider configuration from
Stage 7.1 and keep credentials out of model identifiers and files.

```sh
uv run python -m experiments.refine plan
uv run python -m experiments.refine run --model "${MODEL:?Set MODEL first}" --units 1 --max-calls 6
uv run python -m experiments.refine score --units 1
```

Inspect the attempts and errors in `tmp/refine/B/001-structure.json` and
`001-entity.json`. The first unit contains no reference entities. For a
more informative test, extend to five units (up to 24 new calls for four
additional units when the first unit has passed or exhausted its attempts).

```sh
uv run python -m experiments.refine run --model "${MODEL:?Set MODEL first}" --units 5 --max-calls 24
uv run python -m experiments.refine score --units 5
```

To finish the canto, omit `--units`. The following example limits each
invocation to 12 additional calls. Repeat in batches as needed.

```sh
uv run python -m experiments.refine run --model "${MODEL:?Set MODEL first}" --max-calls 12
uv run python -m experiments.refine score
```

The default cap is two new client calls per invocation across both tasks.
Each of 34 units has two tasks, each with up to three attempts across
invocations. The full experiment can therefore take 68–204 client calls
if every task eventually passes. Provider transport retries and billing
are outside these counts. Increasing `--attempts` permits more corrections.
Use a single process per output directory. Each returned attempt is
saved atomically before continuing. Interrupted requests may incur charges.
Use a fresh `--out` for changed inputs, prompts or model. Pass the same
`--source` and `--out` to all three commands when testing a different draft.

## Design and evaluation

1. **Propose.** Recompute nominal spans and predicate arguments from B.
   The offline plan found 292 extra NP candidates and no predicate groups
   different from the existing derivation. The latter had already run in
   Stage 7.1. The plan saves the proposals and exact initial prompts.
2. **Review structure.** Ask for complete replacement arrays only on
   changed owners. Include previously missed spans, nested phrases and
   pronouns. Preserve fused clitics automatically. Check the arguments
   of predicates even when no alternative was generated.
3. **Review entities.** In a separate call, check names, demonyms and
   indirect descriptions. Supply the canonical name and inclusive end
   coordinate on the starting token. Context is limited to one dependency
   unit. Corpus-wide identity resolution remains outside this pilot.
4. **Validate.** Apply a patch to a copy. Check ownership, coordinates,
   allowed fields, all six layers and serialization. Feed rejected patches
   and errors back for correction against the original input. A failed
   task does not block the other task. Only a run covering all units
   with both tasks validated writes `refined.jsonl`, after full validation
   and a byte-preserving round trip. No corpus data is replaced.
5. **Score.** Only this command loads the accepted canto. Compare each
   task before and after on exactly its completed units. Inspect
   `completed`, `unresolved` and `unattempted` alongside precision, recall
   and F1 in `score.json`. Undefined ratios are null. NP selection counts
   use distinct non-clitic (line, start, end, head) tuples. An item in
   `removed.in_reference` is a lost reference match. The primary layer
   metrics compare whole rows with multiplicity. Timing and token usage
   cover saved attempts in the selected prefix. Missing usage yields null.

The offline baseline for B includes 146 exact NP matches out of 195
generated and 372 reference spans. Of the 292 extra suggestions, 136
match the reference. Accepting them all would raise recall from 39.2%
to 75.8% while reducing precision from 74.9% to 57.9%. This is the
mechanical comparison for judging selection quality. The predicate
baseline is 293 matches out of 377 generated and 382 reference rows.
Entity extraction starts at 10 matches out of 16 generated and 35
reference mentions. No cloud results are included in these baselines.

## First five units, lines 1–18

All ten tasks passed validation after 14 calls (four retries), taking
170.8 seconds with 20,476 input and 6,618 output tokens. The original
responses remain in the local run directory. No model request was needed
to score them again.

| Exact matches / generated / reference | Before | After | F1 before | F1 after |
| --- | --- | --- | ---: | ---: |
| NP | 14 / 26 / 42 | 26 / 42 / 42 | 41.2% | 61.9% |
| Predicate arguments | 40 / 53 / 54 | 41 / 54 / 54 | 74.8% | 75.9% |
| Entity mentions | 0 / 0 / 2 | 0 / 3 / 2 | 0% | 0% |

The model selected 20 of 40 suggested NPs, including 10 of the 16
additional reference matches. It supplied three more spans independently,
two matching the reference, and removed seven spans, none of which
matched. Accepting all suggestions without review would yield 30/66/42
and 55.6% F1. Selection improved precision at a cost of four matches
relative to that policy.

The entity prompt asks for a minimal identifying phrase. The reference
includes longer descriptive material in both examples. The model selected
5.1–5.3 for *Selva oscura* against 5.2–5.7, and 17.6–18.2 for *Sole*
against 17.6–18.7. It also proposed *Selva oscura* at 2.5–2.6, which
has no matching mention in the reference. Preserve the prompt for this
run to avoid changing conditions midway.

Two supplemental diagnostics distinguish these differences. The span
metric checks only start and end coordinates. Identity counts canonical
name, category and mention type within the same dependency unit, with
multiplicity. They respectively matched zero and two of three proposals.
Identity agreement alone cannot establish correct localization. Neither
diagnostic replaces exact mention agreement.

## Full B run

All 68 tasks were attempted. The run used 111 calls including 43 retries,
177,051 input tokens, 51,724 output tokens and 1,295 seconds of model
time. The automatic report scores the same units on both sides of each
comparison. The two stages have different denominators.

| Automatic task | Units | Before F1 | After F1 |
| --- | ---: | ---: | ---: |
| NP | 31/34 | 50.9% | 68.1% |
| Predicate arguments | 31/34 | 78.2% | 78.4% |
| Exact entity mentions | 30/34 | 40.0% | 49.2% |
| Entity identity | 30/34 | 44.4% | 73.8% |
| Entity span | 30/34 | 62.2% | 58.5% |

The automatic run did not produce a complete file. The following
offline review kept all accepted patches and made seven explicit
exceptions to the last responses. For structural units 10, 13 and 28,
omit the conflicting predicate replacements at 44.8, 58.3 and 107.3
respectively and retain other changes. For entity units 12, 13, 21
and 23, retain the input mentions with an empty patch. The rejected
proposals involved a role description, a span with two external heads,
a shortened periphrasis and titles. They remain open for adjudication.
The local review saves replacement arrays in `review-patches.json`,
the validated 993-token draft in `reviewed.jsonl` and separate results
in `reviewed-score.json`. Original responses and automatic scores stay
separate. No extra cloud calls were made.

| All 34 units | Before matches / generated / reference | After matches / generated / reference | Before F1 | After F1 |
| --- | ---: | ---: | ---: | ---: |
| NP | 146 / 195 / 372 | 248 / 361 / 372 | 51.5% | 67.7% |
| Predicate arguments | 293 / 377 / 382 | 296 / 385 / 382 | 77.2% | 77.2% |
| Exact entities | 10 / 16 / 35 | 17 / 36 / 35 | 39.2% | 47.9% |

Review selected 188 of 292 NP suggestions (98 matches), supplied 13
additional spans (7 matches), and removed 35 (3 lost matches). The
mechanical union alone scores 65.7% F1 (282/487/372). Review traded
34 matches for 92 fewer false positives, raising precision from 57.9%
to 68.7% while reducing recall from 75.8% to 66.7%.

Predicate review had essentially no net F1 benefit with dependencies
frozen. Investigate joint dependency and argument changes on flagged
passages. For entities, test the existing corpus boundary conventions
instead of the minimal-phrase instruction. Keep identity and boundary
diagnostics separate when evaluating that change.
