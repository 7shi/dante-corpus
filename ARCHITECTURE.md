# dante-corpus Architecture & Dependency Map

This document describes the **repository layout, step-by-step layer processing pipeline, build-time and serve-time convergence on `skel/`, inter-directory dependencies, and harness boundary rules** across `dante-corpus`.

For related documentation:
- **Project overview & quick start**: [`README.md`](README.md)
- **Overall design plan**: [`PLAN.md`](PLAN.md)
- **LLM harness framework guide**: [`HARNESS.md`](HARNESS.md)
- **Package CLI & API reference**: [`dante_corpus/README.md`](dante_corpus/README.md)
- **Layer-specific architecture**: [`skel/ARCHITECTURE.md`](skel/ARCHITECTURE.md), [`entity/ARCHITECTURE.md`](entity/ARCHITECTURE.md)

---

## 1. High-Level Directory Layout

The repository separates **frozen data/driver directories** from the **runtime Python package**:

- **Source & Speech Foundation**
  - [`src/`](src/README.md) — Normalized Italian text (`src/<canticle>/NN.txt`), separating guillemet speech quotes (`«»`) from ASCII apostrophe elisions (`'`).
  - [`quotes/`](quotes/README.md) — Nested speech-quote XML per canticle, derived deterministically from `src/`.
- **Runtime Package & Shared Harness**
  - [`dante_corpus/`](dante_corpus/README.md) — Model-free query package (`api.py`, `tokenizer.py`, `hashes.py`, `cli.py`, and per-layer readers `morph.py`, `case.py`, `np.py`, `dep.py`, `skel/`, `entity.py`, and the serve-time phrase bracketing `phrase.py`).
  - `dante_corpus/harness/` — Generic LLM-in-the-loop build framework (`CorpusRunner`, `LayerAdapter`, `run_unit_loop`, `llm7shi_generate`, `JsonlLog`, `RunReport`, `HarnessStatusLine`, `load_prompts`).
- **Seven Harness-Using Layer Directories**
  - Grammatical stack: [`morph/`](morph/README.md), [`case/`](case/README.md), [`np/`](np/README.md), [`dep/`](dep/README.md), [`skel/`](skel/README.md)
  - Entity stack: [`proper_noun/`](proper_noun/README.md), [`entity/`](entity/README.md)
- **Shared Build Configuration**
  - [`Makefile`](Makefile) — Top-level orchestration (`split`, `quotes`, `morph`, `np`, `dep`, `skel`, `entity`).
  - [`model.mk`](model.mk) — Default LLM model definition included by all seven layer Makefiles.

---

## 2. Data & Layer Dependency Graph

The seven harness-using directories form two parallel downstream stacks rooted in `src/`:

```mermaid
flowchart TD
    SRC["src/<br/>Normalized Italian text"]

    SRC --> QUOTES["quotes/<br/>Nested speech XML<br/>(deterministic, no harness)"]
    SRC --> MORPH["morph/<br/>Layer 2: Morphology"]
    SRC --> PN["proper_noun/<br/>Proper-noun seed"]

    MORPH --> CASE["case/<br/>Pronoun case annex"]
    MORPH -. "optional hints &amp; soft checks<br/>(required for --fix)" .-> NP["np/<br/>Layer 3: Noun phrases"]
    MORPH -. "optional POS hints<br/>&amp; soft checks" .-> DEP["dep/<br/>Layer 4: Dependencies"]

    DEP -. "--stats adjudication only<br/>(blind at build time)" .-> CASE

    MORPH --> SKEL["skel/<br/>Layer 5: Predicate-argument skeleton"]
    NP --> SKEL
    DEP --> SKEL
    CASE --> SKEL

    PN --> ENTITY["entity/<br/>Entity mention layer"]
    MORPH --> ENTITY
    DEP --> ENTITY

    ENTITY -. "serve-time join only<br/>(argument → mention)" .-> SKEL
```

