# Stage 7.1 — Build Inferno 1 from source

[Runner](../experiments/bootstrap.py) · [Offline tests](../tests/test_bootstrap.py) ·
[Token schema](../docs/TOKEN_STORAGE.md)

The goal is to measure the gap between a source-only start and a start
with lexical hints. Keep the accepted corpus read-only. Run from the
repository root with the project's locked environment, the split source
at `src/inferno/01.txt` and the usual provider credentials for llm7shi.
Set `MODEL` to a supported cloud model identifier, for example
`google:gemma-4-31b-it` if available on your account. Keep keys in your
provider configuration. Never put credentials in the model identifier,
arguments, prompts or repository.

## Run

Only `run` calls the model. First inspect prompts and run one unit
per arm. Use one process at a time per output directory.

```sh
uv run python -m experiments.bootstrap plan
uv run python -m experiments.bootstrap run --model "${MODEL:?Set MODEL first}" --units 1
uv run python -m experiments.bootstrap score
```

Inspect `tmp/bootstrap/A/001.json` and `tmp/bootstrap/B/001.json`.
Each is a list of attempts with raw replies, validation errors, request
sizes, elapsed seconds and reported usage. The first attempt uses the
corresponding `.prompt.txt` file. A correction adds the most recent answer
and diagnostics. Each request starts a fresh client. Failed validation
keeps the candidate out of the accepted set. A transport exception stops
the process. Completed attempts survive restart. An interrupted or failed
API request may still incur charges even when no response was recorded.

The default allows three new model calls **per arm per invocation**, with
three attempts **per unit across invocations**. A one-unit smoke run can
therefore use up to six calls. For all 34 units, the following command
allows at most 102 new calls per arm, 204 combined, including corrections.
Completed units and exhausted attempts are skipped. The caps count client
calls. Provider transport retries and billing are outside the runner.

```sh
uv run python -m experiments.bootstrap run --model "${MODEL:?Set MODEL first}" --max-calls 102
uv run python -m experiments.bootstrap score
```

Use `--mode A` or `--mode B` to isolate one arm. Use a smaller
`--max-calls` to work in batches. Increase `--attempts` explicitly to
revisit unresolved units. Use `--out tmp/another-run` on each command for
a new comparison. The model identifier and digest of all initial prompts
must match on resume. Keep code and dependencies fixed across a run.
The default output directory is Git-ignored. Keep raw logs local.

## Controls

- A reads the frozen source, tokenization and rule vocabularies. No
  annotation dictionary is loaded.
- B adds exact-form alternatives and optional zero-based preferences
  learned only from morphology in Inferno 2–34. Neither arm learns from
  previous units. Both use the same validation and derivation rules.
- C is the existing Inferno 1 analysis. Only the separate `score` command
  loads it. Avoid feeding scoring disagreements back into the experiment.
  Existing rules were developed on Dante and a cloud model may know the
  text. This is a reconstruction test within the same work.

Both arms start with 993 source tokens and 34 dependency units.
The initial prompts total 133,181 bytes for A and 420,696 for B at
implementation time. These are UTF-8 sizes before corrections. Actual
token counts depend on the provider.

## Outputs and interpretation

Each arm writes `initial.jsonl` with immutable coordinates and words.
The runner maps full per-unit answers to integrated tokens, derives
clitic mentions and predicate arguments, accepts explicit role corrections
and validates the six layers. NP ranges and entities are supplied by the
model. Mentions spanning dependency units are outside this pilot. Named
entity catalog resolution and corpus-wide adjudication remain separate.
A validated empty mention list can still miss real entities.

After all units pass, the runner checks the full canto and a lossless
token JSONL round trip before writing `candidate.jsonl`. This candidate
still needs linguistic review. It never replaces the repository data.

Scoring writes `score.json` even for partial runs. Read validated,
unresolved and unattempted counts first. Compare A and B on `paired.units`
only. An empty intersection gives no paired evidence. Each metric reports
generated, reference and exact matched counts. Divide matches by generated
for precision and by reference for recall when denominators are positive.
The morphology metric compares seven fields together, excluding notes.
Individual features exclude empty values. Dependency matches require both
label and head. NP, predicate and entity comparisons count repeated rows
and both missing and surplus items. The reference is an accepted reading
and individual disagreements can require adjudication.

Seconds cover returned model calls, including correction attempts.
Missing usage makes that total null. Use provider billing for monetary
cost. The offline replay in the test suite uses known answers to exercise
the pipeline. It supplies no evidence about model quality.

## First cloud smoke test and offline replay

The first three verses (19 tokens) ran on `chatgpt:gpt-6-luna`. The original
parser rejected the final A reply because *smarrita* had past tense and
no mood. B passed on its third reply. Earlier failures exposed two extra
same-line NP encodings. The original diagnostics did not identify the
field that required a pair.

The parser now accepts [line,start,end] and [line,start,line,end] only
when all explicit line numbers equal the head's line. The range must
still contain the head. For a verb with an omitted mood, the closed
mood/tense table can supply it only when a single mood permits that tense.
Thus past implies participle while present remains ambiguous. Both rules
operate before validation without consulting the reference. Initial
prompts and response logs are unchanged.

| Arm | Actual calls | Input tokens | Output tokens | Seconds | First valid reply on replay |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 3 | 4,581 | 3,107 | 65.8 | 2 |
| B | 3 | 7,410 | 3,238 | 62.4 | 1 |

The scorer uses the **last** saved reply in each arm, revalidated with
the current parser. Both now pass. Earlier replies indicate possible
retry savings only. Stored error fields describe the original calls.

