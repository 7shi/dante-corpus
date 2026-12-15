# dante-corpus Architecture & Dependency Map

This document describes the **repository layout, inter-directory data and code dependencies, and harness boundary rules** across `dante-corpus`.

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
  - [`dante_corpus/`](dante_corpus/README.md) — Model-free query package (`api.py`, `tokenizer.py`, `hashes.py`, `cli.py`, and per-layer readers `morph.py`, `case.py`, `np.py`, `dep.py`, `skel/`, `entity.py`).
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

## 3. Code & Harness Boundary Architecture

The runtime corpus package (`dante_corpus/`) and the LLM build framework (`dante_corpus/harness/`) are strictly decoupled, enforced by [`tests/test_harness_boundary.py`](tests/test_harness_boundary.py):

```mermaid
flowchart LR
    subgraph Drivers["Layer Build Drivers (7 directories)"]
        D_STD["morph/morph.py<br/>proper_noun/proper_noun.py<br/>case/case.py<br/>np/np.py<br/>dep/dep.py<br/>entity/entity.py<br/>skel/driver_build.py"]
        D_FIX["skel/driver_fix.py<br/>(3-stage --fix)"]
    end

    subgraph Pkg["dante_corpus/ (Runtime Package)"]
        API["api.py, tokenizer.py, hashes.py"]
        LAYERS["morph.py, case.py, np.py,<br/>dep.py, skel/, entity.py"]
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

## 4. Per-Directory Dependency Matrix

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
- [`skel/census_rules.py`](skel/census_rules.py), [`skel/generate_rules_doc.py`](skel/generate_rules_doc.py), [`skel/read.py`](skel/read.py): Offline audit, rule-census, and documentation-generation tools reading Layers 1–5 (`api`, `morph`, `case`, `np`, `dep`, `skel`).

---

## 5. Runtime Module Dependencies (`dante_corpus/`)

Inside the runtime package itself, layer modules depend downward only on `_paths`, `tokenizer`, and `morph` (for shared `Violation` / table helpers), with `skel/` aggregating all grammatical layers:

```mermaid
flowchart BT
    PATHS["_paths.py"]
    TOK["tokenizer.py"]
    MORPH["morph.py"]
    CASE["case.py"]
    NP["np.py"]
    DEP["dep.py"]
    ENTITY["entity.py"]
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
```

---

## 6. Topological Build Order

When rebuilding layers from scratch, the data dependencies dictate four stages:

1. **Source**: `src/` (`make split`) and optionally `quotes/` (`make quotes`)
2. **Base extraction (parallel)**: `morph/` and `proper_noun/`
3. **Intermediate grammatical layers (parallel, after `morph/`)**: `case/`, `np/`, `dep/`
4. **Top-level layers (parallel)**:
   - `skel/` (after `morph/`, `case/`, `np/`, `dep/`)
   - `entity/` (after `proper_noun/`, `morph/`, `dep/`)
