# skel — Layer 5 Architecture & Design

> **Historical reference** — The per-layer drivers described here are
> available at `541aca1`. See the [Stage 7.6 audit](../migration/RETIREMENT.md)
> for the replacement commands and retained resources.

This document describes the **purpose, data model, processing pipeline, and module architecture** of Layer 5 (`skel/`), the canonical predicate-argument skeleton of the *Divina Commedia*.

For related documents with distinct roles:
- **Descriptive grammar specification** (all 29 rules with live corpus counts and verified verse examples): [`RULES.md`](../../rules/RULES.md) / [`RULES-ja.md`](../../rules/RULES-ja.md)
- **Construction & restructuring history** (Phases 4–8 and the 2026-12-07 canonicalization): [`HISTORY.md`](HISTORY.md)
- **LLM correction log** (manual edits, upstream retags, and canonicalization diff patterns): [`CORRECTIONS.md`](CORRECTIONS.md)
- **Quick reference & CLI usage**: [`README.md`](README.md)

---

## 1. Purpose & Design Boundaries

Layer 5 binds Layers 1–4 (`tokens`, `morph/`, `case/`, `np/`, `dep/`) into bare, token-addressed **predicate-argument propositions** (`SkelTuple`). Its primary goal is to give downstream consumers — such as translation pipelines and literary/structural analysis tools — a reliable, self-consistent syntactic skeleton with **zero model calls at query time**.

### What Layer 5 Provides
- **Token-addressed propositions**: Every predicate and argument is cited by `(line, token)` coordinates rather than surface strings or lemmas, so every slot maps unambiguously back to source text and upstream annotations.
- **Single canonical schema across all 100 cantos** (17,840 tuples; `0 hard / 0 soft` violations):
  - **Unified copular predications (`D3`, `D4`)**: Overt copula verbs head the predicate with the nominal/adjectival complement as `attr`; verbless predications head on the nominal only when no copula verb exists. Zero duplicate copula + complement pairs.
  - **Complete clausal complements (`D8`)**: Finite (`ccomp`) and non-finite (`xcomp`) complement clauses are systematically linked.
  - **Deterministic participant clitics (`D10`–`D12`)**: Bound `verb+pronoun` enclitics and non-reflexive `expl` clitics are derived from the `case/` annex (`accusative → obj`, `dative → iobj`, `ablative/locative → obl`), while `case=reflexive` voice markers are excluded from argument slots.
  - **Validated subject resolutions (`S1`–`S3`)**: Concrete referents for pro-drop subjects (`∅`) and non-finite control/adnominal subjects that cannot be derived mechanically from syntax alone are preserved when validated against grammar constraints.

### Explicit Non-Goals (Downstream Responsibilities)
- No semantic role labeling (PropBank/FrameNet frames), no lexical normalization beyond UD preposition lemmas, and no cross-scene discourse coreference chains (see [`../PLAN.md`](../../../PLAN.md)). (2026-12-29: coreference is now a [layer of its own](../../COREFERENCE.md), which `Canto.arguments()` joins to the skeleton.)

---

## 2. Data Model & Storage Contract

Layer 5 separates its **stored flat TSV format** from its **served grouped API representation**:

| Representation | Type | Purpose |
| :--- | :--- | :--- |
| **Stored row** (`skel/<canticle>/NN.tsv`) | `SkelRow(line, token, word, role, arg_line, arg_token)` | One `(predicate, argument)` pair per row. `(0, 0)` marks a pro-drop `∅` subject or an argumentless predicate (`role=""`). A `token=0` sentinel row marks a line containing no predicates. |
| **Served tuple** (`Canto.skel()`) | `SkelTuple(line, token, word, skel_id, args: tuple[SkelArg, ...])` | Grouped per predicate at serve time via `skel.tuples_canto()` with stable `<line>.<ordinal>` identifiers (mirroring Layer 3 NP IDs). |

### Role Vocabulary
The role set is closed and UD-derived (`dante_corpus/skel/models.py`):
- Core / clausal / predicative roles: `subj`, `obj`, `iobj`, `attr`, `xcomp`, `ccomp`
- Oblique roles: `obl` or `obl:<preposition_lemma>` (normalized to canonical Italian lemmas via `ItalianLanguagePack`)
- `subj` intentionally merges `nsubj`, `nsubj:pass`, `csubj`, and `csubj:pass`; passivity and clausal status are already recorded in Layer 4 (`dep/`).

