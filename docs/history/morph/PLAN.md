# morph — Layer 2 In-Place Canonicalization & Inflectional Completeness Plan

This document specifies the design and execution plan for completing the **in-place canonicalization** of Layer 2 (`morph/<canticle>/NN.tsv`), closing `pos`, `mood`, and `tense` under deterministic validation while resolving non-finite omissions and fused-token feature collisions across all 100 cantos.

**Status (2026-12-15)**: Phases 1–3 are complete (`morph --check` enforces §3 at 0 hard / 0 soft; corpus edits in [`CORRECTIONS.md`](CORRECTIONS.md) pattern 7). Phase 4.1, the `dep/` voice pass, is complete ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 10, [`CORRECTIONS.md`](CORRECTIONS.md) pattern 11). Phase 4.2, serve-time propositional attributes, is complete (`skel.proposition()`, [`../skel/ARCHITECTURE.md`](../skel/ARCHITECTURE.md) §2). The deferred relative `che`/`onde` rows were resolved afterwards ([`CORRECTIONS.md`](CORRECTIONS.md) pattern 12), and all relative `che`/`onde` now carry `pos` `relative pronoun` (pattern 13), as do relative `cui`/`quale` (pattern 14), which retired the note `relative`.

For related documents:
- **Corpus-wide architecture & roadmap**: [`../PLAN.md`](../../../PLAN.md), [`../ARCHITECTURE.md`](../../../ARCHITECTURE.md)
- **Layer-2 overview & CLI usage**: [`README.md`](README.md)
- **Historical Layer-2 manual corrections**: [`CORRECTIONS.md`](CORRECTIONS.md)
- **LLM generation prompt**: [`PROMPT.md`](PROMPT.md)

---

## 1. Architectural Decision: In-Place Refinement vs. Separate Annex

When grammatical case was added for pronouns, [`../case/`](../case/README.md) was deliberately separated into a sibling directory (`case/<canticle>/NN.tsv`) because `case` was a **new grammatical dimension** absent from `morph/*.tsv` and applied sparsely to only ~13% of corpus tokens (`13,158` pronoun rows out of `101,601` tokens).

For verbal inflection (`mood`, `tense`, `person`, `number`, `gender`) and `pos` normalization, **in-place refinement of `morph/<canticle>/NN.tsv`** is chosen over a separate annex for three reasons:

1. **Single Source of Truth (*Canonical Output First*)**: `morph/*.tsv` already defines the 9-column schema (`line  word  lemma  pos  gender  number  person  tense  mood  note`). Splitting verbal inflection into a sibling annex would leave incomplete, un-normalized `tense` and `mood` columns inside `morph/*.tsv`, forcing `Canto.morph()` consumers to reconcile two conflicting tables.
2. **Bounded Edit Radius (No Full 100k-Token Regeneration)**: Nearly all drift in existing `morph/*.tsv` rows can be normalized deterministically by script; targeted LLM or syntax-assisted completion is required only for the bounded subset of blank non-finite/fused verb tokens (~1,200–1,700 tokens out of 101,601).
3. **Clean Boundary Between Single-Token and Multi-Token Features**:
   - **Stored in `morph/*.tsv`**: Strictly single-token lexical and inflectional properties (`lemma`, `pos`, `gender`, `number`, `person`, `tense`, `mood`, `note`).
   - **Derived at serve time in `dante_corpus/`**: Closed-class enclitic pronoun features on fused tokens (from decomposed `+clitic` lemmas + `case/`), and multi-token composite tense/aspect, voice, polarity (negation), and inter-clausal connectives (from `morph/` + `dep/` + `case/` in `dante_corpus/skel/`). Zero new TSV columns or annex directories are needed.

---

## 2. Baseline Corpus Audit (Current State Across 100 Cantos)

Currently, [`dante_corpus/morph.py`](../../../dante_corpus/morph.py) enforces `CLOSED_TAGS` only on `gender` (`m.`, `f.`, `n.`), `number` (`sg.`, `pl.`), and `person` (`1`, `2`, `3`), leaving `pos`, `tense`, and `mood` unvalidated since the initial *measure-then-freeze* generation. Auditing all **101,601 tokens** (including **18,318** tokens with a `verb` POS component) exposes four classes of structural debt:

