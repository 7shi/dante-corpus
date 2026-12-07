# Work Report: Corpus Consolidation, Layer 5 Canonicalization & Entity Layer Integration

**Date**: 2026-12-07  
**Scope**: Repository consolidation, Layer 5 (`skel/`) corpus canonicalization, `skel/RULES.md` & `skel/RULES-ja.md` specification overhaul, and introduction of the multi-line Entity Mention Layer (`entity/`).

---

## 1. Executive Summary & Project Realignment

Development in `dante-corpus` had stalled across four disconnected tracks:
1. **Frozen Generation-1 Layers (`morph/`, `case/`, `np/`, `dep/`, `skel/`)**: Verified at `0 hard / 0 soft` violations across all 100 cantos, yet serving internally inconsistent predicate-argument data in `skel/*.tsv`.
2. **Closed Reconstruction Harness (`harness/`)**: Terminated at Stage 10 after showing that remaining Layer-5 reconstruction divergences stemmed from upstream ambiguity rather than model capability; its generic execution engine had already been extracted into `dante_corpus/harness/`.
3. **Stalled Generation-2 Rewrite (`layers/`)**: Attempted a clean-slate rebuild of all layers starting from renumbered tokens and merged split/POS passes, stalling halfway through *Inferno* Canto 1 due to LLM sampling variance and scope explosion.
4. **Standalone Proper-Noun Sample (`proper_noun/`)**: Extracted 2,017 literal proper-noun occurrences across all 100 cantos as unindexed line strings, disconnected from token coordinates and the `dante_corpus` package API.

Re-evaluating the project from its primary product goal — **serving a reliable, queryable grammatical and entity corpus for downstream translation and literary interpretation** — established that discarding the 100-canto Generation-1 annotations was unnecessary and counterproductive. Instead, the existing 100-canto assets contained all required linguistic signals once **deterministically canonicalized** and paired with a **token-addressed, multi-line Entity Mention Layer**.

---

## 2. Diagnostic Findings

### 2.1 Why `0 hard / 0 soft` Masked Representation Defects in `skel/*.tsv`

Inspection of the served `Canto.skel()` tuples across all 100 cantos (19,051 legacy tuples) revealed that historical checker rules had been written as **permissive tolerance patches** excusing differences between raw LLM tables and `derive_unit`, freezing structural inconsistencies into the served corpus:

| Defect Class in Legacy `skel/*.tsv` | Legacy Corpus Measurement | Concrete Example (*Inferno* 1) |
| :--- | :---: | :--- |
| **Duplicate copula + complement predicates** | **871 duplicate pairs** | `1:4 è cosa dura` emitted both `(4.3) è` and `(4.4) cosa`; `1:63 parea fioco` emitted both `parea` and `fioco` |
| **Split copular head conventions** | **1,335** verb-headed vs. **2,827** non-verb-headed | `1:67 omo già fui` headed on `fui(attr=omo)`, whereas 6 lines later `1:73 Poeta fui` headed on `Poeta` and dropped `fui` |
| **Omitted bound enclitic pronouns (`verb+pronoun`)** | **0 / 496** output as arguments (`case/` held **496 / 496**) | `1:67 Rispuosemi` omitted indirect object `+mi` (`iobj`) despite `case/` annotating `dative` and `np/` holding `[+mi]` |
| **Inconsistent `expl` clitic handling** | **147** included vs. **1,319** omitted | Arbitrary 10% / 90% split across reflexive voice markers (*mi ritrovai*) and true participant clitics (*sen*, dative *mi*) |
| **Dropped clausal complements (`ccomp` / `xcomp`)** | **820** omitted complements | `1:4 dir` lost `ccomp -> era`; `1:67 Rispuosemi` lost speech complement `ccomp -> fui` |

### 2.2 Five Structural Flaws in Legacy `skel/RULES.md`

Auditing legacy [`RULES.md`](RULES.md) and [`generate_rules_doc.py`](generate_rules_doc.py) against `dante_corpus/skel/` uncovered five critical issues:
1. **Conflation of Grammar Specification with Tolerance Hacks**: Of 130 registered entries (`1`, `2`, `A`–`EI`), only 12 were `derivation` rules; **84 rules (65%)** were divergence-suppression patches (`extra_arg`, `missing_arg`, `role_mismatch`, `extra_tuple`, `missing_tuple`) excusing un-normalized TSV noise.
2. **Unwired Rules Misreported as "Dormant"**: All **43 rules** labeled `dormant (0 hits | 0 violations)` simply lacked `rule_active(...)` calls in source code — including foundational Rules `1` (`clause_head_predicate`) and `2` (`verb_with_dependent_predicate`), which executed on every unit while reporting `0 hits`.
3. **Inflated Loop-Gate Hit Counts**: Normalization and structural rules (`C`, `D`, `AI`, `AQ`, `BJ`, `BV`, `EI`, `BZ`, `EG`) invoked `rule_active()` unconditionally before checking whether their condition applied, reporting total predicate tuples (`18,323`) or total parse units (`3,477`) instead of actual firing counts.
4. **Unverified & Hallucinated Corpus Citations**: Checking the 92 hardcoded quotes in `RULE_DETAILS` against `src/<canticle>/NN.txt` showed **39 citations (42%)** did not match the cited line or invented non-existent text (e.g., citing `*Inferno* 1:4 puote aver vita` or `*Inferno* 1:102 porta di giunchi`).
5. **Taxonomy Gaps & Latent Code Bug**: Three registered rules (`AM`, `BY`, `CI`) were omitted from `TAXONOMY` (`Branch: -`), Rule `BZ`'s prose description contradicted its implementation, and census execution uncovered an operator-precedence `AttributeError` (`and` vs. `or` on `None` when `a == (0, 0)`) in `_secondary_predicate_over_argument` (`dante_corpus/skel/rules.py`).

