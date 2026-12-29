# entity — LLM Regeneration: Status Report & Plan

This document records the state of the first full LLM regeneration of `entity/` (all 100 cantos via `dante_corpus.harness`, model `gemma-4-31b-it`) and the plan for producing committable data by comparing it with a second, independent LLM generation (`Qwen3.8-Flash-Next`) and the `--bootstrap` baseline. Corrections, once applied, are recorded as pattern summaries in [`CORRECTIONS.md`](CORRECTIONS.md) (same convention as [`../skel/CORRECTIONS.md`](../skel/CORRECTIONS.md)).

For the layer design, see [`ARCHITECTURE.md`](ARCHITECTURE.md); for the system prompt, see [`PROMPT.md`](PROMPT.md).

---

## 1. Repository State

Nothing from this work is committed yet. HEAD still contains the bootstrap TSVs; the working tree holds the comparison sets below.

| Path | State |
| :--- | :--- |
| `entity/bootstrap/{canticle}/*.tsv` | `--bootstrap` output (identical to the TSVs committed at HEAD); comparison baseline, untracked |
| `entity/gemma4/{canticle}/*.tsv` | Raw LLM output, model `google:gemma-4-31b-it`; untracked |
| `entity/qwen3.8fn/{canticle}/*.tsv`, `entity.log` | Raw LLM output and run log, model `Qwen3.8-Flash-Next` (`strata:iq3_s`); untracked |
| `entity/{inferno,purgatorio,paradiso}/` | Where `entity.py` writes; currently absent (git shows 100 deletions) until the adopted data is written (Phase 5) |
| `entity/gemma4/entity.log` | JSONL run log of the gemma4 run (moved from `entity/entity.log`; `*.log` is ignored by `.gitignore`) |
| `resources/entity/index.tsv`, `docs/history/entity/ARCHITECTURE.md` | Describe the bootstrap data; updated only when adopted data is produced (Phase 6) |

The comparison directories are temporary: they are not committed and are deleted when this work ends.

---

## 2. Status Report (gemma4 Run)

### 2.1 Mechanical Validation

- `make -C entity stats` / `check`: **0 hard / 0 soft** violations.
- `uv run pytest`: **591 passed**.
- Both gates check schema and span integrity only; they do not verify that a `canonical` is correct.

| Metric | `bootstrap/` | `gemma4/` | `qwen3.8fn/` |
| :--- | ---: | ---: | ---: |
| Mentions | 2,171 | **3,856** | **3,550** |
| Multi-line spans | 4 | **68** | 59 |
| Distinct canonical entities (canonical, category) | 1,092 | 1,459 | 1,428 |
| `proper` / `periphrasis` / `demonym` | 1,911 / 52 / 208 | 2,160 / **1,493** / 203 | 2,041 / **1,351** / 158 |
| `PERSON` / `PLACE` / `DEITY` / `GROUP` | 828 / 547 / 349 / 265 | 1,437 / 904 / 666 / 345 | 1,518 / 757 / 552 / 281 |
| `ASTRONOMY` / `CREATURE` / `WORK` / `OTHER` | 54 / 91 / 35 / 2 | 222 / 210 / 53 / 19 | 187 / 180 / 52 / 23 |

All three sets now carry zero-mention sentinel rows (`L 0 L 0`, `3aa56e9`; backfilled into `bootstrap/` and `gemma4/` by `migrate_sentinels.py`); sentinels are excluded from every count here.

### 2.2 Run Log (`entity/gemma4/entity.log`)

- `summary` record present: model `google:gemma-4-31b-it`, 100/100 cantos, 3,477/3,477 units passed (`stop_reasons: settled` for all).
- Wall clock ≈ 25.6 h (2026-12-08 19:35 → 2026-12-09 21:14 UTC); mean turn 26.5 s, max turn 219 s.
- 1 API retry (15 s); 0 empty responses; 0 max-length retries.
- `used_fallback`: 0; `passed: false`: 0; errors: 0.
- One unit needed 2 turns: `paradiso:30:91-96` (6-column row → parse error, accepted on retry).

### 2.2a Run Log (`entity/qwen3.8fn/entity.log`)