| Exact matches / generated / reference | A | B |
| --- | ---: | ---: |
| Morphology | 18 / 19 / 19 | 17 / 19 / 19 |
| Case | 1 / 1 / 1 | 1 / 1 / 1 |
| Dependency | 17 / 19 / 19 | 16 / 19 / 19 |
| NP | 1 / 6 / 5 | 3 / 5 / 5 |
| Skeleton | 4 / 5 / 4 | 4 / 4 / 4 |

Neither side contains entity mentions in this unit. These results identify
span selection as a review priority. They cannot establish a dictionary
benefit. Report this pilot separately from later units when comparing
retry rates because its parser changed after collection.

## Five-unit checkpoint

Units 2–5 added 116 tokens. A used 11 calls (19,832 input and 15,708
output tokens, 303.0 seconds). B used 9 calls (33,807 input and 12,680
output tokens, 242.5 seconds). Only B passed all four units during live
collection. The last A answer for unit 4 repeated the infinitive mood
in the tense of *ridir*. Normalization v2 removes an identical redundant
tense for infinitives and gerunds on verb forms. It leaves conflicting
values for validation. Offline replay of the last answers now passes
all five units in both arms. No original responses were edited.

| Exact matches / generated / reference, lines 1–18 | A | B |
| --- | ---: | ---: |
| Morphology | 121 / 135 / 135 | 123 / 135 / 135 |
| Case | 16 / 17 / 16 | 15 / 16 / 16 |
| Dependency | 113 / 135 / 135 | 108 / 135 / 135 |
| NP | 16 / 28 / 42 | 14 / 26 / 42 |
| Skeleton | 46 / 55 / 54 | 40 / 53 / 54 |
| Entity | 0 / 0 / 2 | 0 / 0 / 2 |

Both arms missed the periphrases for *Selva oscura* and *Sole*. A post-hoc
set comparison of (line, start, end, head) against additional candidates
from `italian.nominal_spans` found 15 reference matches among 41 new A
candidates and 16 among 40 for B. Use those candidates for a separate
review experiment. Automatic inclusion would introduce 26 and 24 extra
spans respectively. Keep the original generation prompts frozen for the
rest of the canto. These observations cover a small consecutive sample.

## Complete Inferno 1 run

All 34 units were attempted with the same model. These cumulative figures
include the earlier pilots and parser revisions. No additional model calls
were made for offline review.

| Arm | Calls | Input tokens | Output tokens | Call seconds | Valid units | Unresolved unit numbers |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| A | 78 | 148,162 | 119,378 | 2,278 | 32 | 13, 33 |
| B | 72 | 321,671 | 108,476 | 2,061 | 30 | 9, 13, 16, 31 |

Compare the 29 units (795 tokens) that passed in both arms first.
Scores use exact matches / generated / reference. This subset excludes
some difficult passages. Neither elapsed time nor token count alone
establishes a monetary cost difference.

| Metric | A | B |
| --- | ---: | ---: |
| Lemma | 724 / 795 / 795 | 739 / 795 / 795 |
| POS | 768 / 795 / 795 | 769 / 795 / 795 |
| Morphology | 640 / 795 / 795 | 686 / 795 / 795 |
| Case | 95 / 111 / 104 | 90 / 104 / 104 |
| Dependency | 665 / 795 / 795 | 645 / 795 / 795 |
| NP | 128 / 173 / 284 | 121 / 162 / 284 |
| Skeleton | 253 / 306 / 306 | 242 / 296 / 306 |
| Entity | 10 / 13 / 27 | 9 / 13 / 27 |

B recovered 46 additional morphology readings and 20 fewer dependency
edges on this subset. It consumed 2.17 times the input tokens across
the entire run. Future trials should test compact lexical suggestions
on ambiguous forms and separate review of structural choices. A single
paired run cannot isolate the effect of prompt size or sampling noise.

### Offline corrections

[Review replay](review_bootstrap.py) reads the last saved answers plus
a separate `review-edits.json` in each arm directory. Each key is a
one-based line.token address. Its value replaces only named response
fields, with arrays replaced as a whole. For example,
`{"130.7":{"lemma":"ti"}}` changes one lemma. Keep edits with the exact
response files they review. Run from the same checkout with

```sh
uv run python -m experiments.review_bootstrap
```

The command checks every unit, validates the complete canto, checks the
token JSONL round trip, and writes each arm's `reviewed.jsonl` and a
shared `reviewed-score.json`. The original responses and `score.json`
remain separate. These files stay under the ignored experiment directory.

The assistant edited 13 token records in A and 14 in B within the six
failed units. Decisions included the copular comparison at line 55,
clitic forms, NP heads, participle features, the dependency cycle around
*lonza*, coordination at 68 and the relative clause at 124. These are
provisional interventions after scoring. No independent adjudication
was performed. The following scores include those interventions and
are unsuitable for measuring unassisted model quality.

| Metric | A reviewed | B reviewed |
| --- | ---: | ---: |
| Morphology | 788 / 993 / 993 | 854 / 993 / 993 |
| Case | 130 / 153 / 140 | 118 / 142 / 140 |
| Dependency | 819 / 993 / 993 | 790 / 993 / 993 |
| NP | 157 / 207 / 372 | 146 / 195 / 372 |
| Skeleton | 314 / 385 / 382 | 293 / 377 / 382 |
| Entity | 11 / 15 / 35 | 10 / 16 / 35 |

As a separate diagnostic, adding unique nominal span suggestions from
`italian.nominal_spans` to the reviewed candidates would supply 128
additional matches among 296 new spans in A and 136 among 292 in B.
Combined reference coverage would reach 285/372 and 282/372 respectively.
Keep the suggestions subject to review. A separate entity pass should
cover missing mentions, especially indirect descriptions. Both outputs
are structurally usable drafts. Keep the accepted canto authoritative.