---

## 3. Executed Restructuring

### 3.1 Phase 0: Repository Cleanup & Plan Alignment

- Removed the stalled `layers/` prototype directory and the closed top-level `harness/` experiment tree (retaining the self-contained generic library `dante_corpus/harness/` and its boundary/apparatus tests in `tests/`).
- Rewrote [`../PLAN.md`](../PLAN.md) and updated [`../README.md`](../README.md), [`../ARCHITECTURE.md`](../ARCHITECTURE.md), and [`../dante_corpus/README.md`](../dante_corpus/README.md) around the two production deliverables: the canonical grammatical stack and the entity mention layer.

### 3.2 Phase 1: Layer 5 Canonicalization & 28-Rule Specification

#### Canonical Skeleton Engine & 100-Canto Normalization
- Implemented unified copular verb promotion (`D3`) and bare non-verbal `xcomp -> attr` normalization (`D4`) in `dante_corpus/skel/derive.py`, updating `antecedent()` and `pro_drop_features()` in `dante_corpus/skel/io.py` to read seamlessly across promoted copulas.
- Implemented deterministic participant-clitic derivation from the `case/` annex for both fused `verb+pronoun` enclitics (`D10`: `accusative -> obj`, `dative -> iobj`, `ablative/locative -> obl`, e.g., `Rispuosemi -> iobj=[+mi]`, `porsila -> iobj + obj`) and separate `expl` participant clitics (`D11`), while uniformly excluding `case=reflexive` voice markers from argument slots.
- Added `skel.canonicalize_unit()` to combine canonical `derive_unit` structure with validated concrete pro-drop and control subject resolutions from existing annotations, and regenerated all 100 `skel/<canticle>/NN.tsv` artifacts (**17,840 canonical tuples**, **0 duplicate copula+complement pairs**, **0 hard / 0 soft violations**).
- Fixed the operator-precedence bug in `dante_corpus/skel/rules.py` and unit-scoped `CachedCorpus` in [`census_rules.py`](census_rules.py), cutting full 100-canto rule census runtime to under 60 seconds.

#### Before vs. After (*Inferno* 1:67–78)

```text
# BEFORE (legacy skel/inferno/01.tsv)             # AFTER (canonicalized skel/inferno/01.tsv)
67: Rispuosemi: «Non omo, omo già fui,            67: Rispuosemi: «Non omo, omo già fui,
    (67.1) Rispuosemi                                 (67.1) Rispuosemi
        subj     ∅ (3 sg.)                                subj     ∅ (3 sg.)
    (67.2) omo                                            iobj     [+mi] (67.1)
        subj     ∅                                        ccomp    67.6
    (67.3) fui                                        (67.2) fui
        subj     ∅ (1 sg.)                                subj     ∅ (1 sg.)
        attr     [omo] (67.3)                             attr     [omo] (67.3)
69: mantoani per patrïa ambedui.                  69: mantoani per patrïa ambedui.
    (69.1) mantoani                                   (no bogus self-referential predicate)
        subj     [mantoani per patrïa ambedui]
73: Poeta fui, e cantai di quel giusto            73: Poeta fui, e cantai di quel giusto
    (73.1) Poeta                                      (73.1) fui
        subj     ∅ (1 sg.)                                subj     ∅ (1 sg.)
                                                          attr     [Poeta] (73.1)
78: ch'è principio e cagion di tutta gioia?».     78: ch'è principio e cagion di tutta gioia?».
    (78.1) principio                                  (78.1) è (antecedent [il dilettoso monte] (77.1))
        subj     78.1                                     subj     78.1
    (78.2) cagion                                         attr     [principio e cagion di tutta gioia] (78.1)
        subj     78.1
```