### Serve-Time Derivations (Never Stored)
To avoid redundant or stale annotations in TSV files, these properties are derived on demand in `dante_corpus/skel/io.py` and `props.py`:
- **`antecedent()`**: Resolves a relative-pronoun argument (e.g., `che`) to its antecedent NP span in Layer 3 / Layer 4.
- **`pro_drop_features()`**: Derives person/number features for a `subj=(0, 0)` slot from the predicate's (or its auxiliary/copula's) Layer-2 morphology.
- **`arg_conjuncts()`**: The other members of a coordinated argument. The skeleton cites a coordination by its head only, as `derive` does (rule `N1`, [`CORRECTIONS.md`](CORRECTIONS.md) §28); the members are Layer 4's `conj` dependents of the head, walked transitively, without a verb conjunct of a nominal head (rule CD).
- **`arg_entity()`**: Links an argument to the [`entity/`](../entity/README.md) mention headed at its token, via `entity_head_index()`. A mention's head is a span token that Layer 4 attaches outside the span (modifier relations such as `det`/`amod` are skipped unless nothing else leaves the span); nested mentions sharing a head resolve to the widest (`Nuovo Iasón` → Clemente V, not `Iasón`). Combined with `antecedent()`, a relative clause reaches the referent of its antecedent (*Inf.* 3:60 `fece` → `colui` → Celestino V). Pro-drop `∅` subjects are not resolved (coreference is a non-goal). Since 2026-12-29 `Canto.arguments()` resolves them.
- **`proposition()`** (`props.py`): The predicate's propositional attributes, read off the clause in Layers 2 and 4 and `case/`:
  - **Composite tense & mood**: the finite carrier of the verbal chain (`aux`, `aux:pass`, `cop` children plus the lexical head); an `avere`/`essere` `aux` with a past participle makes it perfect (*era venuto* pluperfect, *fui giunto* past anterior, *è stato vero* present perfect). A modal `aux` (`potere`, `dovere`, `volere`, `solere`) is named.
  - **Voice**: `passive` (`aux:pass`, `expl:pass`), `impersonal` (`expl:impers`, or a `si` Layer 2 notes `impersonal`), `reflexive` (a clitic or fused enclitic `case/` reads `reflexive`), else `active`; empty for a verbless predicate.
  - **Polarity**: `negative` when the clause carries `non` (also fused, *nol*), `né` as `cc`/`advmod`, or a negative quantifier argument or its determiner (*nessun*, *nulla*); the negator tokens are listed. *mai* alone is not a negator.
  - **Clause link**: the lexical head's Layer-4 relation (`advcl`, `parataxis`, `ccomp`, `xcomp`, `conj`, `acl:relcl`, ...), its governor, and its `mark` tokens (`cc` for `conj`). No discourse label is inferred beyond the marker itself.

---

## 3. Pipeline & Cross-Layer Integration

Layer 5 treats Layers 1–4 and the `case/` annex as authoritative upstream inputs.

```mermaid
flowchart LR
    M["Layer 2: morph/<br/>POS, lemma, inflection"] --> D["derive_unit()<br/>Deterministic UD + case derivation"]
    C["Annex: case/<br/>Pronoun &amp; enclitic case"] --> D
    P["Layer 4: dep/<br/>UD dependency trees"] --> D
    D --> CAN["canonicalize_unit()<br/>Merge canonical structure +<br/>validated S1–S3 subjects"]
    OLD["Existing skel/*.tsv<br/>(S1–S3 subject resolutions)"] --> CAN
    N["Layer 3: np/<br/>NP spans &amp; heads"] --> V["validate_unit()<br/>Hard &amp; Soft gates (V1–V5)"]
    CAN --> V
    V --> TSV["Frozen skel/&lt;canticle&gt;/NN.tsv<br/>(100 cantos, 0 hard / 0 soft)"]
    TSV --> API["Canto.skel() /<br/>dante-corpus text skel"]
```

