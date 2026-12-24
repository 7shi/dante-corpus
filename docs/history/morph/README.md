# morph — Layer 2: Morphology & Lemma

> **Storage update** — Accepted annotations live in `annotations/`.
> Use `make check` at the project root. The per-layer generation commands
> below describe the historical workflow at `541aca1`. See the
> [retirement record](../migration/RETIREMENT.md) for current tools.

Per-token **morphology and lemma** (lemma, POS, gender, number, person, tense, mood, note) across all 100 cantos of the *Divina Commedia*. Annotates only what the Italian grammar determines; interpretive judgments stay downstream (see [`../PLAN.md`](../../../PLAN.md)).

**Status**: Complete across all 100 cantos, verified offline at **0 hard / 0 soft** (`make -C morph check`). See [`CORRECTIONS.md`](CORRECTIONS.md) for correction patterns.

## Key Design Points

- **1:1 alignment to Layer 1**: Every alpha token in `Line.tokens` receives exactly one row. Contractions keep their surface form intact while recording decomposed lemmas (`Nel → in+il`, `del → di+il`).
- **Closed `pos` vocabulary**: `pos` is a `+`-join (no spaces) of 12 atomic tags (`morph.CLOSED_ATOMIC_POS`): `verb`, `noun`, `proper noun`, `pronoun`, `relative pronoun`, `adjective`, `article`, `preposition`, `adverb`, `conjunction`, `numeral`, `interjection`. A compound `pos` of *k* components has a *k*-component `lemma` in reading order (`Nel` → `in+il` / `preposition+article`; `Rispuosemi` → `rispondere+mi` / `verb+pronoun`).
- **Orthogonal `mood` × `tense` (`morph.MOOD_TENSES`)**: every verbal row carries one of 7 moods with its allowed tenses; non-verbs carry neither. Composite tenses, passive, and other multi-token operators are never stored on one token (they are serve-time derivations, see [`PLAN.md`](PLAN.md)).

  | `mood` | `tense` | `person` / `number` / `gender` |
  | :--- | :--- | :--- |
  | `indicative` | `present`, `imperfect`, `remote past`, `future` | person + number; no gender |
  | `subjunctive` | `present`, `imperfect` | person + number; no gender |
  | `conditional`, `imperative` | `present` | person + number; no gender |
  | `infinitive`, `gerund` | *(blank)* | none |
  | `participle` | `present`, `past` (`future`: Latinate *fatturo*, *passuri*) | number; gender on past/future; no person |

  Archaic synthetic forms map onto these classes with an explanatory `note` (`fora` → `conditional` `present`, *fora = sarebbe*; Latin perfects `Adhaesit`, `Delectasti` → `remote past`).