### 2.1 Unclosed `pos` Vocabulary (44 Distinct Strings)
- **Blank `pos` (`""`, 2 rows)**: *Purg.* 31:127 `lieta` (`lemma=lieto`, all other fields empty) and *Purg.* 32:21 `mutarsi` (`lemma=""`, `pos=""` — an unannotated `verb+pronoun` reflexive infinitive).
- **Whitespace formatting drift (3 rows)**: `verb + pronoun` (2 rows) and `preposition + article` (1 row) instead of `+`-joined tags without spaces.
- **Inflectional categories leaked into `pos` (31 rows)**: `participle` (25 rows) and `past participle` (6 rows) placed in `pos` instead of `verb` (or `adjective`) with `mood=participle`.
- **Granularity & synonym drift**: `number` (1) vs. `numeral` (437); `determiner` (2), `possessive adjective` (6), `demonstrative adjective` (1), and `particle` (1) vs. the standard `adjective` / `article` / `pronoun` / `adverb` tags used elsewhere in the corpus.

### 2.2 `mood` / `tense` Conflation, Spelling Drift & Blank Verbs
Across the 18,316 `+`-split `verb` tokens (18,318 including `verb + pronoun`), `mood` and `tense` appear in 46 distinct `(mood, tense)` combinations:

| Issue Pattern | Current Counts | Examples in Committed `morph/*.tsv` |
| :--- | :--- | :--- |
| **Both `mood` and `tense` completely blank** | **1,208 rows** | Apocopated infinitives (*Inf.* 1:4 `dir`, 1:8 `trattar`, 1:10 `ridir`: 821 bare + 59 with stray `sg.`); unannotated past participles (*Inf.* 3:16 `venuti`, 5:30 `combattuto`: 203 rows); fused non-finite verbs (122 rows); occasional mistags (*Purg.* 3:48 `'ndarno` tagged `andare` 3pl instead of adverb *indarno*). |
| **Non-finite categories placed in `tense` with `mood=""`** | **1,779 rows** | `mood="", tense="past participle"` (721), `mood="", tense="infinitive"` (689), `mood="", tense="gerund"` (359), `tense="infinite"` (6), `tense="past part"` (2), `tense="present participle"` (2). |
| **Non-finite `mood` with inconsistent `tense`** | **758 rows** | `mood="infinitive"` with `tense=""` (345), `"present"` (110), `"infinitive"` (4); `mood="gerund"` with `tense="present"` (152), `""` (133), `"gerund"` (2); `mood="participle"` / `"past participle"` / `"infinite"` (12). |
| **Conditional split across `mood` and `tense`** | **226 rows** | `mood="conditional", tense="present"` (116), `mood="indicative", tense="conditional"` (85), `mood="present", tense="conditional"` (10), `tense="present conditional"` / `"conditional present"` / `"conditional"` (17). |
| **Analytic/compound tense labels on single tokens** | **13 rows** | `tense="pluperfect"` (10: 6 `indicative`, 4 `subjunctive`), `tense="perfect"` (3) on single-word forms (e.g., Latinisms or synthetic forms). |
| **Redundant or impossible pairings** | **15 rows** | `mood="subjunctive", tense="imperfect subjunctive"` (4), `mood="subjunctive", tense="future"` (3) / `"remote past"` (2), `mood="indicative", tense="past participle"` (2) / `"gerund"` (1). |

### 2.3 Stray `tense` / `mood` on Non-Verbal POS (16 Rows)
- Genuine errors: noun *Purg.* 16:35 `fummo` ("smoke", `lemma=fumo`) tagged `present subjunctive`; subject pronoun `e'` (*Purg.* 21:120, *Par.* 5:21, `lemma=egli`) tagged `present indicative`.
- Participial adjectives (13 rows): `pos="adjective"` carrying `tense="past"` / `"past participle"` (12 rows, e.g., *Inf.* 19:68 `corsa`, *Purg.* 12:73 `vòlto`) or `mood="participle", tense="future"` (*Par.* 20:105 `passuri`).

### 2.4 Fused-Token Feature Collisions (`verb+pronoun*`, 502 Rows)
Because `MorphRow` has a single set of `gender`, `number`, `person` columns, fused verbs currently mix **host-verb** and **enclitic-pronoun** features:
- **Non-finite fused verbs carrying enclitic `person`/`number`**: e.g., *Inf.* 1:59 `venendomi` (`gerund`, `person=1, number=sg.`), *Inf.* 2:81 `aprirmi` (`person=1, number=sg.`), *Inf.* 3:86 `menarvi` (`person=2, number=pl.`), *Inf.* 18:43 `figurarlo` (`person=3, number=sg., gender=m.`). Over 90 non-finite fused rows carry a spurious `person` value, forcing [`dante_corpus/dep.py`](../../../dante_corpus/dep.py) (`_is_fused_non_finite`) to work around them and misleading `bool(morph.person)` finiteness checks in [`dante_corpus/skel/derive.py`](../../../dante_corpus/skel/derive.py).
- **Finite/imperative host vs. enclitic swaps**: e.g., *Inf.* 1:83 `vagliami` (*valere+mi*, 3sg present subjunctive) tagged `vagliare+mi`, `person=2, mood=imperative`.