### How Each Upstream Layer Is Used
1. **Layer 2 (`morph/`)**: Identifies verbal predicates (`is_verb_pos`), finite morphology for pro-drop licensing (`D14`) and subject-agreement checks (`S4`), and fused `verb+pronoun` tokens (`D10`).
2. **Pronoun Case Annex (`case/`)**: Supplies grammatical case for bound enclitics (`D10`, `V4`) and disambiguates separate `expl` clitics between reflexive voice markers (excluded) and independent participants (`D11`, `D12`).
3. **Layer 4 (`dep/`)**: Supplies parse-unit boundaries (`dep.sentence_groups`), predicate head selection (`D1`–`D6`), core/clausal/oblique attachment (`D7`–`D9`), preposition stacks (`N3`), coordination chains (`D13`, `N1`), and control/adnominal walks (`S2`, `S3`).
4. **Layer 3 (`np/`)**: Validates nominal argument admissibility (`V2`) and resolves Layer-3 vs. Layer-4 head-token differences within the same noun phrase (`N2`).

### Canonicalization vs. Validation
- **`derive_unit()`** computes the purely deterministic skeleton from `dep/`, `morph/`, and `case/`.
- **`canonicalize_unit()`** starts from `derive_unit()`, resolves agreement-clashing coordinate subjects (`S4`), and grafts validated concrete subjects from existing annotations onto pro-drop (`S1`) or non-finite (`S2`, `S3`) slots — accepting a graft only if `validate_unit()` returns zero violations.
- **`validate_unit()`** is the offline regression gate (`0 hard / 0 soft`) checking structural bounds (`V1`), slot admissibility (`V2`), single-role self-consistency (`V3`, `V4`), and alignment with `derive_unit()` modulo licensed subject resolutions (`S1`–`S4`) and normalizations (`N1`–`N4`).

---

## 4. Module Architecture

The implementation is split into a pure, model-free core library (`dante_corpus/skel/`) and build/audit/documentation CLI scripts (`skel/`).

### Core Library (`dante_corpus/skel/`)

| Module | Responsibility |
| :--- | :--- |
| `__init__.py` | Public API re-exports (`SkelRow`, `SkelTuple`, `SkelArg`, `derive_unit`, `canonicalize_unit`, `validate_unit`, `tuples_canto`, `antecedent`, `pro_drop_features`, `arg_conjuncts`, `proposition`, `arg_np`, `arg_entity`, `RULES`). |
| `models.py` | Frozen dataclasses (`SkelRow`, `SkelArg`, `SkelTuple`, `Repair`), closed role constants, `LanguagePack` / `ItalianLanguagePack`, and `GrammarContext`. |
| `derive.py` | Deterministic derivation (`derive_unit`), 100-canto canonicalization (`canonicalize_unit`), control/adnominal subject candidate search, and coordination/NP-head normalization helpers. |
| `registry.py` | Declarative `Rule` / `RuleRegistry` (`RULES`) registering all 29 active rules (`D1`–`D16`, `S1`–`S4`, `N1`–`N4`, `V1`–`V5`) with runtime firing-site tracking and toggle support for census runs. |
| `rules.py` | Divergence evaluation and subject-authority logic (`_apply_subj_authority`, whose subject acceptances all require agreement with the verb since [`CORRECTIONS.md`](CORRECTIONS.md) §29, and normalization passes; since [`CORRECTIONS.md`](CORRECTIONS.md) §27 the only unregistered divergence exemption is the unstored argumentless predicate) wired directly to `RULES`. |
| `validate.py` | Entry point `validate_unit()` orchestrating Hard structural checks (`V1`), Soft admissibility/consistency gates (`V2`–`V4`), and derivation comparison. |
| `repairs.py` | Deterministic zero-model repair proposals (`_find_repairs`: Tier A mechanical label fixes, Tier B agreement-gated repairs). |
| `io.py` | TSV I/O (`load_skel`, `write_skel`), parse-unit chunk resolution, and serve-time helpers (`tuples_canto`, `antecedent`, `pro_drop_features`, `arg_conjuncts`, `arg_np`, `entity_head_index`, `arg_entity`). |
| `props.py` | Serve-time propositional attributes (`proposition` → `Proposition`: composite tense/mood, voice, polarity, clause link). |