#### Bilingual Live-Generated Rule Specifications ([`RULES.md`](RULES.md) & [`RULES-ja.md`](RULES-ja.md))
- Replaced the 130-entry legacy list in `dante_corpus/skel/registry.py` with **28 canonical, 100%-wired rules** organized into three parts:
  - **Part 1 — Canonical Skeleton Schema & Derivation (`D1`–`D16`)**: Predicate head selection, copular verb promotion (`D3`, 973 firings), secondary `xcomp` filtering (`D4`, 511 firings), core/clausal/oblique derivation (`D7`–`D9`), fused enclitic & `expl` participant clitics (`D10` 377 firings, `D11` 58 firings, `D12` 2 firings), coordinate subject inheritance (`D13`, 1,134 firings), pro-drop `∅` (`D14`, 4,196 firings), and gapped remnants (`D15`–`D16`).
  - **Part 2 — Subject Resolution & Cross-Layer Normalization (`S1`–`S4`, `N1`–`N4`)**: Pro-drop concrete referent licensing (`S1`, 507 firings), non-finite control (`S2`, 566 firings), adnominal participles (`S3`, 155 firings), agreement-clash overrides (`S4`, 100 firings), coordination collapse (`N1`, 369 firings), NP-head equivalence (`N2`, 4 firings), multi-word `fixed` preposition stacks (`N3`, 156 firings), and preposition lemma canonicalization (`N4`, 1,419 firings).
  - **Part 3 — Structural Integrity & Admissibility Gates (`V1`–`V4`)**: Token/clausal bounds (`V1`, 17,840 tuples), nominal/adverbial slot admissibility (`V2`, 29,055 arguments), single-role self-consistency (`V3`, 33,977 pairs), and multi-slot fused clitic licensing (`V4`, 3 firings: *porsila*, *fermalvi*, etc.).
- Rewrote [`generate_rules_doc.py`](generate_rules_doc.py) to extract every firing count, removal impact, verse quote, morphological breakdown, and served skeleton tuple directly from live corpus execution, generating both [`RULES.md`](RULES.md) and [`RULES-ja.md`](RULES-ja.md) without a single hardcoded quote.

### 3.3 Phase 2: Multi-Line Entity Mention Layer (`entity/`) & API/CLI Integration

- Created `dante_corpus/entity.py`, `entity/gazetteer.py`, `entity/entity.py`, `entity/Makefile`, and [`../entity/README.md`](../entity/README.md).
- Designed `EntityMention` with cross-line token coordinates `(start_line, start_token) .. (end_line, end_token)` to represent enjambed Dantean periphrases alongside literal proper nouns and demonyms:
  - **2,171 verified mentions** across all 100 cantos (`0 hard / 0 soft` violations), indexing **1,092 distinct canonical entities** in `entity/index.tsv`.
  - Breakdown by `mention_type`: `proper` (1,911), `demonym` (208), `periphrasis` (52, including multi-line spans such as *Inferno* 1:73.6–74.3 `quel giusto figliuol d'Anchise` → `Enea`, *Purgatorio* 20:97.6–98.4 `quell' unica sposa de lo Spirito Santo` → `Maria Vergine`, *Paradiso* 11:89.3–6 `fi' di Pietro Bernardone` → `San Francesco d'Assisi`, and *Paradiso* 20:38.2–7 `il cantor de lo Spirito Santo` → `Davide`).
  - Breakdown by closed `category`: `PERSON` (828), `PLACE` (547), `DEITY` (349), `GROUP` (265), `CREATURE` (91), `ASTRONOMY` (54), `WORK` (35), `OTHER` (2).
  - Includes a unit-level `llm7shi` extraction/refinement mode (`uv run entity/entity.py ... -m MODEL`) gated by `entity.validate_entities` for future periphrasis expansion.
- Integrated the layer across `dante_corpus`:
  - **Python SDK**: `EntityMention`, `Canto.entities()`, and `"entity"` SHA-256 content hashes in `Canto.hashes()`.
  - **CLI**: `dante-corpus text entity <canticle> <reference> [--format text|json]`.

---

## 4. Verification Summary

All corpus layers and automated regression tests pass cleanly offline:

- **Layer Check Gates (All 100 Cantos)**:
  - `morph/morph.py --check`: **0 hard, 0 soft**
  - `case/case.py --check`: **0 hard**
  - `np/np.py --check`: **0 hard, 0 soft**
  - `dep/dep.py --check`: **0 hard, 0 soft**
  - `skel/skel.py --check`: **0 hard, 0 soft**
  - `entity/entity.py --check`: **0 hard, 0 soft**
- **Test Suite (`uv run --no-sync pytest`)**: **587 passed**
  - Added `tests/test_skel_canonical.py` enforcing 0 unwired registry rules, 100% verbatim source-text fidelity for every verse citation in `skel/RULES.md` and `skel/RULES-ja.md`, 0 duplicate copula+nominal pairs, and 0 violations across all 100 cantos.
  - Added `tests/test_entity.py` covering single- and multi-line span extraction, validator error detection, round-trip I/O, `Canto.entities()`, `dante-corpus text entity` CLI output, and 100-canto zero-violation integrity.
  - Updated `tests/test_docs_links.py` to sweep `skel/RULES.md`, `skel/RULES-ja.md`, and `entity/README.md`; all relative Markdown links across the repository resolve with 0 broken targets.
