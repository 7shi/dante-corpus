# skel — Layer 5 Construction & Restructuring History

This document summarizes the historical evolution of Layer 5 (`skel/`): how the initial 100-canto artifacts were built with a local LLM, how cross-layer audits calibrated Layers 2–4 and drove soft violations to zero, why the resulting 130-rule tolerance system had to be replaced, and how the December 2026 restructuring canonicalized the corpus into its current form.

> **Note**: This is a historical overview and post-mortem. For the **current implementation design**, see [`ARCHITECTURE.md`](ARCHITECTURE.md). For the **current 28-rule grammar specification**, see [`RULES.md`](../../rules/RULES.md) / [`RULES-ja.md`](../../rules/RULES-ja.md). For the **correction pattern summary**, see [`CORRECTIONS.md`](CORRECTIONS.md).

---

## 1. Trajectory Overview

| Era | Dates | Milestone | Soft Violations / Corpus State |
| :--- | :--- | :--- | :--- |
| **Phase 4a–4b** | 2026-07 | Initial 100-canto LLM generation (independent of Layer 4) and baseline monolithic `--fix` | `17,438 → 7,776 → 5,919` soft |
| **Phase 5** | 2026-07 – 08-11 | Deterministic checker rules (`C`–`AF`), `case/` annex reconciliation (Phase 5r), structural sweeps (multiple `obj`, subject agreement, speech frames) | `5,919 → 2,084` soft |
| **Phase 6** | 2026-08-12 – 08-18 | Three-stage `--fix` driver (7 rounds: `−1,157`) alternating with 19-batch full-corpus manual reads (`AG`–`EH`: `−793`) and ~200 upstream retags | `2,084 → 160` soft |
| **Phase 7** | 2026-08-18 | Refusal census, `dual_role` / outlier elimination, and 6 final manual read censuses | `160 → 0` soft (19,051 legacy tuples) |
| **Phase 8** | 2026-08-18 – 08-19 | Modular decomposition (`dante_corpus/skel/`, `skel/driver_*.py`), `@rule` registry (130 legacy rules), `ItalianLanguagePack`, `GrammarContext`, fixture decoupling | `0 hard / 0 soft` (547 tests) |
| **Canonicalization & Consolidation** | 2026-12-07 | Repository consolidation (`aba0f99`), deterministic 100-canto canonicalization & 130→28 rule overhaul (`76e3c8d`), and Entity Mention Layer integration (`06bbf36`) | `0 hard / 0 soft` (**17,840 canonical tuples**, 587 tests) |

---

## 2. Phases 4–7: Independent LLM Generation & Cross-Layer Calibration (17,438 → 0)

### 2.1 Why Layer 5 Was Initially Built Blind to Layer 4
When Layer 5 was first built (Phase 4), Layer 4 (`dep/`) had just been generated and its accuracy was still unproven. Each parse unit was therefore handed to a local LLM **without showing the Layer-4 dependency tree**, asking the model to emit a Markdown table of predicate-argument tuples. Divergences between the LLM table and `derive_unit()` (derived from Layer 4) then served as a **cross-layer error detector**.