### Key Independence Constraints
- **`case/` is blind to `dep/` at build time**: `case/case.py` reuses `dep.sentence_groups()` (a pure function of source punctuation) to form parse units, but never reads `dep/` TSVs during generation. `dep/` TSVs are joined only post-freeze in `--stats` for adjudication.
- **`skel/` is blind to `dep/` in LLM prompts**: During initial generation (`skel/driver_build.py`), the LLM receives `src/`, `morph/`, and `np/` only; `dep/` and `case/` are used exclusively by the deterministic derivation (`skel.derive_unit()`) and validation/canonicalization gates.
- **`skel/` and `entity/` are independent at build time**: Neither layer's build or validation reads the other. They meet only at serve time: `skel.entity_head_index()` / `skel.arg_entity()` link a stored argument to the entity mention headed at its token (and `dante-corpus text skel` shows the canonical), without storing anything.
- **`entity/` does not consume `np/`**: Its committed data was built from a deterministic seed (`--bootstrap`: `proper_noun/`, `morph/`, `dep/`, `entity/gazetteer.py`), two LLM runs, and a rule-based merge with a review table (see [`entity/ARCHITECTURE.md`](entity/ARCHITECTURE.md)).

---

## 3. Step-by-Step Layer Processing & Convergence on `skel/`

All layers share a deterministic **1-based `(line, token)` alpha-token coordinate system** and converge on Layer 5 (`skel/`) in **two distinct stages**:
1. **Build & canonicalization time**: Upstream grammatical artifacts (`morph/`, `case/`, `np/`, `dep/`) are combined, validated, and canonicalized into bare token-coordinate pairs in `skel/<canticle>/NN.tsv` (`0 hard / 0 soft` violations).
2. **Serve time (zero model calls)**: Querying `Canto.skel()` or `dante-corpus text skel` dynamically joins those coordinate pairs in memory with `morph/` (pro-drop inflection), `np/` (maximal phrase spans), `dep/` (relative-clause antecedents), and `entity/` (canonical entity names, including multi-line periphrases).

### 3.1 Foundation: Text Normalization & Coordinate System

- **`src/` — Text Splitting & Quote/Elision Separation** ([`src/split.py`](src/split.py), [`dante_corpus/tokenizer.py`](dante_corpus/tokenizer.py))
  - Splits Project Gutenberg's raw text (`src/pg1000.txt`) into 100 canto files (`src/<canticle>/NN.txt`).
  - Applies `convert_apostrophe()` (backed by `quote_cases_converted.txt`) to separate **speech delimiters** (guillemets `«»` and curly quotes) from **elisions** (`l'altra`), standardizing all elision apostrophes to ASCII `'` (`U+0027`) so downstream tokenization never confuses contractions with speech boundaries.
- **`quotes/` — Nested Speech Structure** ([`quotes/quotes.py`](quotes/quotes.py))
  - Scans normalized quote delimiters character by character to build nested `<q>` span trees (`quotes/<canticle>.xml`) with zero LLM calls, asserting balanced delimiters. Runs parallel to the grammatical stack (consumed downstream by `dante-analyze` for speaker attribution, not by `skel/`).
- **Layer 1 (`Line.tokens`) — Shared 1-Based Token Coordinates** ([`dante_corpus/tokenizer.py`](dante_corpus/tokenizer.py), [`dante_corpus/api.py`](dante_corpus/api.py))
  - Splits lines at apostrophe boundaries and filters `has_alpha()` tokens, stripping punctuation while keeping fused forms (`Nel`, `Rispuosemi`, `gliel'`) as single tokens. Computed on the fly and never stored on disk, defining the `(line, token)` address space cited by every TSV below.

### 3.2 Grammatical Stack (`morph/`, `case/`, `np/`, `dep/`)

1. **`morph/` (Layer 2 — Morphology & Lemma)** — [`morph/morph.py`](morph/morph.py), [`dante_corpus/morph.py`](dante_corpus/morph.py)
   - **Processing**: Chunks verse lines (default 3 lines per LLM call), aligns proposed Markdown tables **1:1 with Layer-1 tokens**, and freezes `lemma`, `pos`, `gender`, `number`, `person`, `tense`, `mood`, and `note` in `morph/<canticle>/NN.tsv`.
   - **Fused forms & cross-layer flags**: Fused contractions and enclitics keep a single row with `+`-decomposed `lemma` and `pos` (`Nel → in+il` / `preposition+article`; `Rispuosemi → rispondere+mi` / `verb+pronoun`). The `note` column also carries machine-readable exemption flags (`NO_NP`, `CONT_NEXT`, `RELCL_HEAD`, `AD_SENSUM`, `FOREIGN`) consumed by downstream soft checks.
   - **Role in `skel/`**: Supplies verbal predicate detection (`is_verb_pos`), finite inflection for pro-drop licensing (`D14`) and subject–verb agreement (`S4`), fused enclitic identification (`D10`), and serve-time `pro_drop_features()`.