---

## 3. Target Canonical Schema & Closed Vocabularies

The 9-column TSV layout (`line  word  lemma  pos  gender  number  person  tense  mood  note`) is preserved unchanged, with strict closed vocabularies enforced by `dante_corpus.morph.validate_line()`.

### 3.1 Closed `pos` Vocabulary
Every `pos` cell must be a `+`-joined sequence of 1 or more atomic POS tags (no spaces around `+`) drawn from the 12-tag closed set:

- **Atomic POS tags (`CLOSED_ATOMIC_POS`)**:
  `verb`, `noun`, `proper noun`, `pronoun`, `relative pronoun`, `adjective`, `article`, `preposition`, `adverb`, `conjunction`, `numeral`, `interjection`
- **Compound alignment rule**: When `pos` has $k > 1$ `+`-separated components (e.g., `preposition+article`, `verb+pronoun`, `verb+pronoun+pronoun`, `pronoun+preposition`), `lemma` must also contain $k$ `+`-separated components in reading order (unless flagged `FOREIGN`).
- **Pronoun-scope stability rule**: Existing `pronoun` / `relative pronoun` membership is preserved except where an explicit, coordinated cross-layer correction updates [`../case/`](../case/README.md) in the same commit (such as fixing blank *Purg.* 32:21 `mutarsi → mutare+si` / `verb+pronoun`).

### 3.2 Orthogonal `mood` & `tense` Vocabularies
`mood` and `tense` are strictly forbidden on tokens whose `pos` contains no `verb` component (participial adjectives either take `pos="verb", mood="participle"` when verbal or `pos="adjective"` with empty `mood`/`tense`). Every token whose `pos` contains `verb` (unless flagged `FOREIGN`) must carry a valid `(mood, tense)` pair from the closed matrix below:

| `mood` (Closed: 7 values) | Allowed `tense` Values | Required / Allowed Phi-Features (`person`, `number`, `gender`) |
| :--- | :--- | :--- |
| **`indicative`** | `present`, `imperfect`, `remote past`, `future` | `person` (`1`/`2`/`3`) & `number` (`sg.`/`pl.`) required; `gender` empty |
| **`subjunctive`** | `present`, `imperfect` | `person` (`1`/`2`/`3`) & `number` (`sg.`/`pl.`) required; `gender` empty |
| **`conditional`** | `present` | `person` (`1`/`2`/`3`) & `number` (`sg.`/`pl.`) required; `gender` empty |
| **`imperative`** | `present` | `person` (`2`, or `1`/`3` only if not subjunctive; archaic exhortative 3rd-person forms normalize consistently) & `number` (`sg.`/`pl.`) required; `gender` empty |
| **`infinitive`** | `""` *(empty)* | `person`, `number`, `gender` all empty |
| **`gerund`** | `""` *(empty)* | `person`, `number`, `gender` all empty |
| **`participle`** | `present`, `past` *(+ `future` only for Latinate forms like `passuri`)* | `person` empty; `number` (`sg.`/`pl.`) required; `gender` (`m.`/`f.`) required on `past`/`future` and empty on invariant `present` |

*(Note: Rare archaic/Latinate synthetic pluperfect forms such as `fôra` if retained as conditional/imperfect are mapped to their canonical Italian morphological class with an explanatory `note` rather than ad-hoc `tense` strings.)*

