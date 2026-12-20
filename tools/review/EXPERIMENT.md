# Paired review pilot

Test whether a short [guide](GUIDE.md) helps the same model find a
single inconsistency in a complete parse unit. The guide distills the
[annotation conventions](../../docs/rules/ANNOTATION.md) without passages,
token addresses, quotations or worked answers. It is fixed for all units.
No automatic example retrieval occurs. The four cantos are outside the
[worked case set](../../docs/pitfalls/README.md). This pilot measures
sensitivity to specific edits, not natural error prevalence.

## Run from the repository root

```sh
make -C tools/review experiment-plan
make -C tools/review experiment MODEL="$MODEL" COUNT=1
make -C tools/review experiment MODEL="$MODEL"
make -C tools/review experiment-score MODEL="$MODEL"
```

The plan and score commands are offline. Set `MODEL` to an actual provider
and model identifier. Keep credentials in the operator's provider setup.
The two experiment commands send the system prompt, unit text, token
records and optional notes through the [harness](../../docs/HARNESS.md). The
first runs four reviews. Inspect the outputs before continuing. The
second reuses the first four and runs twelve more. A review can take up
to three model turns by default. Provider retries can increase request
counts. No command writes to the annotation store.

Use the same model and generation settings throughout. To fix temperature
or change the turn budget, use the module for every step, for example
`uv run python -m tools.review.experiment -m "$MODEL" --temperature 0 --count 1`.
Omit `--count 1` to extend the run. Add `--score-only` to recompute the
report offline. Use a new `--out` (Make variable `OUT`) for an independent
repetition. If interrupted, repeat the same command. An empty finding list
is a completed review. Missing or rejected results remain pending.

## Design

For each unit the [experiment](experiment.py) sends the accepted records
and a copy with one field changed. Each version is reviewed once with
empty notes and once with the guide. Both arms use the same [prompt](PROMPT.md).
The order of the two versions alternates across passages. The order of
the arms reverses between versions. Each review starts a fresh harness
run. No condition labels or expected answers are included in the messages.

| Unit | Token | Field | Accepted | Injected |
| --- | --- | --- | --- | --- |
| Inferno 4:1–6 | 1.1 Ruppemi | Pronoun case | dative | accusative |
| Purgatorio 8:61–63 | 61.3 fu | Dependency relation | aux:pass | aux |
| Paradiso 3:1–9 | 1.3 che | Pronoun case | nominative | accusative |
| Inferno 26:49–54 | 49.6 udirti | Infinitive person | absent | 2 |

Checkpoints under `tmp/review-experiment/` separate model, settings,
prompt, guide and rendered input. Each trial has a JSON result and a
harness log. Keep the logs private. Only result artifacts govern resume.
Each complete batch prints the path of a comparison JSON and creates a
matching TSV for manual evaluation.

## Evaluate

The automatic summary counts a hit when any finding cites the edited
position. It counts each distinct other position once per review.
`misses` counts seeded units with no hit. `control_units_flagged` counts
unchanged units with findings. A nearby citation may correctly diagnose
an error. A finding at the right position can give the wrong reason.
Review the findings before interpreting these proxies as quality measures.

`seconds` sums the harness turn times. Token totals come from the logged
provider responses for those turns, including corrections within a
completed review. Missing measurements are null. Abandoned runs and
provider-internal retries are outside this estimate. Use provider billing
records for actual cost.

For manual evaluation, open the TSV before inspecting the per-arm JSON.
The rows show the submitted change and the findings in digest order,
without the arm. Look up each original passage in the accepted corpus.
Preserve the first four columns and fill the last three.

- `diagnosed` is 1 if a finding correctly explains the injected problem
  and proposes a sound repair, including from a related coordinate.
  Enter 0 otherwise and always enter 0 on unchanged inputs.
- `false_positives` counts unsupported findings. A plausible independent
  discovery merits separate review even on a control. Do not count it
  as a detection of the injected change.
- `review_seconds` records the human assessment time in whole seconds.

Run `uv run python -m tools.review.experiment --grade "$REPORT"` with
`REPORT` set to the printed comparison JSON path. The offline command
checks that the sheet matches the result artifacts, then reports reviewed
misses, false positives and human time per arm. Compare paired readings
and report the raw counts. Four probes are too few to generalize to the
entire poem. Keep further passages separate if revising the guide.