2. **`case/` (Layer-2 Annex — Pronoun Case)** — [`case/case.py`](case/case.py), [`dante_corpus/case.py`](dante_corpus/case.py)
   - **Processing**: Mechanically selects every token whose Layer-2 `pos` contains `pronoun` (`case.scope_slots`), highlights targets with `**...**` across whole sentence units (merged up to 12 lines so governing verbs stay in context), and assigns 8 closed cases (`nominative`, `accusative`, `dative`, `genitive`, `ablative`, `locative`, `vocative`, `reflexive`) in sparse `case/<canticle>/NN.tsv` files (`+`-joined per pronoun slot on fused tokens such as `gliel' → dative+accusative`).
   - **Role in `skel/`**: Built **blind to `dep/` and `skel/`**. Deterministically recovers bound `verb+pronoun` enclitics as arguments (`D10`: `accusative → obj`, `dative → iobj`, `ablative/locative → obl`), promotes independent participant `expl` clitics (`D11`, `D12`), and excludes `case=reflexive` voice markers (`mi ritrovai`, `si volse`) from argument slots.

3. **`np/` (Layer 3 — Single-Line Noun Phrases)** — [`np/np.py`](np/np.py), [`dante_corpus/np.py`](dante_corpus/np.py)
   - **Processing**: Enumerates all single-line noun phrases (including nested phrases) as `(start, end, head, text)`. Injects Layer-2 function-word hints (`non_content_tokens`) into the prompt so function words are never chosen as `head`, and deterministically synthesizes single-token `+lemma` spans (`clitic_mentions`, e.g., `udirmi → +me`) from Layer-2 compound POS tags. Nesting forests and NP IDs are derived by span containment at serve time.
   - **Role in `skel/`**: Provides prompt context during initial LLM extraction, enforces nominal argument slot admissibility (`V2`), absorbs Layer-3 vs. Layer-4 head divergences within the same phrase (`N2`), and expands argument coordinates into `[NP text]` spans at serve time (`arg_np()`).

4. **`dep/` (Layer 4 — Multi-Line UD Dependency Trees)** — [`dep/dep.py`](dep/dep.py), [`dante_corpus/dep.py`](dante_corpus/dep.py)
   - **Processing**: Rejoins enjambed verse lines into multi-line sentence parse units (`dep.sentence_groups()`, split on `. ! ?` and sub-split on `; :` up to `MAX_UNIT_LINES = 12`). Presents authoritative numbered `Line.Token Word (POS)` lists to the LLM and records `(deprel, head_line, head_token)` (`0, 0` for `root`), gated on tree well-formedness (in-unit heads, acyclicity, root presence, UD label vocabulary) and soft grammatical checks (nominal `acl:relcl` heads, single `obj`, finite subject–verb agreement).
   - **Role in `skel/`**: Serves as the primary syntactic backbone for `skel.derive_unit()` (predicate identification, core/clausal/oblique attachment, preposition stacks, coordination chains, and control/adnominal walks) and resolves relative-clause antecedents at serve time (`antecedent()`).
   - **Serve-time phrase bracketing**: [`dante_corpus/phrase.py`](dante_corpus/phrase.py) reads nested constituents off the trees (with `morph/` only to tell verbal heads), served by `Canto.phrases()`, `Canto.bracketed()`, and `dante-corpus text phrase`; a discontinuous constituent's pieces are joined by local labels `{n}`. No artifact is stored. Its brackets check every layer below them for structural coherence without semantic judgement (§3.5).

### 3.3 Entity Stack (`proper_noun/`, `entity/`)

1. **`proper_noun/` (Literal Proper-Noun Seed)** — [`proper_noun/proper_noun.py`](proper_noun/proper_noun.py)
   - Extracts literal proper-noun surface strings line by line from `src/` alone (merged from two independent LLM runs adjudicated via [`proper_noun/review.tsv`](proper_noun/review.tsv)). Carries no token coordinates and has no runtime reader in `dante_corpus/`; used solely to seed `entity/`.