### 3.3 Fused-Token Feature Discipline & Runtime Clitic Accessor
1. **Host-head rule in `morph/*.tsv`**: On any compound token containing `verb` (`verb+pronoun`, `verb+pronoun+pronoun`, etc.), `mood`, `tense`, `person`, `number`, and `gender` record **exclusively the verbal head's inflection**:
   - Finite fused verb (*Inf.* 1:67 `Rispuosemi`, `rispondere+mi`): `person=3, number=sg., tense=remote past, mood=indicative`.
   - Non-finite fused verb (*Inf.* 1:59 `venendomi`, `venire+mi`; *Inf.* 2:81 `aprirmi`, `aprire+mi`; *Inf.* 8:53 `vederlo`, `vedere+lo`): `mood=gerund` or `infinitive`, with `tense=""`, `person=""`, `number=""`, `gender=""` (except past participles with enclitics, e.g., *vedutolo*, which keep the participle's own `gender` and `number` and `person=""`).
2. **Deterministic enclitic feature helper in `dante_corpus/morph.py`**:
   - Add `clitic_features(lemma_part: str) -> tuple[str, str, str]` (`(person, number, gender)`) mapping Italian closed-class clitic lemmas (`mi`, `ti`, `ci`, `vi`, `lo`, `la`, `li`, `le`, `gli`, `si`, `ne`, etc.) deterministically so consumers and `skel/` can inspect both the host verb's inflection and each enclitic argument's person/number/gender with zero TSV schema changes.

---

## 4. Cross-Directory Impact, Companion Refinements & Code Seams

Completing Layer-2 canonicalization and the serve-time propositional roadmap in [`../PLAN.md`](../../../PLAN.md) affects other repository directories to very different degrees. No full regeneration is required outside `morph/`, and several directories require zero edits.

### 4.1 Repository-Wide Work Map

| Directory | Nature of Work | Estimated Scope |
| :--- | :--- | :--- |
| **`morph/`** | **Primary data & checker work**: In-place `pos`/`mood`/`tense` normalization, ~1,208 blank-verb completions, and fused-verb host-feature cleanup. | Medium–Large (script pass + ~1,250 targeted token completions) |
| **[`../dep/`](../dep/README.md)** | **Targeted companion refinement (for Voice & Composite Tense)**: Disambiguate `essere` + participle between active unaccusative perfect (`aux`) and passive (`aux:pass` / `nsubj:pass`), and fix 13 `si` rows tagged `aux`. | Small–Medium (~700 targeted positions; negation & `advcl`+`mark` already clean) |
| **[`../dante_corpus/`](../../../dante_corpus/README.md)** | **Primary runtime & CLI code**: Closed-tag validation & `clitic_features()` in `morph.py`; serve-time composite tense/aspect, voice, polarity, and inter-clausal links in `skel/`, `api.py`, and `cli.py` (plus [`../skel/ARCHITECTURE.md`](../skel/ARCHITECTURE.md) and [`../skel/read.py`](../../../tools/skel/read.py)). | Medium (Python code, CLI output, unit tests) |
| **[`../skel/`](../skel/README.md)** | **Ripple TSV sync**: Re-run `canonicalize_unit()` on units where clearing spurious enclitic `person` on ~90 non-finite fused verbs changes finiteness (`D14` pro-drop `∅` vs. non-finite/`S2`), logged in [`../skel/CORRECTIONS.md`](../skel/CORRECTIONS.md). | Minimal (dozens of rows, deterministic) |
| **[`../case/`](../case/README.md)** | **Minimal scope sync**: Add/remove rows only where `pronoun` POS membership changes (e.g., +1 row for *Purg.* 32:21 `mutarsi: "" → verb+pronoun`). *(The ~247 `che`/`onde` rows tagged `conjunction` that were deferred here were resolved by a separate pass: [`CORRECTIONS.md`](CORRECTIONS.md) pattern 12, 232 `case/` rows.)* | Minimal (1–few rows) |
| **[`../np/`](../np/README.md), [`../entity/`](../entity/README.md)** | **Verification / isolated sync**: `make check` regression verification; single-row adjustments only if isolated POS fixes (*Purg.* 3:48 `'ndarno: verb → adverb`, *Purg.* 31:127 `lieta: "" → adjective`) touch NP coverage. | Minimal / near-zero |
| **`src/`, `quotes/`, `proper_noun/`** | **None**: Untouched. | Zero |

### 4.2 Companion `dep/` Bottleneck for Voice & Composite Tense
Auditing `dep/<canticle>/NN.tsv` across all 100 cantos shows that negation (`non`/`né`/`nol`: ~1,670 tokens under `advmod`/`cc`) and adverbial clauses (`advcl`: 4,195 clauses with `mark` subordinators) are already cleanly structured, **except for passive vs. active-perfect auxiliaries**:
- `dep/` currently contains **1,227 `aux` edges** (`essere` 692, `avere` 319, modal verbs `potere`/`dovere`/`solere`/`volere` 121, and **13 `si` tokens mistagged `aux` instead of `expl`**) versus **only 2 `aux:pass` edges** (and 15 `nsubj:pass`).
- Consequently, **active unaccusative compound tenses** (*Inf.* 1:13 `fui ... giunto` "had arrived", 1:20 `era durata` "had lasted") and **periphrastic passives** (*Inf.* 1:33 `era coverta` "was covered", 2:23 `fu stabilita` "was established", 2:45 `è ... offesa` "is afflicted") both carry `essere (deprel=aux) + participle`, making them indistinguishable from `dep` labels alone.
- In addition, **245 `aux`-headed past participles** (`essere + adjective` ×213 such as *Inf.* 1:13 `fui giunto`; `avere + adjective` ×32) are currently tagged `pos="adjective"` rather than `pos="verb", mood="participle", tense="past"` in `morph/`.
- **Resolved (2026-12-15)**: a `dep/` pass over the `essere` `aux` positions, coordinated with `morph/` participle POS normalization, separated unaccusative perfects (`aux`) from passives (`aux:pass`) and retagged the `si` rows from `aux` to `expl`. `dep/` now has 443 `aux:pass`, 330 `nsubj:pass`, 84 `obl:agent` and 748 `aux`; see [`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 10.

### 4.3 Downstream Code Compatibility Seams
Before and during `morph/*.tsv` migration, two downstream helpers that currently rely on legacy `morph/` quirks must be updated in lockstep:

1. **[`dante_corpus/dep.py`](../../../dante_corpus/dep.py) (`_is_fused_non_finite`, line 423)**:
   - Currently checks `"+" in row.pos and not row.tense and not row.mood` to ignore enclitic `person` values on unannotated fused infinitives/gerunds.
   - Update to check `row.mood in {"infinitive", "gerund", "participle"}` (alongside the legacy fallback during migration). Once non-finite fused rows no longer carry spurious `person` values, finiteness is cleanly `bool(row.person)` everywhere — which will also trigger the expected `skel/` `D14` pro-drop cleanup noted in §4.1.
2. **[`dante_corpus/skel/rules.py`](../../../dante_corpus/skel/rules.py) (`_accusative_and_infinitive`, lines 213 & 799)**:
   - Currently indexes `row.tense` into `morph_tense_by_position` and checks `"infinitive" in ...` (assuming `tense="infinitive"`).
   - Update line 800 to index `f"{row.mood} {row.tense}".strip()` (or `row.mood == "infinitive"`) so moving `"infinitive"` from `tense` to `mood` preserves exact rule firing counts in `tools/skel/census_rules.py`.

---

## 5. Staged Execution Plan

### Phase 1 — Checker Design & Deterministic Normalization Pass (0 LLM Calls)
1. **Update compatibility seams** in `dante_corpus/dep.py` and `dante_corpus/skel/rules.py` (§4.3) so both legacy and canonical `(mood, tense)` representations pass all existing tests.
2. **Deterministic canonicalizer script**:
   - Strip spaces around `+` in `pos` (`verb + pronoun → verb+pronoun`, `preposition + article → preposition+article`).
   - Normalize closed `pos` synonyms (`number → numeral`, `possessive adjective` / `demonstrative adjective → adjective`, `participle` / `past participle → verb` with `mood=participle, tense=past` when verbal; promote `avere (aux)`-headed past participles from `adjective` to `verb`).
   - Remap unambiguous legacy `(mood, tense)` pairs into the §3.2 matrix:
     - `("", "infinitive")`, `("infinitive", "present")`, `("infinitive", "infinitive")`, `("", "infinite")`, `("infinite", *)` → `mood="infinitive", tense=""`
     - `("", "gerund")`, `("gerund", "present")`, `("gerund", "gerund")` → `mood="gerund", tense=""`
     - `("", "past participle")`, `("", "past part")`, `("past participle", "")`, `("participle", "past")` → `mood="participle", tense="past"`
     - `("", "present participle")`, `("participle", "present")` → `mood="participle", tense="present"`
     - `("indicative", "conditional")`, `("present", "conditional")`, `("", "conditional")`, `(*, "present conditional")`, `(*, "conditional present")`, `("conditional", "conditional")` → `mood="conditional", tense="present"`
     - `("imperative", "")` → `mood="imperative", tense="present"`
     - `("subjunctive", "imperfect subjunctive")` → `mood="subjunctive", tense="imperfect"`
   - Clear stray `person`/`number`/`gender` on rows already normalized to `mood in {"infinitive", "gerund"}`, and clear stray `person` on `mood == "participle"`.
   - Clear stray `tense`/`mood` on unambiguous non-verbs (*Purg.* 16:35 `fummo`, `e'` pronouns, and true adjectival rows).

### Phase 2 — Blank Verb, Fused Verb & Cross-Layer Ripple Resolution (~1,250 Rows)
1. **Morphology + syntax assisted classification** of the remaining `1,208` blank `(mood="", tense="")` verb rows, the `2` blank-`pos` rows (*Purg.* 31:127 `lieta`, *Purg.* 32:21 `mutarsi`), and the ~35 anomalous `(mood, tense)` outliers (`pluperfect`, `perfect`, `subjunctive+future`, etc.):
   - Cross-check each token's surface ending, `lemma`, `person`/`number`/`gender`, and Layer-4 `dep` role (`aux`, `cop`, `xcomp`, `acl`, etc.):
     - Apocopated/full infinitives matching `lemma` stem (`dir`, `trattar`, `ridir`, `venirvi`, `aprirmi`) → `mood="infinitive", tense=""` (clearing spurious enclitic `person`/`number`).
     - Gender/number-inflected past participles (`venuti`, `combattuto`, `vederlo` vs. `vedutolo`) → `mood="participle", tense="past"`.
     - Genuine finite forms or non-verb mistags (*Purg.* 3:48 `'ndarno`) → targeted LLM micro-pass or verified manual adjudication.
2. **Fused finite/imperative audit**:
   - Cross-check all finite/imperative `verb+pronoun*` rows (~300 rows) against Layer-4 `dep` subjects and Italian verb endings to catch any remaining host-vs-enclitic person swaps (such as *Inf.* 1:83 `vagliami`).
3. **Propagate ripple syncs (§4.1)**:
   - Add the new pronoun-scope row(s) in `case/` (e.g., *Purg.* 32:21 `mutarsi`), re-run `canonicalize_unit()` on affected `skel/` units where non-finite fused verbs drop spurious pro-drop `subj=(0, 0)`, verify `np/` and `entity/`, and log all cross-layer edits in each directory's `CORRECTIONS.md`.

### Phase 3 — Strict Gate Activation & Prompt/Doc Sync
1. **Enforce closed sets in `dante_corpus/morph.py`**:
   - Expand `validate_line()` soft checks (`Violation(kind="tag", ...)`) to enforce `CLOSED_ATOMIC_POS`, compound `lemma`/`pos` arity match, the §3.2 `(mood, tense)` matrix, mandatory phi-features on finite verbs / participles, forbidden phi-features on infinitives / gerunds, and forbidden `mood`/`tense` on non-verbs.
   - Add `clitic_features()` runtime helper and unit tests in `tests/test_morph.py`.
2. **Update [`PROMPT.md`](PROMPT.md) and [`README.md`](README.md)**:
   - Document the closed `pos`, `mood`, and `tense` vocabularies and the host-head rule for fused tokens in `docs/history/morph/PROMPT.md` so future `--force` / `--fix` runs emit canonical rows directly.
   - Record all Layer-2 corpus edits by pattern in [`CORRECTIONS.md`](CORRECTIONS.md).
3. **Full-Repository Regression Verification**:
   - Verify `0 hard / 0 soft` across `morph`, `case`, `np`, `dep`, `skel`, and `entity` (`make -C <layer> check`), confirm `tools/skel/census_rules.py` firing invariants, and run `uv run pytest`.

### Phase 4 — Companion `dep/` Voice Pass & Serve-Time Propositional Helpers
1. **Targeted `dep/` auxiliary & voice pass (§4.2)**:
   - Retag the 13 `si` tokens from `aux` to `expl` in `dep/*.tsv`.
   - Classify the ~692 `essere (aux)` + participle constructions into active unaccusative compound tenses (`aux`, ensuring the verbal participle is `pos="verb", mood="participle", tense="past"` in `morph/`), periphrastic passives (`aux:pass`, pairing with `nsubj:pass` where appropriate), or copular adjectival states (`cop`), and sync affected `skel/` units if any `cop` promotion (`D3`) changes.
2. **Serve-time propositional & connective enrichment (`dante_corpus/skel/`, `cli.py`)**:
   - Derive composite tense/mood/aspect, grammatical voice (`active`, `passive`, `impersonal`, `reflexive`), clausal polarity (`non`/`né`), and inter-clausal links (`advcl` + `mark`, `parataxis`) on demand in `dante_corpus/skel/`, expose them in `dante-corpus text skel` and `tools/skel/read.py`, and document them in [`../skel/ARCHITECTURE.md`](../skel/ARCHITECTURE.md).