- `summary` record: model `strata:iq3_s`, 100/100 cantos, 3,477/3,477 units passed, 0 hard / 0 soft violations; `prompt_digest` `8e862616…`.
- The run was resumed across sessions (257 units `replayed` from the TSVs; 110 `canto_complete` records for 100 cantos; 2 requests without a response at interruption points, *Inf.* 5:1–3 and 7:67–69).
- Timestamps 2026-12-12 08:21 → 2026-12-14 13:11 UTC; summary wall clock ≈ 48.3 h; mean turn 53.9 s, max turn 1,970 s, 82 slow turns. About 2× gemma4 per turn.
- 0 API retries; 0 fallback; 0 max-length retries; 3 empty responses.
- 5 units needed more than one turn, all accepted on retry: empty response (*Purg.* 11:124–126 ×2, 19:58–60), 8 columns (*Purg.* 29:85–87), span outside unit (*Par.* 15:31–36), mention type `PERIPHROSIS` (*Par.* 20:22–27).

### 2.2b Bootstrap Precision

Measured with `entity.py --compare bootstrap gemma4 qwen3.8fn` (normalized spans and canonicals). Each bootstrap row gets a verdict from the two models:

| Verdict | Rows | Meaning |
| :--- | ---: | :--- |
| kept | 1,982 | both models keep the span with the same (normalized) canonical |
| kept-partly | 109 | one model keeps it |
| relabeled | 19 | neither keeps it; at least one has the span with another canonical |
| moved | 8 | neither keeps it; an overlapping span exists |
| dropped | 53 | no model has the span or an overlapping one |

All 189 non-`kept` rows were reviewed by hand; an 80-row fixed random sample of `kept` rows was spot-checked.