The following results refer to the corpus at `52e299c`. Subsequent
[corrections](../../docs/history/REVIEW_PILOT.md) changed two pilot units.
Use the original checkout and saved artifacts to reproduce these scores.

## First passage results

The initial run used `chatgpt:gpt-6-luna` with provider defaults for
temperature and length and a three-turn limit. All four reviews of
Inferno 4:1–6 completed in one turn each. The original prompt and guide
digests begin with `447a62e386e9` and `5f9f22890d9a`, respectively.

| Arm | Injected case error | Findings on unchanged input | Total model time |
| --- | --- | ---: | ---: |
| Baseline | Missed | 1 | 43.469 s |
| Guided | Correctly diagnosed | 3 | 16.701 s |

The guided finding explains why *Ruppemi* needs dative *mi*. The direct
object is *l'alto sonno* and the bound pronoun supplies the indirect
object. The baseline returned an empty array for the altered input.

On the control, the three guided findings share one mistaken assumption.
The [predicate specification](../../docs/rules/RULES.md) explicitly
permits an implicit subject at `[0,0]`. This accounts for *mossi*,
*riguardai* and *conoscer*. The baseline proposed coordinating *mossi*
with *riscossi*. The latter belongs to the result clause introduced by
*sì ch'*. The semicolon after *desta* supports the accepted return to
main-clause coordination with *Ruppemi*. Shared first-person reference
alone does not require the proposed change. Treat it as an unsupported
correction for this comparison.

## Completed pilot

All 16 saved reviews matched the current input identities, including
the original four results. Each took one turn. The model, prompts and
settings stayed fixed. The grading below is an assistant assessment
against the text and corpus conventions. The first passage had already
been inspected by arm. No human review time or provider token counts
were available. Preserve missing measurements as unknown.

| Passage | Baseline detection | Guided detection | Baseline unsupported findings (control / altered) | Guided unsupported findings (control / altered) |
| --- | --- | --- | --- | --- |
| Inferno 4 | Miss | Hit | 1 / 0 | 3 / 0 |
| Purgatorio 8 | Miss | Miss | 1 / 0 | 0 / 0 |
| Paradiso 3 | Miss | Hit | 1 / 0 | 0 / 1 |
| Inferno 26 | Miss | Hit | 0 / 0 | 0 / 1 |

| Measure | Baseline | Guided |
| --- | ---: | ---: |
| Correct diagnoses of injected errors | 0/4 | 3/4 |
| Controls with any finding | 4/4 | 3/4 |
| Additional positions flagged across eight reviews | 9 | 10 |
| Unsupported findings | 3 | 5 |
| Independent candidates for corpus review, counting repeats | 6 | 5 |
| Total model turn time in seconds | 147.608 | 110.032 |

The guided diagnoses correctly restored dative *mi*, nominative *che*
as the subject of *scaldò*, and the absence of person on infinitive
*udirti*. Neither arm restored `aux:pass` on *fu* despite the passive
subject *risposta* and participle *udita*. Both instead flagged *si*
in that altered unit.

### Assessment of other findings

Count each returned finding once, including repeated diagnoses across
runs. The four first-passage findings are discussed above.

- **Purgatorio 8:63.1** — The baseline required preposition POS for
  comparative *come* because its dependency is `case`. This inference
  conflicts with the corpus convention. There are 139 lowercase *come*
  tokens with conjunction POS and that relation.
- **Paradiso 3:8.7** — The baseline imposed *visïone* as subject of
  *vedersi* without sufficient evidence. The guided arm required an
  extra direct object for reflexive *si*, contrary to the slot convention.
- **Inferno 26:51.6** — The guided arm read *voleva* as necessarily
  third person. The first-person imperfect is consistent with the
  speaker's *io* and the surrounding direct speech.

### Independent candidates

These four sites account for eleven findings. Keep them separate from
injected-error detection. No accepted records were changed.

| Site | Baseline / guided reports | Follow-up |
| --- | --- | --- |
| Purgatorio 8:62.6 | 1 / 2 | *Si* already has reflexive case, but both the dependency and the predicate treat it as an oblique. Check an expletive attachment and removal of the extra role together. |
| Inferno 26:49.3 | 2 / 1 | *Rispuos' io* supports *rispondere*, first-person singular remote past. The stored lemma is *rispuovere* with present tense. |
| Inferno 26:53.4 | 2 / 1 | The comparison with a flame rising from the pyre favors *foco* over *chi* as antecedent. Also inspect the consecutive reading of *sì … che* before changing the head. |
| Inferno 26:54.1 | 1 / 1 | *Dov'* introduces a relative location but is attached as `case` to *miso*. Compare locative and adverbial alternatives before deciding whether to add a predicate argument. |

