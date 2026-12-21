# Independent timing study for Petrarch transfer policies

This driver compares the frozen `unique` and `combined` (unique + unanimous
neighbor) morphology proposal policies from `dante_corpus.transfer` on fresh
held-out Italian verse passages using the shared
[batch harness](../../docs/HARNESS.md). Findings and logs stay outside
`annotations/`.

## Design

- **Arbitrary held-out passages**: pass one or more UTF-8 verse text files via
  `--passages` (for example fresh *Canzoniere* sonnets such as RVF 3 and
  RVF 4). Each passage is normalized (`’` -> `'`) without modifying the
  source file.
- **Policy-blind prompts**: each passage runs once under `unique` and once
  under `combined`, alternating presentation order across passages. Neither
  the system prompt nor the rendered payload names the policy.
- **Artifact-based resume**: each completed trial is saved under
  `tmp/petrarch-timing/<settings_digest>/<policy>/<passage>.json` together
  with its harness log. Interrupted runs resume from saved artifacts without
  repeating completed calls.
- **Blind adjudication**: after both policies settle, the driver exports a
  TSV listing only tokens where the two policies disagreed, sorted by digest
  with `option_a` / `option_b` assigned deterministically without policy
  labels.

## Held-out passages

The default pair consists of two fresh sonnets from the same edition,
transcription and rights basis as [RVF 1](README.md#source-and-edition-choice):

- [RVF 3](rvf03.txt) — [Italian Wikisource, Canzoniere III](https://it.wikisource.org/wiki/Canzoniere_%28Rerum_vulgarium_fragmenta%29/Era_il_giorno_ch%27al_sol_si_scoloraro)
  (revision timestamp 2026-04-24 16:36:59 UTC).
- [RVF 4](rvf04.txt) — [Italian Wikisource, Canzoniere IV](https://it.wikisource.org/wiki/Canzoniere_%28Rerum_vulgarium_fragmenta%29/Que%27_ch%27infinita_providentia_et_arte)
  (revision timestamp 2026-04-24 16:39:27 UTC).

## Run from the repository root

```sh
make -C experiments/petrarch timing-plan
make -C experiments/petrarch timing-run MODEL="$MODEL"
make -C experiments/petrarch timing-score MODEL="$MODEL"
```

Override `PASSAGES="..."` to run on any other UTF-8 verse files.

Pass `--input-rate` and `--output-rate` (per 1M tokens) to `timing_study.py`
to compute `cost` and `cost_per_1k_tokens` alongside `seconds_per_1k_tokens`.

## Blind adjudication and scoring

1. Open the exported `timing-*.tsv` before inspecting per-policy artifacts.
2. For each disagreement row, fill:
   - `chosen`: `a`, `b`, or `other`
   - `other_json`: when `chosen` is `other`, a JSON object with all seven
     morphology keys (`lemma`, `pos`, `gender`, `number`, `person`, `tense`,
     `mood`)
   - `adjudication_seconds`: whole seconds spent adjudicating the token
3. Score offline:

```sh
uv run python -m experiments.petrarch.timing_study \
    --adjudicate tmp/petrarch-timing/.../timing-2-....json \
    --input-rate 1.25 --output-rate 5.0
```

The scorer verifies that the sheet matches the saved trial artifacts, then
reports per-policy agreement, corrections per 1,000 tokens, model seconds per
1,000 tokens, token totals, optional monetary cost per 1,000 tokens, and
total adjudication time.

## Pilot run (RVF 3 and RVF 4)

A first live run used `chatgpt:gpt-6-luna` with provider defaults,
`max_turns=3` and prompt digest `19e45b8e605f` on [RVF 3](rvf03.txt) (104
tokens) and [RVF 4](rvf04.txt) (99 tokens), 203 tokens in total. An initial
attempt on `rvf04` under `unique` failed after three turns (239.1 s) because
trailing punctuation was attached to `word`; after adding `strip_word_punct`
normalization in `timing_study.py` (without changing `PROMPT.md`), the
resumed `unique` trial on `rvf04` settled in one turn.

Both policies agreed on 193 of 203 tokens (95.1%). The 10 disagreements
(`rvf03`: `1.7 si`, `2.6 factore`, `11.1 che`; `rvf04`: `1.1 Que'`,
`1.2 ch'`, `5.6 le`, `9.2 sé`, `11.1 humiltate`, `11.2 exaltar`, `13.7 si`)
were adjudicated blind by the assistant before inspecting per-policy files
(human review time and provider token usage were unavailable and remain
unmeasured).

| Policy | Passages | Tokens | Turns | Model seconds | Seconds / 1k tokens | Matched | Corrections | Agreement | Corrections / 1k tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `unique` | 2 | 203 | 2 | 181.31 | 893.17 | 198/203 | 5 | 97.54% | 24.63 |
| `combined` | 2 | 203 | 3 | 251.37 | 1238.26 | 197/203 | 6 | 97.04% | 29.56 |

- `rvf03`: `unique` 1 turn / 92.38 s, `combined` 2 turns / 170.67 s.
- `rvf04`: `combined` 1 turn / 80.70 s, `unique` 1 turn / 88.93 s.
- On the 10 adjudicated items, `unique` matched 5, `combined` matched 4, and
  neither matched `rvf04 11.1 humiltate` (standard modern lemma `umiltà`).

On this two-sonnet sample, adding unanimous neighbor preferences (`combined`)
did not improve agreement or reduce model turn time over `unique` alone,
consistent with the offline RVF 2 benchmark, and one-shot model drafts still
left context-dependent items requiring adjudication. Within `dante-corpus`,
this pilot completes the bounded Petrarch transfer check; broader cross-work
generalization and workflow optimizations for reviewing and correcting LLM
drafts belong to separate projects.
