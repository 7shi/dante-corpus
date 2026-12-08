# morph — Layer 2: Morphology & Lemma

Per-token **morphology and lemma** (lemma, POS, gender, number, person, tense, mood, note) across all 100 cantos of the *Divina Commedia*. Annotates only what the Italian grammar determines; interpretive judgments stay downstream (see [`../PLAN.md`](../PLAN.md)).

**Status**: Complete across all 100 cantos, verified offline at **0 hard / 0 soft** (`make -C morph check`). See [`CORRECTIONS.md`](CORRECTIONS.md) for correction patterns.

## Key Design Points

- **1:1 alignment to Layer 1**: Every alpha token in `Line.tokens` receives exactly one row. Contractions keep their surface form intact while recording decomposed lemmas (`Nel → in+il`, `del → di+il`).
- **Machine-readable `note` flags**: Alongside linguistic descriptors (`contraction`, `elision`, `apocope`, `archaic`, `reflexive`, `enclitic pronoun`, `Latin`), comma-separated flags encode hand-verified exemptions for downstream layers:
  - `NO_NP` / `CONT_NEXT` (Layer 3): fixed-idiom nouns (`fin che`, `allotta`) and enjambed split words (*Par.* 26:10 `dia`).
  - `RELCL_HEAD` (Layer 4): non-nominal antecedents of `acl:relcl` clauses.
  - `AD_SENSUM` / `FOREIGN` (Layer 4): notional agreement and non-Italian passages (Occitan, Latin, distortion).

## Output Format

`morph/<canticle>/NN.tsv` — one tab-separated row per Layer-1 token (`line  word  lemma  pos  gender  number  person  tense  mood  note`).

Example (*Inferno* 1:1–2):

```tsv
line	word	lemma	pos	gender	number	person	tense	mood	note
1	Nel	in+il	preposition+article	m.	sg.				contraction
1	mezzo	mezzo	noun	m.	sg.				
2	mi	mi	pronoun		sg.	1			reflexive
2	ritrovai	ritrovare	verb		sg.	1	remote past	indicative	
```

## Check

`--check` validates all committed artifacts offline (`dante_corpus.morph.validate_line`):

- **Hard**: Exact token count/order per line and verbatim Layer-1 word match.
- **Soft**: Closed-tag membership for `gender` (`m./f./n.`), `number` (`sg./pl.`), and `person` (`1/2/3`).

## Usage

### Querying (Consumers, Zero Model Calls)

```bash
dante-corpus text morph inferno 1:1-3
dante-corpus text morph inferno 1:1-3 --format json
```

In Python, read via `Canto.morph()` (`line -> tuple[MorphRow, ...]`).

### Validation & Build (Build-Time Only)

```bash
make -C morph check                    # validate all 100 cantos offline (0 hard / 0 soft)
make -C morph MODEL=ollama:gpt-oss
uv run morph/morph.py inferno [-c SPEC] [-m MODEL] [--force] [--check]
```

`-c`/`--canto` accepts specs such as `1`, `11-20`, `12-`, `-20`, or comma-separated mixes (`1,3-5,11-`). Build model defaults come from [`../model.mk`](../model.mk).