2. **`entity/` (Multi-Line Entity Mention Layer)** — [`entity/entity.py`](entity/entity.py), [`entity/gazetteer.py`](entity/gazetteer.py), [`entity/merge.py`](entity/merge.py), [`dante_corpus/entity.py`](dante_corpus/entity.py)
   - **Scope**: Token-addressed `(start_line, start_token)..(end_line, end_token)` mentions across verse boundaries covering literal `proper` names, classical/theological `periphrasis` epithets (`quel giusto figliuol d'Anchise → Enea`), and `demonym` groups across 8 categories with normalized Italian `canonical` names.
   - **Multi-stage construction**:
     1. *Deterministic `--bootstrap` seed* ([`entity/gazetteer.py`](entity/gazetteer.py), 0 LLM calls): **Pass 1** aligns `proper_noun/` strings to Layer-1 token coordinates and classifies them against 7 curated dictionaries; **Pass 2** captures lowercase/adjectival demonyms from Layer-2 `morph/` rows (filtering verb/adverb homographs); **Pass 3** walks Layer-4 `dep/` `nmod` edges from proper-noun anchors to expand cross-line relational periphrases; **Pass 4** matches fixed multi-token poetic periphrases without proper-noun anchors.
     2. *Two seeded LLM refinement passes & `--merge`*: Runs `EntityAdapter` with two distinct models to discover context-dependent epithets, then aligns spans, enforces scope and single-exit `dep/` head rules (`mention_issues()`, `mention_exits()`), unifies canonicals, and adjudicates disagreements via [`entity/review.tsv`](entity/review.tsv).
   - **Role in `skel/`**: Built completely independently of `skel/`, then dynamically linked to `skel/` arguments and antecedents at serve time (`entity_head_index()`, `arg_entity()`).

### 3.4 Convergence Point: Layer 5 (`skel/`)

Layer 5 integrates all upstream work across three phases (detailed in [`skel/ARCHITECTURE.md`](skel/ARCHITECTURE.md), [`skel/RULES.md`](skel/RULES.md), and [`skel/RULES-ja.md`](skel/RULES-ja.md)):

1. **Phase A — Blind LLM Extraction & Cross-Layer Calibration** ([`skel/driver_build.py`](skel/driver_build.py), [`skel/driver_fix.py`](skel/driver_fix.py))
   - During LLM generation and targeted 3-stage `--fix` runs (deterministic repairs → class-targeted micro-prompts → whole-unit fallback), prompts expose **`src/`, `morph/`, and `np/` only**, keeping `dep/` and `case/` hidden.
   - Comparing the LLM's predicate-argument tables against UD-derived `derive_unit()` acted as an upstream error detector across Layers 2–4 (see [`skel/HISTORY.md`](skel/HISTORY.md)) while capturing concrete within-unit pro-drop and non-finite control subjects that syntax trees alone do not encode.

2. **Phase B — Deterministic Derivation, Canonicalization & 28-Rule Gate** ([`dante_corpus/skel/derive.py`](dante_corpus/skel/derive.py), [`dante_corpus/skel/validate.py`](dante_corpus/skel/validate.py))
   - **`derive_unit()` (`D1`–`D16`)**: Combines `dep/`, `morph/`, and `case/` to select clause predicates (`D1`, `D2`), unify overt copular constructions under the copula verb with `attr` complements (`D3`, `D4`, restricting nominal predicates to verbless clauses), attach core/clausal/preposition-normalized `obl:<prep>` arguments (`D7`–`D9`, via `ItalianLanguagePack` in [`dante_corpus/skel/models.py`](dante_corpus/skel/models.py)), recover bound enclitics and non-reflexive participant clitics from `case/` (`D10`–`D12`), propagate coordinate subjects (`D13`), and assign pro-drop `subj=(0, 0)` (`D14`).
   - **`canonicalize_unit()` (`S1`–`S4`, `N1`–`N4`)**: Starts from `derive_unit()`, resolves coordinate subject agreement (`S4`), normalizes coordination, NP-head, and stacked-preposition differences (`N1`–`N4`), and grafts concrete pro-drop (`S1`), non-finite control (`S2`), and participial (`S3`) subject resolutions from existing annotations only when `validate_unit()` passes with zero violations.
   - **`validate_unit()` (`V1`–`V5`)**: Enforces coordinate bounds (`V1`), `np/`-informed argument slot admissibility (`V2`), single-role-per-token consistency (`V3`, permitting multi-role tokens solely for multi-case fused clitics under `V4`), and no overt subject on a reflexive `expl` clitic (`V5`), freezing bare `(line, token, word, role, arg_line, arg_token)` coordinate rows in `skel/<canticle>/NN.tsv`.