That design succeeded in its primary diagnostic goal: across Phases 5–7, triaging Layer-5 divergences uncovered and repaired hundreds of genuine upstream errors across all 100 cantos:
- **Layer 4 (`dep/`)**: Multiple-`obj` normalization (203 predicates / 316 rows), finite subject-agreement sweep (424 rows), speech-frame promotion (99 ellipsis frames), plus >200 manual retags from the 19-batch full-corpus read series (see [`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md)).
- **Layer 2 (`morph/`), `case/`, and Layer 3 (`np/`)**: Coordinated POS/lemma fixes (77+ rows in the agreement sweep plus read-series fixes), pronoun/enclitic case reconciliation, and NP span adjustments (see [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md), [`../case/CORRECTIONS.md`](../case/CORRECTIONS.md), [`../np/CORRECTIONS.md`](../np/CORRECTIONS.md)).

### 2.2 Key Lessons from LLM Regeneration Rounds
1. **Flat Yield Ceiling of Monolithic Regeneration (Phase 5)**: Repeated whole-unit `--fix` passes against a long monolithic system prompt consistently yielded only **0.07–0.11 violations removed per LLM call**. Over 90% of calls produced zero net gain because whole-unit acceptance discarded partial fixes and prose rules buried in a long prompt were ignored.
2. **Three-Stage Targeted `--fix` (Phase 6)**: Splitting `--fix` into deterministic repairs (Stage 1) → class-targeted micro-prompts with row-level splicing (Stage 2) → whole-unit fallback (Stage 3) dramatically improved efficiency (−1,157 across 7 rounds), while preserving the independence constraint (never leaking `derive_unit`'s answer into the prompt).
3. **Hard Core & Refusal Census (Phases 6–7)**: Once the easy errors cleared, regeneration yield collapsed to **0.03–0.08 / call**, with ~42–45% of calls returning refusals (`keep`, `none`, or repeating the existing role). Treating refusals as a diagnostic list rather than wasted calls exposed the final checker gaps and upstream mis-parses, allowing 6 manual read censuses to close the last 160 soft violations to **0 hard / 0 soft**.

---

## 3. Phase 8: Modular Restructuring (2026-08-19)

With `0 hard / 0 soft` acting as a regression gate, Phase 8 decomposed the monolithic `dante_corpus/skel.py` (~4,500 lines) and `skel/skel.py` (~2,100 lines) into the modular package structure still used today:
- **`dante_corpus/skel/`**: Split into `models.py`, `derive.py`, `registry.py`, `rules.py`, `validate.py`, `repairs.py`, and `io.py`.
- **Clean abstractions**: Extracted `ItalianLanguagePack` (7 Italian constants) and `GrammarContext` (unified Layers 1–4 interface), and decoupled driver tests onto synthetic `ParseUnit` fixtures (`tests/fixtures/skel_fixtures.py`).
- **Rule Registry & Dynamic Census**: Replaced inline comment letters with `@rule` registration and `tools/skel/census_rules.py`.

However, Phase 8 preserved the **frozen legacy TSVs** and their **130 historical rules** verbatim. Once the registry made all 130 rules introspectable, the deeper structural problems of the legacy corpus became visible.

---

## 4. The December 2026 Diagnosis & Restructuring (`76e3c8d`, `06bbf36`, `aba0f99`)

### 4.1 Why Development Had Stalled Across Four Tracks
By late 2026, work in `dante-corpus` had fragmented across four disconnected tracks:
1. **Frozen Generation-1 Layers**: Validated at `0 hard / 0 soft`, yet `skel/*.tsv` served internally inconsistent predicate-argument data masked by permissive checker exceptions.
2. **Closed Reconstruction Harness (`harness/`)**: Terminated at Stage 10 after showing remaining Layer-5 reconstruction divergences came from upstream ambiguity rather than model capability (its generic engine had already been extracted into `dante_corpus/harness/`).
3. **Stalled Generation-2 Rewrite (`layers/`)**: Attempted a clean-slate rebuild of all layers from scratch, stalling halfway through *Inferno* 1 due to LLM sampling variance and scope explosion.
4. **Standalone Proper-Noun Sample (`proper_noun/`)**: 2,017 unindexed line strings disconnected from token coordinates and the package API.

### 4.2 Hidden Defects Behind Legacy `0 hard / 0 soft`
Auditing the served `Canto.skel()` output (19,051 legacy tuples) and the 130-rule registry revealed two compounding flaws:

1. **Inconsistent Representation in Legacy `skel/*.tsv`**:
   - **871 duplicate copula + complement pairs** (e.g., *Inf.* 1:4 emitted both `è` and `cosa`; *Inf.* 1:63 emitted both `parea` and `fioco`).
   - **Split copular head conventions**: 1,335 verb-headed vs. 2,827 non-verb-headed copular predicates (e.g., *Inf.* 1:67 `fui(attr=omo)` vs. *Inf.* 1:73 `Poeta` dropping `fui`).
   - **0 / 496 bound enclitic pronouns (`verb+pronoun`)** output as arguments despite `case/` annotating all 496 (e.g., *Inf.* 1:67 `Rispuosemi` omitted `iobj=[+mi]`).
   - **Arbitrary `expl` clitic split**: 147 included vs. 1,319 omitted across reflexive voice markers and true participant clitics.
   - **820 omitted clausal complements** (`ccomp` / `xcomp`).

2. **Five Structural Flaws in Legacy `RULES.md` (130 Rules)**:
   - **84 of 130 rules (65%)** were divergence-suppression tolerance patches excusing un-normalized LLM noise rather than grammar rules.
   - **43 rules** reported as `dormant (0 hits)` were simply missing `rule_active()` instrumentation (including core predicate-selection rules `1` and `2`).
   - Loop-gate rules inflated hit counts by firing before checking their condition.
   - **39 of 92 hardcoded verse quotes (42%)** in `generate_rules_doc.py` failed to match `src/<canticle>/NN.txt`.
   - Taxonomy omissions and a latent operator-precedence `AttributeError` in `_secondary_predicate_over_argument`.

### 4.3 Executed Restructuring (2026-12-07)
Re-centering on the product goal — **serving a reliable, queryable grammatical and entity corpus** — showed that discarding the calibrated 100-canto Generation-1 upstream layers (`morph/`, `case/`, `np/`, `dep/`) was unnecessary. Instead, three coordinated changes landed:

1. **Repository Cleanup (`aba0f99`)**: Retired the stalled `layers/` prototype and closed top-level `harness/` tree (retaining `dante_corpus/harness/`), and realigned [`../PLAN.md`](../../../PLAN.md) and top-level docs.
2. **Layer-5 Canonicalization & 28-Rule Overhaul (`76e3c8d`)**:
   - Implemented unified copular verb promotion (`D3`), non-verbal `xcomp → attr` folding (`D4`), complete clausal complements (`D8`), and deterministic `case/`-corroborated bound/expletive participant clitics (`D10`–`D12`) in `derive_unit()`.
   - Added `canonicalize_unit()` to combine canonical derivation with validated concrete pro-drop and control subject resolutions (`S1`–`S3`) from the existing TSVs, regenerating all 100 `skel/<canticle>/NN.tsv` files (**17,840 canonical tuples**, **0 duplicate copula+complement pairs**, **0 hard / 0 soft**). See [`CORRECTIONS.md`](CORRECTIONS.md) for the exact diff-pattern breakdown.
   - Replaced the 130-entry legacy list with **28 canonical, 100%-wired rules** (`D1`–`D16`, `S1`–`S4`, `N1`–`N4`, `V1`–`V4`) and rewrote `tools/skel/generate_rules_doc.py` to generate [`RULES.md`](../../rules/RULES.md) and [`RULES-ja.md`](../../rules/RULES-ja.md) strictly from live corpus execution with zero hardcoded quotes.
3. **Multi-Line Entity Mention Layer (`06bbf36`)**:
   - Introduced `entity/` (**2,171 verified mentions** across **1,092 canonical entities** in `resources/entity/index.tsv`, supporting cross-line periphrasis spans) and integrated `Canto.entities()` and `dante-corpus text entity` into the SDK and CLI.