- **Host-head rule for fused verbs**: on `verb+pronoun*` rows the inflection columns record the **verbal host** only (`aprirmi`: `infinitive`, no person/number; `Rispuosemi`: 3 sg. remote past). An enclitic's own person/number/gender is derived from its lemma component by `morph.clitic_features()` (`mi` → 1 sg., `la` → 3 sg. f.; with its `case/` value, a locative/ablative `ci`/`vi`/`ne` gives none).
- **Clitic-form pronoun lemmas (`morph.pronoun_lemma_violations`)**: an unstressed pronoun is lemmatized to its standard clitic form (`mi`, `ti`, `ci`, `vi`, `si`, `lo`, `la`, `li`, `le`, `gli`, `ne`; `loro`) whatever its surface allomorph — `m'` → `mi`, `me ne` → `mi`, `te lo` → `ti`, `se ne` → `si`, Dante's dative `li`/`i` → `gli`, object `il` → `lo`. `ne` keeps `ne` in every sense: *us* is an accusative or dative `ne`, the partitive or adverbial one is ablative or genitive. A stressed oblique keeps its own form (`a me` → `me`, `sé`, `noi`; `meco` → `me+con`) and a subject pronoun its nominative (`io`, `tu`, `egli`). The lemma thus never encodes person or case: person comes from `clitic_features()`, case from [`case/`](../case/README.md). Every enclitic on a fused verb is a clitic form; the allomorphs `ce`/`ve`/`se`/`il` never appear as lemmas.
- **One lemma per word**: variants that differ only in spelling or sound share the modern standard lemma (*loco* `luogo`, *surgere* `sorgere`, *omai* `ormai`); the surface keeps the old form. Words with their own dictionary entry stay apart, and the form decides between them (*poscia* `poscia`, not `poi`; *augello* `augello` beside `uccello`; *sì* `sì`, not `così`; *però* `però`, not `perciò`). A reflexive verb takes the plain infinitive (*si levò* `levare`, *m'intuassi* `intuare`), except verbs that dictionaries enter only as pronominal: `accorgersi`, `addarsi`, `avvedersi`, `ingegnarsi`, `inginocchiarsi`, `lagnarsi`, `pentirsi`, `raccorgersi`, `vergognarsi`. A name takes the spelling of its `entity` canonical name (*Fiorenza* `Firenze`); names of peoples and parties are lower case (`giudeo`). Latin quotations keep Latin lemmas. A participle takes the infinitive when its `pos` is `verb` (*accesa* `accendere`) and its own masculine singular when its `pos` is `adjective` (*accesi* `acceso`). An article is `il` or `uno` in every form, alone or fused (*la* `il`, *un'* `uno`, *nella* `in+il`, *co'* `con+il`); its gender and number stay in their own fields. The conjunction *ché* is `ché`, not `che` or `perché`. A third-person subject pronoun or demonstrative takes the masculine singular of its own word, singular and plural alike: *elli*, *ei*, *e'*, *el*, *ello* `egli`; *ell'*, *elle* `ella`; *essa*, *essi* `esso`; *colei*, *coloro* `colui`; *costei*, *costoro* `costui`; *quei* `quello`; *questi* `questo`.
- **Superlatives**: a regular form in *-issimo* takes the lemma of its adjective (*altissimo* `alto`). *Novissimo* (last) and words with their own dictionary entry (*maggiore*, *sommo*) keep theirs. The degree is computed by [`declension.py`](../../NOMINALS.md) and not stored.
- **Conjunction or adverb**: a word that opens a clause as its marker is a `conjunction` (*come*, *quando*, *mentre*, *onde* = *therefore*), and so are the connectives *però*, *dunque*, *adunque*. *Perché* = *why*, *onde* = *whence* in a question, *quanto*, *ove*, *dove* and *sì* are `adverb`. The locative *ci*/*vi* is a `pronoun` in the locative case without person or number. An ordinal, and a pronoun form that modifies a noun (*che cosa*, *nulla speranza* `nullo`), is an `adjective`.
- **Machine-readable `note` flags**: Alongside linguistic descriptors (`contraction`, `elision`, `apocope`, `archaic`, `reflexive`, `enclitic pronoun`, `Latin`), comma-separated flags encode hand-verified exemptions for downstream layers:
  - `NO_NP` / `CONT_NEXT` (Layer 3): fixed-idiom nouns (`incontro`) and nouns split by an enjambed line break (none at present: *Par.* 26:10 `dia` is the adjective *divo*).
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

- **Hard**: Exact token count/order per line and verbatim Layer-1 word match; closed-tag membership for `gender` (`m./f./n.`), `number` (`sg./pl.`), and `person` (`1/2/3`) (`vocab`); and the purely formal rules of `morph.formal_feature_violations` (`feature`): the closed `pos` vocabulary and compound `lemma`/`pos` component count, the `(mood, tense)` matrix, required/forbidden phi-features per mood, no `mood`/`tense` on non-verbs. Rows flagged `FOREIGN` are checked for the `pos` vocabulary only.
- **Soft** (`tag`): clitic-form pronoun lemmas (`morph.pronoun_lemma_violations`), skipped on `FOREIGN` rows.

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

`-c`/`--canto` accepts specs such as `1`, `11-20`, `12-`, `-20`, or comma-separated mixes (`1,3-5,11-`). Build model defaults come from [`../model.mk`](../../../model.mk).