### Key Internal Abstractions
- **`GrammarContext`** (`models.py`): Encapsulates multi-layer lookups (`dep_at()`, `morph_at()`, `head_of()`, `deprel_of()`, `is_verb()`, `is_pronoun()`, `case_slot()`) so derivation and validation functions do not pass raw index dictionaries around.
- **`LanguagePack` / `ItalianLanguagePack`** (`models.py`): Isolates all 7 Italian-specific surface constants (`prep_lemma_norm`, `rel_pronoun_words`, `relative_pronouns`, `relativizers`, `comparative_particles`, `comparative_lemmas`, `locative_relative_lemmas`) from generic UD graph logic.
- **`RuleRegistry` (`RULES`)** (`registry.py`): Every rule in the specification is wired into live execution via `RULES.is_enabled(id)` and `RULES.record_hit(id, site)`. Zero unwired or dormant rules are permitted (enforced by `tests/test_skel_canonical.py`).

### CLI, Audit & Documentation Scripts (`skel/`)

| Script | Responsibility |
| :--- | :--- |
| `skel.py` | Main CLI entry point supporting `--check`, `--stats`, `--repair`, `--fix`, and build modes across canticle/canto specs. |
| `driver_build.py` | Build driver: `SkelAdapter` on `dante_corpus.harness.CorpusRunner` (initial table generation and whole-unit regeneration). |
| `driver_fix.py` | Three-stage `--fix` driver (deterministic repairs → class-targeted micro-prompts → whole-unit fallback) with field-note logging, built on the harness primitives (`run_unit_loop`, `JsonlLog`, `HarnessStatusLine`, `RunReport`). |
| `driver_ui.py` | Helpers shared by `skel.py` and both drivers: upstream-layer row accessors, violation classification, deterministic repair application, field-note and rejection logging, and the `--stats` / `--fix` summary tables (the progress display is the harness's). |
| `read.py` | Five-layer diagnostic inspector: prints a parse unit with `morph/`, `case/`, `np/`, `dep/`, stored `skel/` rows (with their `proposition()` attributes), and `derive_unit()` output side by side. |
| `census_rules.py` | Runs an in-memory 100-canto rule census (toggle-off removal impact and live firing sites) using a unit-scoped `CachedCorpus`. |
| `generate_rules_doc.py` | Regenerates [`RULES.md`](../../rules/RULES.md) and [`RULES-ja.md`](../../rules/RULES-ja.md) directly from live corpus census results and verbatim source lines — zero hardcoded verse citations. |

---

## 5. Verification & Portability Seams

### Automated Regression Gates
- **Full-corpus check**: `make -C skel check` validates all 100 cantos offline (`0 hard / 0 soft`).
- **Unit & canonical integrity tests (`tests/`)**:
  - `tests/fixtures/skel_fixtures.py`: Synthetic, frozen `ParseUnit` fixtures decoupling driver tests from live canto TSVs.
  - `tests/test_skel.py` & `tests/test_skel_fix.py`: Unit tests for derivation, `LanguagePack`, `GrammarContext`, normalization, and driver contracts.
  - `tests/test_skel_canonical.py`: Enforces 0 unwired registry rules, 0 duplicate copula + nominal pairs, 100% verbatim source-text fidelity for every citation in `RULES.md` and `RULES-ja.md`, and 0 violations across all 100 cantos.

### Portability Seams for Other Languages / Corpora
Because UD graph algorithms are decoupled from Italian surface constants (`ItalianLanguagePack`) and multi-layer storage (`GrammarContext`), adapting Layer 5 to another UD-annotated corpus requires:
1. Implementing a target `LanguagePack` (preposition normalization, relativizers, comparative markers).
2. Adjusting typological policies where needed:
   - **Pro-drop licensing (`D14`, `S1`)**: Languages without pro-drop (e.g., English, French) disallow `subj=(0, 0)` on finite clauses.
   - **Morphological vs. prepositional case (`D9`, `D10`)**: Inflected languages (e.g., Classical Latin) encode oblique/core arguments directly in morphology rather than `obl:<prep>` stacks and Romance clitic clusters.
   - **Reflexive / pronominal voice (`D11`)**: Distinguishing voice markers from true participant arguments depends on the target language's pronominal/case annotation conventions.