3. **Phase C — Serve-Time Multi-Layer Dynamic Join** ([`dante_corpus/skel/io.py`](dante_corpus/skel/io.py), [`dante_corpus/cli.py`](dante_corpus/cli.py))
   - To avoid duplicated or stale cross-layer strings on disk, `skel/*.tsv` stores token coordinates only. At query time (`Canto.skel()`, `dante-corpus text skel`), `dante_corpus` joins all upstream layers on demand with zero model calls:

| Upstream Layer(s) | Serve-Time Helper (`dante_corpus/skel/io.py`, `props.py`) | Enriched Information Added to `skel` Queries |
| :--- | :--- | :--- |
| **`morph/` + `dep/`** | `pro_drop_features()` | Person/number/gender features for `subj=(0, 0)` (`∅`) derived from the predicate or its auxiliary/copula |
| **`dep/`** | `arg_conjuncts()` | The other members of a coordinated argument (Layer-4 `conj` of the cited head; the skeleton stores the head only) |
| **`np/`** | `np_head_index()` / `arg_np()` | Maximal single-line `[NP text]` span and `np_id` headed at `(arg_line, arg_token)` |
| **`morph/` + `dep/` + `case/`** | `proposition()` | Composite tense/mood (modal), voice (`active`/`passive`/`impersonal`/`reflexive`), polarity with negator tokens, and the clause's link to its governor (relation + `mark`/`cc` markers) |
| **`dep/` (+ `np/`)** | `antecedent()` | Antecedent coordinate (and corresponding NP span) for relative-clause (`acl:relcl`) predicates |
| **`entity/` + `dep/`** | `entity_head_index()` / `arg_entity()` | `entity_id` and normalized `canonical` name (`-> <canonical>`) for arguments or antecedents heading an entity mention span |

### 3.5 Structural Coherence Check: Phrase Bracketing

Nested phrase bracketing ([`dante_corpus/phrase.py`](dante_corpus/phrase.py); `Canto.bracketed()`, `dante-corpus text phrase`) is the furthest point this corpus reaches without entering meaning, one step short of UNL/AMR. It turns the layer stack into one visible structure, with discontinuous constituents joined by local labels `{n}`. A coherent analysis gives brackets without needless nesting or splitting, so the brackets check every layer below them structurally, with no semantic judgement; the `--check` gates prove format and cross-layer consistency, which an analysis can satisfy while still being wrong.