| Error | Rows | Examples |
| :--- | ---: | :--- |
| Not an entity | 60 | adverb `indi`/`Indi` → Indiani (50; 2 real `Indi` at *Purg.* 32:41, *Par.* 29:101 are correct); `tòsco` poison (*Inf.* 13:6, *Purg.* 25:132); verbs `galli`, `corsi`/`Corsi`, `perse` ×2; `latino`/`latin` meaning language or speech (*Par.* 10:120, 12:144, 17:35) |
| Wrong referent | 15 | `Latino` (King Latinus, as Latini), `gran vermo` (Cerbero), *Inf.* 6:80 `Arrigo` (as Enrico VII), `Dïonisio`, `Deï`/`Dei` ×3 (Dio, as Dèi pagani), *Par.* 16:92 `Arca` (family, as Ark of the Covenant), *Par.* 16:123 `Giuda` (Giuochi family, as Iscariot), *Par.* 18:136 `Polo` (San Paolo), *Par.* 6:10 and 6:86 `Cesare`, *Par.* 10:53 `Sol de li angeli` (Dio, as Sun), *Purg.* 7:119 `Iacomo` (Giacomo II d'Aragona, as San Giacomo), *Par.* 16:129 `Tommaso` (the Apostle, as Aquinas) |
| Wrong category | 3+ | `Montone` (`ASTRONOMY`), `Farsalia` (`PLACE`), `Israèl` (`PERSON`, found in the `kept` sample: the verdict compares canonicals only) |
| Malformed canonical | 2+ | composites `Saladino / Sultano d'Egitto`, `Città di Dite / Lucifero` (*Inf.* 34:20 `Dite` is Lucifero) |
| Demonym naming one person | 4 | `Mantoan` (Sordello), `Greco` (Omero), `Guasco` (Clemente V), `Lombardo` (Bartolomeo della Scala): tagged as `GROUP` demonyms; whether to keep these literal rows is a scope question |

- About 80 of 2,171 rows are clearly wrong (**precision ≈ 96 %**); with the `kept` sample (2 problems in 80, neither a wrong referent), a further few dozen category/canonical-form issues are likely among the `kept` rows.
- 60 of the errors are surface stop words, fixable in gazetteer Pass 2 with morph lemma/POS (Phase 5 step 2).
- The other 109 + 19 + 8 non-`kept` rows that are not errors are canonical-form variants (`Brunetto` vs `Brunetto Latini`, `Pantasilea`/`Pentesilea`), title-extended spans (`Simon` → `Simon mago`), or cases where one model dropped a correct seed row (*Purg.* 14:100 `Fabbro`, 23:87 `Nella`, *Inf.* 33:85 `Ugolino` …).
- Both models agree on a wrong referent in at least one seed row (*Purg.* 7:86 `Mantoan` → Virgilio).

### 2.2c Calibration of Rows Not in the Bootstrap

Rows absent from `bootstrap/`, by agreement of `gemma4/` and `qwen3.8fn/` (`--compare`): A (both, same canonical) 738, C (both, canonicals differ) 283, gemma4 only 755, Qwen only 429. A fixed random sample of 40 rows per class (`random.Random(0)`) was judged by hand (judged by Claude, not yet checked by a person; ±15 % at this sample size).

| Label | A | C | gemma4 only | Qwen only |
| :--- | ---: | ---: | ---: | ---: |
| In scope, referent correct | 17 | — | 8 | 17 |
| Role / deictic / anaphoric noun (referent correct, out of scope by the Phase 4 recommendation) | 18 | — | 3 | 11 |
| Common cosmological noun (`sol`, `terra`, `ciel`, `luna`) | 3 | — | 10 | 0 |
| Plural referent | 0 | 1 | 1 | 2 |
| Not an entity (`Danar` money, `fortuna` chance, `il pertugio`, `chelidri` …) | 2 | — | 6 | 5 |
| Wrong referent | **0** | — | 12 | 5 |
| C: both acceptable, canonical form differs (`Primum Mobile`/`Primo Mobile`, `Empyrean`/`Empireo`) | | 10 | | |
| C: only Qwen right | | **23** | | |
| C: only gemma4 right | | 1 | | |
| C: neither right | | 5 | | |

- **A**: no wrong referent in the sample, so agreement is a usable confidence signal for the referent. Scope is not: about half of A is role nouns (`'l duca mio`, `lo mio segnore`, `la tua donna`), which both models extract alike. A can be accepted after the Phase 4 scope rules, without row-by-row referent review. The known shared error *Par.* 11:69 (Amiclate) shows the rate is low, not zero.
- **C**: a quarter are form variants the alias table does not yet cover. Of the rest, Qwen is right far more often than gemma4 (23 : 1), e.g. *Inf.* 5:54 Semiramide, 7:8 Pluto, 19:70 Niccolò III, 20:82 Manto, *Purg.* 31:100 Matelda, *Par.* 11:50 San Francesco, 23:73 Maria. C still needs review, but Qwen's canonical is the better default.
- **Single-model rows** are low precision: gemma4 only ≈ 20 % in scope and correct (mostly cosmological nouns and wrong referents), Qwen only ≈ 40 %. They need review, or can be dropped by default.

### 2.3 Diff Against `bootstrap/`

Spans are matched by `(start_line, start_token, end_line, end_token)`.

| Outcome | Count |
| :--- | ---: |
| Same span, identical row | 1,949 |
| Same span, `canonical` changed | 97 |
| Same span, `category` changed | 37 |
| Same span, `mention_type` changed | 9 |
| Span changed (overlapping replacement) | 44 |
| Added (no overlapping baseline row) | 1,679 (`periphrasis` 1,369, `proper` 258, `demonym` 52) |
| Dropped (no overlapping current row) | 56 |

### 2.4 Improvements

- **Bootstrap false positives removed** (54 of 56 drops): the adverb `indi`/`Indi` → `Indiani` (48), `perse` (verb) → `Persiani`, `corsi` (verb) → `Corsi`, `tòsco` (poison) → `Toscani`, `galli` (verb) → `Galli`, `latino` (language) → `Latini`.
- **Bootstrap misidentifications corrected**: *Inf.* 6:22 `gran vermo` Lucifero → Cerbero; *Inf.* 12:107 `Dïonisio` Areopagita → Dionisio I di Siracusa; `Deï`/`Dei` (Latin genitive) Dèi pagani → Dio (*Par.* 12:93, 15:29, *Purg.* 10:44); `Montone`, `Marte`, `Saturno` → `ASTRONOMY`; `Israèl`, `Sesto` → `PERSON`; parenthetical canonicals (`Lago di Garda (Benaco)`, `Latini (Italiani)` …) simplified.
- **Title / honorific spans**: `ser Brunetto`, `conte Ugolino`, `maestro Adamo`, `fra Dolcin`, `Ugo da San Vittore`.
- **Context-dependent periphrases** (the main goal of the LLM pass), e.g. *Inf.* 3:59–60 `colui che fece per viltade il gran rifiuto` → Celestino V; *Inf.* 5:61–62 → Didone; *Inf.* 13:58–59 → Pier della Vigna; *Inf.* 31:115–116 → Zama; *Purg.* 7:130 `il re de la semplice vita` → Arrigo d'Inghilterra; *Purg.* 11:80–81 → Oderisi; *Par.* 21:127–128 `il gran vasello de lo Spirito Santo` → San Paolo; *Par.* 32:10–11 → Rut.

### 2.5 Problems

#### (a) Seed rows wrongly dropped

- *Purg.* 14:100 `Fabbro` (Fabbro de' Lambertazzi) and *Purg.* 23:87 `Nella` (wife of Forese).
- Remaining bootstrap false positives kept by the model: *Inf.* 16:86 `Indi`, *Par.* 20:125 `indi` (both adverbs).

#### (b) Over-extraction

- **Anaphoric role nouns** as `periphrasis`: `lo duca mio`, `'l maestro`, `la mia donna`, `padre`, `il poeta`, `monte` … (Virgilio 265, Beatrice 82, Dante 28 among added periphrases). This conflicts with the non-goal "no open-ended discourse coreference" in `ARCHITECTURE.md` §1. (2026-12-29: they are named in the view [`coref`](../../COREFERENCE.md), not in `entity`.)
- **Common cosmological nouns** as `proper`: `sol`/`sole`, `terra`, `ciel`/`cielo`, `luna` (~140). Some `terra` rows mean "ground"; `ciel` is split between `Cielo` and `Paradiso`.
- **Plain misreadings**: *Inf.* 20:9 `le letane` (litanies) → Lethe; *Inf.* 31:67 `Raphèl` (Nimrod's gibberish) → `DEITY`; *Par.* 7:3 `malacòth` → `GROUP`; `coverto`, `danar`, `capo`, `lasciolla` as entities; `cherci` (clergy) → Cerchi; *Inf.* 19:71 `li orsatti` → Bernesi (Orsini).

#### (c) Wrong referent in periphrases

Spot checks: ~20 % of long periphrases and ~6/45 of a random sample of 2–5-token periphrases name the wrong entity. Many errors come from missing scene context (who is speaking), since each unit sees only its own sentence group.

| Location | Surface | `gemma4/` | Correct |
| :--- | :--- | :--- | :--- |
| *Inf.* 7:91 | colei ch'è tanto posta in croce | Luna | Fortuna |
| *Inf.* 10:110 | quel caduto | Padre di Farinata | Cavalcante |
| *Inf.* 10:130–131 | dolce raggio di quella il cui bell' occhio tutto vede | Dio | Beatrice |
| *Inf.* 12:38–39 | colui che la gran preda levò a Dite | Lucifero | Cristo |
| *Inf.* 17:3 | colei che tutto 'l mondo appuzza | Minotauro | Gerione |
| *Inf.* 25:88 | Lo trafitto | Antaeo | (the pierced thief) |
| *Inf.* 27:105 | mio antecessor | Lucifer | Celestino V |
| *Inf.* 28:85 | Quel traditor che vede pur con l'uno | Polifemo | Malatestino |
| *Inf.* 32:17 | gigante | Nimrod | Anteo |
| *Inf.* 33:80 | bel paese là dove 'l sì suona | Toscana | Italia |
| *Purg.* 5:44 | 'l poeta | Dante | Virgilio |
| *Purg.* 7:86 | 'l Mantoan | Virgilio | Sordello |
| *Purg.* 9:10 | quel d'Adamo | Virgilio | (Dante's body) |
| *Purg.* 33:38 | l'aguglia che lasciò le penne al carro | Cygnus | Aquila |
| *Par.* 6:86 | terzo Cesare | Giustiniano | Tiberio |
| *Par.* 9:92–93 | la terra ond' io fui … | Firenze | Marsiglia |
| *Par.* 11:39 | cherubica luce | Alberto Magno | San Domenico |
| *Par.* 11:69 | colui ch'a tutto 'l mondo fé paura | Amiclate | Cesare |
| *Par.* 16:42 | quei che corre il vostro annüal gioco | Sole | (palio runner) |
| *Par.* 17:3 | quei ch'ancor fa li padri ai figli scarsi | Enea | Fetonte |
| *Par.* 17:71 | gran Lombardo | Giustiniano | Bartolomeo della Scala |
| *Par.* 19:131 | quei che guarda l'isola del foco | Anchise | Federico II d'Aragona |
| *Par.* 32:1 | quel contemplante | Tommaso d'Aquino | San Bernardo |
| *Par.* 32:127–129 | quei che vide tutti i tempi gravi … | Enea | San Giovanni Evangelista |
| *Par.* 32:128–129 | la bella sposa che s'acquistò con la lancia e coi clavi | Cartagine | Chiesa |

Regressions on literal proper nouns (same span, baseline was right or closer): *Inf.* 20:46 `Aronta` → Caronte/`CREATURE`; *Inf.* 27:47 `Montagna` → Montefeltro/`PLACE`; *Purg.* 5:69 `Carlo` → Carlo Magno; *Par.* 5:81 `Giudeo` → Giuda Iscariota; *Par.* 18:136 `Polo` → Marco Polo (San Paolo); *Par.* 32:119 `Agusta` → Dio (Maria); *Par.* 8:37 canzone title → `CREATURE`; category errors `Iuba` → `PLACE`, `Ciotto` → `PLACE`, `Gaville` → `PERSON`, `Tarpëa` → `PERSON`.

#### (d) Canonical drift

| Measure | `bootstrap/` | `gemma4/` |
| :--- | ---: | ---: |
| Surfaces mapped to >1 canonical | 2 | 28 |
| Near-duplicate canonical pairs | 20 | 39 |

- **Non-Italian canonicals**: Simon Magus, Latinus, Nimrod, Ghent, Lille, Juba, Griffin, Lethe, Geryon, Lucifer, Cygnus, Ursa Major, Lord of Hautefort, Ruler of Gallura, King of Portugal / Norway / Rascia, Cacciaguida's father.
- **Variant spellings of one entity**: Lete/Lethe, Lucifero/Lucifer, Gerione/Geryon/Geryone, Empireo/Empirio/Empyreo, Gesù Cristo/Cristo/`Dio (Gesù Cristo)`, Maria/Maria Vergine, Purgatorio/Monte Purgatorio, Appennino/Apennino, Padovani/Padoani, Dei/Dèi, Aquila Imperiale/imperiale, Francesco d'Assisi/San Francesco d'Assisi, Ilio/Troia.
- **Composite canonicals**: `Maria, Lucia, Beatrice`, `Dante e Virgilio`, `Virgilio e Beatrice`, `Cristo e Maria`, `Sole e Luna`, `Apollo e Artemide`, `Pietro e Paolo`, `Virgilio e Statilio` (sic).
- **Malformed canonicals**: `Paradiso Canto 6`; lowercase `sommersi`, `quel da Pisa`, `figli di Ugolino`, `pertugio`, `la Bestia`; generic `Anima`, `Mostro`, `Angelo`, `Papa`.

#### (e) Span shape

- Article inclusion is inconsistent: `maestro` / `'l maestro` / `lo mio maestro`, `sole` / `'l sol` / `il sole`.
- Spans starting with a preposition: *Par.* 13:37 `nel petto onde …`, *Par.* 19:139 `di Norvegia`.
- Spans with odd boundaries: *Par.* 9:127 `colui è pianta che …`, *Par.* 24:93 `vecchie e 'n su le nuove cuoia`.
- Nesting is permitted (114 overlapping pairs), but *Purg.* 14:88–89 nests the Calboli span three levels deep.

---

## 3. Plan

Principle: no row is accepted because one model produced it. Each row is classified by agreement across `bootstrap/`, `gemma4/`, and `qwen3.8fn/`; the reliability of each agreement class is measured on a manually reviewed sample before it is trusted; deterministic rules handle what can be decided mechanically; and the remaining disagreements are resolved in a recorded review table.

### Phase 0 — Workspace

- Keep `entity/bootstrap/` and `entity/gemma4/` untracked until the final adoption decision.
- Done: the gemma4 run log was moved from `entity/entity.log` to `entity/gemma4/entity.log`, because the harness appends to the `--log` file and reads prior records from it.

### Phase 1 — Qwen Generation

- Use the same `PROMPT.md`, the same bootstrap seed, and the same unit segmentation as the gemma4 run, so that the two runs differ only in the model. Seed and prompt fixes (§3 Phase 5) are deliberately **not** applied before this run.
- Pilot first on cantos with dense periphrasis (*Inf.* 1, 12, 27; *Purg.* 7; *Par.* 9, 11, 17, 32) to check output validity, retry rate, and time per unit; then run all 100 cantos.
- Run with `make -C entity MODEL=strata:iq3_s` (the `strata` provider requires `llm7shi>=0.35.1`, `87781d8`). Output is written to `entity/{canticle}/` and the log to `entity/entity.log`; after generation both are moved by hand to `entity/qwen3.8fn/`.
- Record the §2.1 / §2.2 metrics for the Qwen run alongside the gemma4 ones.

### Phase 2 — Three-Way Comparison Tool

Promote the ad-hoc scratch scripts (span diff, canonical-variant census) into a reproducible command (e.g. `entity.py --compare DIR...`) that reads any number of entity directories and reports:

- Per set: the §2.1 counts and the §2.5(d) canonical-drift measures.
- **Normalization before matching**:
  - spans: strip leading prepositions/articulated prepositions and, for `proper`/`demonym`, leading articles (using `morph/` POS);
  - canonicals: apply an alias table (gazetteer forms first; Italian forms over English/Latin; spelling variants such as Lete/Lethe, Gerione/Geryon).
- **Match levels**: span overlap → normalized canonical equal → category equal.
- **Agreement classes** for each normalized row:

| Class | Meaning |
| :--- | :--- |
| A3 | In all three sets with the same canonical (mostly seed rows) |
| A2 | Not in `bootstrap/`, but `gemma4/` and `qwen3.8fn/` agree on span and canonical |
| C | Both models have the span, but the canonicals (or categories) differ |
| G1 / Q1 | Only `gemma4/` / only `qwen3.8fn/` has the row |
| B1 | Only `bootstrap/` has the row (seed dropped by both models) |

### Phase 3 — Calibration

- Fully review a few cantos by hand (e.g. *Inf.* 1, *Purg.* 7, *Par.* 11), including agreed rows, and measure the precision of each class.
- Agreement only counts as a confidence signal if A2 precision is high. Known risks:
  - **Shared scope bias**: both models receive the same prompt, so both may extract role nouns or common cosmological nouns. Scope is decided by rules (Phase 4), not by agreement.
  - **Shared context gap**: wrong referents caused by the missing speaker or scene (§2.5(c)) can be reproduced identically by both models.
- Seed rows are given to both models, so agreement on them is expected; precision is measured on non-seed rows.
- Check that every §2.5(c) case lands in C, G1, or Q1 rather than A2. If wrong referents appear in A2, agreement cannot be used to skip review for periphrases.

### Phase 4 — Scope Decisions (decided)

Decided after the §2.2b/§2.2c results and recorded in `PROMPT.md` (scope rules) and `ARCHITECTURE.md` §1 (Scope Rules table):

| Question | Decision |
| :--- | :--- |
| Role nouns and deictic/anaphoric descriptions (`il duca mio`, `la mia donna`, `'l maestro`, `quel di mezzo`) | Exclude: keep a periphrasis only if the span alone identifies its referent without knowing the speaker or scene |
| Common cosmological nouns (`sole`, `luna`, `terra`, `cielo`, `mondo`) | Keep as `proper` only where the seed has them; periphrases of the Sun/Moon/Earth and named planets, constellations, and heavens remain |
| Plural referents (`li due poeti`, `tre donne benedette`) | Exclude; named collectives remain `GROUP` |
| Demonym naming one person (`'l Mantoan` → Sordello, `quel Greco` → Omero, `il Guasco` → Clemente V, `gran Lombardo` → Bartolomeo della Scala) | `periphrasis` / `PERSON` with the person's canonical |
| Article / preposition in spans | `proper`/`demonym`: name only; `periphrasis`: full noun phrase without leading prepositions (the earlier recommendation; adopted with the rest, not separately confirmed) |
| Canonical form | Italian; one entity per row |

### Phase 5 — Building the Adopted Data

1. **Deterministic rules**, applied to the merged candidates (a canonicalization function in `dante_corpus/entity.py`, analogous to `skel`'s `canonicalize_unit()`):
   - Phase 4 scope filters;
   - span trimming;
   - canonical alias normalization;
   - restore seed rows dropped without reason (*Purg.* 14:100 `Fabbro`, 23:87 `Nella`, other B1 rows after review);
   - remove bootstrap false positives (adverb `indi`, verbs `perse`/`corsi`/`galli`, `tòsco`, `latino` as language).
2. **Seed fix**: apply the same exclusions in Pass 2 of `gazetteer.py`, using lemma/POS (adverb, verb) rather than surface-only stoplists.
3. **Validator checks** (soft violations to be driven to zero) in `validate_entities()`:
   - canonical not in Italian form;
   - composite canonical (` e `, `, `) or lowercase-initial canonical;
   - canonical conflicting with the gazetteer;
   - span starting with a bare preposition;
   - stopword surfaces such as adverb `indi`.
4. **Review table**: resolve each row as keep / drop / change canonical with a reason, in a file such as `resources/entity/review.tsv`:
   - all of C, G1, Q1, and B1;
   - A2 rows too, unless calibration shows they can be trusted.
5. Write the result to `entity/{canticle}/` and confirm 0 hard / 0 soft violations and that `uv run pytest` passes.

Acceptance criteria:

- No seed proper noun dropped without a recorded reason.
- Non-Italian and composite canonicals: 0.
- Surfaces mapped to >1 canonical: back near the bootstrap level (only real homographs).
- Every case listed in §2.5(c) resolved.

#### Phase 5 result (done; judged by Claude, not yet spot-checked by a person)

Built by `entity.py inferno purgatorio paradiso --merge bootstrap gemma4 qwen3.8fn` (`tools/entity/merge.py`), which reads the three sets and `resources/entity/review.tsv` and writes `entity/{canticle}/`:

- **Rules** (`dante_corpus/entity.py`): `trim_span` (leading prepositions; articles too for `proper`/`demonym`), `mention_issues` (role/deictic periphrasis: one lowercase content word, or a possessive other than `nostro` + one noun; composite or lowercase canonical; span opening with a preposition), `is_non_name_group` (one-word `GROUP` name tagged adverb/verb). `validate_entities(..., morph_by_line)` reports `mention_issues` as soft (`tag`); `--check` and the LLM driver pass `morph/`.
- **Merge defaults**: seed rows kept (errors fixed in the review file); class A kept; C and single-model rows reviewed. Model rows dropped by rule: 668 role/deictic, 28 possessive role nouns, 142 common cosmological nouns not in the seed, 16 composite canonicals (plural referents). Seed rows dropped by rule: 55 (`indi` ×50, `perse` ×2, `corsi`/`Corsi`, `galli`).
- **Review file**: 1,015 decisions (566 keep, 448 drop), each with a note: C 201, Qwen-only 309, gemma4-only 450, seed-row corrections 50 (Dite ×5, `Mantoan`→Sordello, `Guasco`→Clemente V, `quel Greco`→Omero, Costanza ×5, Maestro Adamo ×2, Deï ×3, `Montone`→Ariete …), A-row corrections 5 (*Par.* 11:69 → Giulio Cesare, `Danar`, `cesare` …).
- **Forms**: `unify_canonicals` gives each entity (category + folded key + `FORM_ALIASES`) one category (majority, except god/planet and place/canticle homonyms) and one written form (most frequent, then shortest); 32 entities had several forms (`Geryon`→Gerione, `Gesù Cristo`/`Cristo`, `Dio (Elì)` …). `resolve_overlaps` dropped 8 rows overlapping a better-ranked row of the same entity.
- **Gazetteer**: Pass 2 drops `is_non_name_group` rows; an in-memory rerun of `--bootstrap` removes exactly the 55 seed false positives and adds nothing.

| | bootstrap | gemma4 | qwen3.8fn | adopted |
| :--- | ---: | ---: | ---: | ---: |
| Mentions | 2,171 | 3,856 | 3,550 | 3,011 |
| Multi-line spans | 4 | 68 | 59 | 76 |
| proper / periphrasis / demonym | 1,911 / 52 / 208 | 2,160 / 1,493 / 203 | 2,041 / 1,351 / 158 | 1,972 / 885 / 154 |
| Distinct (category, canonical) | 1,092 | 1,459 | 1,428 | 1,249 |
| Surfaces (non-periphrasis) with >1 canonical | 0 | 29 | 31 | 11 |

- `--check`: 0 hard, 0 soft. `uv run pytest`: 596 passed (after Phase 6 added `CORRECTIONS.md`).
- The 11 surfaces with >1 canonical are real homographs (`Adamo`/Maestro Adamo, `Costanza` d'Altavilla/di Svevia, `Dite` city/Lucifero, `Giuda`/Giudi, `Tommaso` …).
- §2.5(c): every listed case now has the correct referent or is removed by a scope rule (role/deictic: *Inf.* 10:110, 27:105, *Purg.* 5:44, *Par.* 32:1; not an entity: *Par.* 16:42); *Par.* 32:119 `Agusta` → Maria Vergine.
- Known residue: first-name canonicals from the seed (`Carlo`, `Pietro`, `Giovanni`, `Federico`) are not disambiguated; generic `Papa`, `Angelo` rows remain.

### Phase 6 — Adoption

- Regenerate `resources/entity/index.tsv` (`make -C entity index`).
- Update `docs/history/entity/ARCHITECTURE.md`:
  - §1 and §3 counts;
  - the statement that the committed data is built by `--bootstrap` (§3, §4 table);
  - a description of how the data was produced (two-model comparison + rules + review).
- Update other places that cite entity counts where they describe the current state (`README.md`, root `ARCHITECTURE.md`/`PLAN.md`). Leave historical records such as `docs/history/skel/HISTORY.md` unchanged.
- Create `docs/history/entity/CORRECTIONS.md` with pattern summaries (rule pass with counts; review-table decisions by pattern), in the format of `../skel/CORRECTIONS.md`.
- Remove `entity/bootstrap/`, `entity/gemma4/`, and `entity/qwen3.8fn/` after the adopted data is committed.

#### Phase 6 result (done)

- `index.tsv` regenerated (1,249 entities); [`ARCHITECTURE.md`](ARCHITECTURE.md) §1, §3 (now "How the Committed Data Was Built": seed, two LLM runs, `--merge`), §4, §5 and [`README.md`](README.md) updated; root `ARCHITECTURE.md` updated (`README.md` and `PLAN.md` at the root cite no entity counts); [`CORRECTIONS.md`](CORRECTIONS.md) created; `PREFERRED_FORMS` added so the bare `Francesco` rows read `San Francesco`.
- Adopted data committed in `58350e8`; `bootstrap/`, `gemma4/`, `qwen3.8fn/` then removed. `--merge` can no longer be rerun; `review.tsv` and `CORRECTIONS.md` keep the decisions, and `make bootstrap` replaces the adopted data with the seed.
- Open: a person's spot check of `review.tsv`; first-name canonicals from the seed (`Carlo`, `Pietro`, `Giovanni`, `Federico`) are not disambiguated.

### Post-adoption review (done)

- Claude checked the `keep` rows of `review.tsv`, the periphrases kept by default, a 10% sample of the `drop` rows, and every one-word `PERSON` canonical. The fixes are direct TSV edits (`--merge` can no longer run): 121 rows relabeled, 115 dropped; patterns and counts in [`CORRECTIONS.md`](CORRECTIONS.md) §3.
- Rule 1 extended: `is_role_noun_phrase()` in `dante_corpus/entity.py` reports `PERSON` role nouns that were capitalized or had adjectives (`Maestro`, `Lo buon maestro`, `santo padre`); `mention_issues()` and gazetteer Pass 2 use it, and the 94 rows it reported were dropped.
- Lone demonyms: `is_role_noun_phrase()` also reports a `PERSON` periphrasis that is a demonym alone (`'l Mantoan`, `Greco`, `il Guasco`); the 4 rows were dropped, with *Par.* 6:10 `Cesare` (a predicated title). `'l Cardinale` stays (antonomasia).
- Demonstrative + one word: the rule also reports `quel di Spagna`, `quel da Lucca`, `quella Rodopëa` (`quel` stands for a noun of the scene); the 14 rows were dropped and `Duera`, `Beccheria` became `GROUP`.
- Result: 2,896 mentions, 1,240 entities, `0 hard / 0 soft`; `uv run pytest`: 597 passed. Proper surfaces with more than one canonical: 30 (first names now split by person).
- Open: a person's spot check; three disputed one-name canonicals (`Carlo` *Par.* 8:72, `Giovanni` *Par.* 4:29, `Arrigo` *Inf.* 6:80).