A follow-up scan of the exact lowercase spelling *rispuos'* found 12
occurrences. Only two already have both *rispondere* and remote past.
The other ten warrant individual review. Purgatorio 5:94 has *elli*
where the other passages have *io*, so a uniform person replacement
would introduce an error.

### Interpretation

The guide improved detection on three of four probes but also produced
more unsupported findings. The shorter aggregate time is descriptive.
This small run cannot establish a speed advantage or a general accuracy
gain. Keep this batch as a fixed reference. For a fresh evaluation,
explain the null coordinate explicitly and require a separate pass over
passive auxiliary and subject labels. Use new held-out passages.

## Holdout expansion (`--suite holdout`)

[GUIDE.md](GUIDE.md) now states the `[0,0]` implicit-subject convention
explicitly and requires a dedicated pass over passive auxiliaries
(`aux:pass`), passive subjects (`nsubj:pass`, `csubj:pass`) and passive
`expl:pass` markers. Four fresh held-out probes — outside both the
initial pilot and the [worked case set](../../docs/pitfalls/README.md) —
evaluate this revised guide:

| Unit | Token | Field | Accepted | Injected |
| --- | --- | --- | --- | --- |
| Inferno 12:31–33 | 32.6 è | Dependency relation | aux:pass | aux |
| Paradiso 8:64–66 | 64.1 Fulgeami | Pronoun case | dative | accusative |
| Purgatorio 2:76–78 | 77.2 abbracciarmi | Infinitive person | absent | 1 |
| Inferno 9:16–18 | 18.1 che | Pronoun case | nominative | accusative |

```sh
make -C tools/review experiment-plan SUITE=holdout
make -C tools/review experiment SUITE=holdout MODEL="$MODEL"
make -C tools/review experiment-score SUITE=holdout MODEL="$MODEL"
```

### Holdout results

All 16 holdout reviews completed in one turn each using `chatgpt:gpt-6-luna`
with provider defaults, prompt digest `447a62e386e9` and revised guide
digest `270ae9446ebb` (on the corpus at `4380b6b`). Blind grading was
performed by the assistant on the exported TSV before inspecting per-arm
files (human review time and provider token usage were unavailable).

| Passage | Baseline detection | Guided detection | Baseline unsupported (control / altered) | Guided unsupported (control / altered) |
| --- | --- | --- | ---: | ---: |
| Inferno 12 | Miss | Hit | 0 / 0 | 0 / 0 |
| Paradiso 8 | Miss | Hit | 1 / 0 | 0 / 0 |
| Purgatorio 2 | Miss | Miss | 3 / 3 | 1 / 2 |
| Inferno 9 | Hit | Hit | 0 / 0 | 0 / 0 |

| Measure | Baseline | Guided |
| --- | ---: | ---: |
| Correct diagnoses of injected errors | 1/4 | 3/4 |
| Controls with any finding | 2/4 | 1/4 |
| Unsupported findings (`false_positives`) | 7 | 3 |
| Total model turn time in seconds (8 turns each) | 85.676 | 79.481 |

- **Passive auxiliary detection**: Guided diagnosed `aux:pass` on
  *Inferno* 12:32.6 *è* (missed by Baseline), addressing the gap seen in
  the initial pilot.
- **Reduced false positives**: Explicit `[0,0]` guidance cut unsupported
  findings from 7 to 3 (including zero false positives on *Paradiso* 8:66.6
  *abbandona*). On *Purgatorio* 2:77.2 *abbracciarmi*, Guided flagged the
  right token for `[0,0]` rather than injected `person="1"`, so blind grading
  scored it as a miss (`reviewed_misses=1`).
- **Independent discovery**: Both arms independently flagged *Purgatorio*
  2:76.6 *trarresi* (stored as finite `remote past indicative` instead of
  infinitive `trarre+si`). After recording this batch, *trarresi* was
  corrected to infinitive `verb+pronoun` (`reflexive`) via `EditSession`.