- **Proven use**: Six labels open at once on *Purg.* 14:107 exposed chained coordination in `dep/`, and the follow-up found `dep/` errors that all `--check` gates had passed ([`dep/CORRECTIONS.md`](dep/CORRECTIONS.md) pattern 15, [`skel/CORRECTIONS.md`](skel/CORRECTIONS.md) §10). The first census round then found coordinators cut off from their conjuncts (111) or split off as constituents (120): 763 `dep/` rows re-attached as a pattern, and the coordinated subject this produced exposed a Layer-2 verb form ([`dep/CORRECTIONS.md`](dep/CORRECTIONS.md) pattern 16, [`morph/CORRECTIONS.md`](morph/CORRECTIONS.md) pattern 15). The second round took 17 of the 29 coordinators still cut off: remnants of gapped clauses became `orphan` of their conjunct ([`dep/CORRECTIONS.md`](dep/CORRECTIONS.md) pattern 17). The third made prepositions precede their nominal (pattern 18, now a soft check) and the first conjunct head its coordination (pattern 19, 104 → 3), which exposed misread clitics in Layer 2 ([`morph/CORRECTIONS.md`](morph/CORRECTIONS.md) pattern 17) and backward gapping that skel `D15` now reads. The fourth read the residue one position at a time: all 15 cut function words were mis-parses, the five filed as word order (inquits, preposed clauses) included, and so were five of the lines with overlapping gaps (pattern 21, now a soft check).
- **Reading the anomalies**: Needless depth (same-kind coordination chained) and splits that word order cannot explain (an attachment crossing a speech-quote or sentence-unit boundary, a function word cut off from its phrase) point to layer errors, to be fixed as patterns in the owning layer. Splits that hyperbaton explains (*ch'i' fui {0} … {0} giunto*) are the poem's own word order and stay. [`dep/bracket_census.py`](dep/bracket_census.py) counts them; after the fifth round, of 75,216 constituents 2,133 are split, and most of what looks deep is not an error: label depth ≥ 2 is mostly nested constituents stacking labels on one shared gap (an inquit or a vocative), or one displacement passed down to a constituent nested in the displaced one (*di quest' anime stanche* fronted out of *farne posare una*), so the census counts only gaps of their own (65 lines, hyperbaton as far as read), and the 20 splits across quote contexts are quoted speech governed by a verb of saying outside it (*cominciò … a dir*). No cut coordinator or preposition remains. A parse unit is a run of whole lines, so it can hold the tail of a quote and the narration after it; each is a root of its own, and only there may a unit have more than one.
- **Boundary**: Checking that the structure *means* the right thing is downstream work ([`PLAN.md`](PLAN.md) "Downstream Verification Loop"). The census is a report, not a gate: a convention it drives to zero becomes a soft check in the owning layer (`dep.py`'s coordinator, preposition and cut function word checks); what remains is in [`PLAN.md`](PLAN.md) "Bracket Anomaly Census".

---

## 4. Code & Harness Boundary Architecture

The runtime corpus package (`dante_corpus/`) and the LLM build framework (`dante_corpus/harness/`) are strictly decoupled, enforced by [`tests/test_harness_boundary.py`](tests/test_harness_boundary.py):

```mermaid
flowchart LR
    subgraph Drivers["Layer Build Drivers (7 directories)"]
        D_STD["morph/morph.py<br/>proper_noun/proper_noun.py<br/>case/case.py<br/>np/np.py<br/>dep/dep.py<br/>entity/entity.py<br/>skel/driver_build.py"]
        D_FIX["skel/driver_fix.py<br/>(3-stage --fix)"]
    end

    subgraph Pkg["dante_corpus/ (Runtime Package)"]
        API["api.py, tokenizer.py, hashes.py"]
        LAYERS["morph.py, case.py, np.py,<br/>dep.py, skel/, entity.py,<br/>phrase.py"]
        API --> LAYERS
    end

    subgraph Harness["dante_corpus/harness/"]
        RUNNER["CorpusRunner + LayerAdapter"]
        LOW["run_unit_loop, llm7shi_generate,<br/>JsonlLog, RunReport, HarnessStatusLine"]
        RUNNER --> LOW
    end

    EXT["llm7shi[statusline]"]

    D_STD --> RUNNER
    D_STD --> Pkg
    D_FIX --> LOW
    D_FIX --> Pkg
    LOW --> EXT
```

### Boundary Rules
1. **`dante_corpus/harness/` imports nothing else from `dante_corpus/`** — keeping the generic LLM harness reusable across all layers without layer-specific coupling.
2. **Nothing in `dante_corpus/` outside `harness/` imports `dante_corpus.harness`** — keeping `llm7shi` completely off the runtime query import path (`Canto.lines()`, `Canto.skel()`, `Canto.entities()`, CLI queries).
3. **Each driver directory owns its `PROMPT.md`** — loaded via `dante_corpus.harness.load_prompts()` with automatic SHA-256 `prompt_digest` tracking.

---

## 5. Per-Directory Dependency Matrix

| Directory | Driver(s) | Build Data Inputs | Check / Audit / Fix Data Inputs | `dante_corpus` Module Imports | Harness Usage Pattern |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`morph/`** | [`morph/morph.py`](morph/morph.py) | `src/` | `src/` | `api`, `morph`, `harness` | `CorpusRunner` + `MorphAdapter` |
| **`proper_noun/`** | [`proper_noun/proper_noun.py`](proper_noun/proper_noun.py) | `src/` | `src/` | `dante_corpus` (`api`), `harness` | `CorpusRunner` + `ProperNounAdapter` |
| **`case/`** | [`case/case.py`](case/case.py) | `src/`, `morph/` *(required)* | `--check`/`--clean`: `src/`, `morph/`<br>`--stats`: + `dep/` *(optional)* | `api`, `case`, `dep`, `morph`, `tokenizer`, `harness` | `CorpusRunner` + `CaseAdapter` |
| **`np/`** | [`np/np.py`](np/np.py) | `src/`, `morph/` *(optional)* | `--check`/`--fix-clitics`: `src/`, `morph/`<br>`--fix`: `morph/` *(required)* | `api`, `morph`, `np`, `harness` | `CorpusRunner` + `NpAdapter` |
| **`dep/`** | [`dep/dep.py`](dep/dep.py) | `src/`, `morph/` *(optional)* | `src/`, `morph/` *(optional)* | `api`, `dep`, `morph`, `tokenizer`, `harness` | `CorpusRunner` + `DepAdapter` |
| **`skel/`** | [`skel/skel.py`](skel/skel.py), [`driver_build.py`](skel/driver_build.py), [`driver_fix.py`](skel/driver_fix.py), [`driver_ui.py`](skel/driver_ui.py) | Prompt: `src/`, `morph/`, `np/`<br>Validation: + `dep/`, `case/` | `src/`, `morph/`, `np/`, `dep/`, `case/` | `api`, `case`, `dep`, `morph`, `np`, `skel`, `tokenizer`, `harness` | Build: `CorpusRunner` + `SkelAdapter`<br>`--fix`: low-level harness primitives directly |
| **`entity/`** | [`entity/entity.py`](entity/entity.py), [`gazetteer.py`](entity/gazetteer.py) | `src/`, `proper_noun/`, `morph/`, `dep/` *(required for bootstrap/seed)* | `--check`/`--stats`: `src/`, `morph/`, `entity/`<br>`--index`: `entity/` | `api`, `dep`, `entity`, `morph`, `harness` | `CorpusRunner` + `EntityAdapter` (LLM pass; committed data is the `--merge` of the seed and two LLM runs) |

### Notable Auxiliary Scripts
- [`proper_noun/aggregate.py`](proper_noun/aggregate.py): Standard-library-only aggregator (`proper_noun/<canticle>/*.tsv` → `proper_noun/proper_noun.tsv`).
- [`case/population.py`](case/population.py): Imports the `skel` driver and `dante_corpus.{api, dep, skel, tokenizer}` for pilot sampling; [`case/pilot.py`](case/pilot.py) uses `tokenizer`; [`case/report.py`](case/report.py) uses the standard library only.
- [`dep/bracket_census.py`](dep/bracket_census.py): Bracket anomaly census over the served phrase bracketing (`dante_corpus` API only), §3.5.
- [`skel/census_rules.py`](skel/census_rules.py), [`skel/generate_rules_doc.py`](skel/generate_rules_doc.py), [`skel/read.py`](skel/read.py): Offline audit, rule-census, and documentation-generation tools reading Layers 1–5 (`api`, `morph`, `case`, `np`, `dep`, `skel`).

---

## 6. Runtime Module Dependencies (`dante_corpus/`)

Inside the runtime package itself, layer modules depend downward only on `_paths`, `tokenizer`, and `morph` (for shared `Violation` / table helpers), with `skel/` aggregating all grammatical layers and `phrase.py` reading `dep.py` (plus `morph.py`):

```mermaid
flowchart BT
    PATHS["_paths.py"]
    TOK["tokenizer.py"]
    MORPH["morph.py"]
    CASE["case.py"]
    NP["np.py"]
    DEP["dep.py"]
    ENTITY["entity.py"]
    PHRASE["phrase.py"]
    SKEL["skel/"]
    API["api.py / hashes.py / cli.py"]

    MORPH --> PATHS
    MORPH --> TOK
    CASE --> PATHS
    CASE --> TOK
    CASE --> MORPH
    NP --> PATHS
    NP --> TOK
    NP --> MORPH
    DEP --> PATHS
    DEP --> TOK
    DEP --> MORPH
    ENTITY --> PATHS
    ENTITY --> TOK
    ENTITY --> MORPH
    PHRASE --> TOK
    PHRASE --> MORPH
    PHRASE --> DEP
    SKEL --> PATHS
    SKEL --> TOK
    SKEL --> MORPH
    SKEL --> CASE
    SKEL --> NP
    SKEL --> DEP
    API --> MORPH
    API --> CASE
    API --> NP
    API --> DEP
    API --> SKEL
    API --> ENTITY
    API --> PHRASE
```

---

## 7. Topological Build Order

When rebuilding layers from scratch, the data dependencies dictate four stages:

1. **Source**: `src/` (`make split`) and optionally `quotes/` (`make quotes`)
2. **Base extraction (parallel)**: `morph/` and `proper_noun/`
3. **Intermediate grammatical layers (parallel, after `morph/`)**: `case/`, `np/`, `dep/`
4. **Top-level layers (parallel)**:
   - `skel/` (after `morph/`, `case/`, `np/`, `dep/`)
   - `entity/` (after `proper_noun/`, `morph/`, `dep/`)
