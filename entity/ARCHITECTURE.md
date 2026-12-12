# entity — Entity Mention Layer Architecture & Design

This document describes the **purpose, data model, deterministic bootstrap pipeline, optional LLM refinement path, and module architecture** of the Entity Mention Layer (`entity/`).

For related documents:
- **Quick reference, schema, and CLI usage**: [`README.md`](README.md)
- **LLM prompt specification**: [`PROMPT.md`](PROMPT.md)
- **Proper-noun extraction seed**: [`../proper_noun/README.md`](../proper_noun/README.md)
- **Repository-wide architecture & dependencies**: [`../ARCHITECTURE.md`](../ARCHITECTURE.md)
- **Harness framework guide**: [`../HARNESS.md`](../HARNESS.md)

---

## 1. Purpose & Design Boundaries

The Entity Mention Layer captures token-addressed, multi-line capable entity mentions across all 100 cantos of Dante's *Divina Commedia* (**2,171 verified mentions** across **1,092 distinct canonical entities**, `0 hard / 0 soft` violations), served with **zero model calls at query time**.

### Why `entity/` Exists Alongside `proper_noun/` and `np/`
- **`proper_noun/`** is a standalone, line-by-line LLM extraction of literal proper nouns. It stores raw surface strings without token coordinates, excludes periphrases/epithets, and has no runtime reader in `dante_corpus/`.
- **`np/`** (Layer 3) enumerates single-line noun phrases only and is over-inclusive for entity resolution.
- **`entity/`** upgrades `proper_noun/` into a first-class corpus layer integrated into the SDK (`Canto.entities()`) and CLI (`dante-corpus text entity`), adding:
  - 1-based `(start_line, start_token)` to `(end_line, end_token)` coordinates spanning single or multiple verse lines,
  - Closed `mention_type` (`proper`, `periphrasis`, `demonym`) and `category` (`PERSON`, `DEITY`, `CREATURE`, `PLACE`, `GROUP`, `ASTRONOMY`, `WORK`, `OTHER`) vocabularies,
  - Normalized Italian `canonical` names and a corpus-wide concordance (`entity/index.tsv`).

### Explicit Non-Goals
- `entity/` does **not** perform general noun-phrase linking (`np/` is not consumed) or open-ended discourse coreference resolution (e.g., linking bare pronouns `io`/`tu`/`lui` or pro-drop subjects across scenes). Those remain downstream responsibilities (see [`../PLAN.md`](../PLAN.md)).
- `entity/` is independent of Layer 5 (`skel/`): neither layer imports or reads the other.

---

## 2. Data Model & Storage Contract

| Artifact / Type | Location | Role |
| :--- | :--- | :--- |
| **Per-canto TSV** | `entity/<canticle>/NN.tsv` | Frozen 8-column TSV: `start_line`, `start_token`, `end_line`, `end_token`, `text`, `mention_type`, `category`, `canonical`. A processed sentence unit with no mentions is stored as one sentinel row `L 0 L 0` (empty text and tags, `L` = the unit's first line); `load_entities()` skips it. |
| **Canonical concordance** | `entity/index.tsv` | Corpus-wide index grouped by `(canonical, category)` with occurrence counts, mention types, surface variants, and `c:canto:line.tok` locations. |
| **Runtime dataclass** | `dante_corpus.entity.EntityMention` | Frozen dataclass carrying span coordinates, verbatim `text`, `mention_type`, `category`, `canonical`, and serve-time `entity_id` (`<start_line>.<ordinal>`). |

### Verbatim Span Rule
Every mention's `text` must match `dante_corpus.entity.expected_span_text()` deterministically computed from the Layer-1 alpha-token offsets of `src/<canticle>/NN.txt`. For multi-line spans, each line's slice is joined with a single space.

---

## 3. How the Committed Data Is Built (`--bootstrap`)

All 100 committed `entity/<canticle>/NN.tsv` files are generated **deterministically with zero LLM calls** by `make -C entity bootstrap` (`entity/entity.py --bootstrap`), which invokes `extract_canto_mentions_bootstrap()` in [`gazetteer.py`](gazetteer.py).

```mermaid
flowchart LR
    SRC["src/<canticle>/NN.txt<br/>Normalized Italian text"] --> P1
    PN["proper_noun/<canticle>/NN.tsv<br/>Literal proper-noun seed"] --> P1
    G1["gazetteer.py<br/>7 entity dictionaries"] --> P1

    P1["Pass 1: Proper-noun alignment<br/>&amp; dictionary classification"] --> MERGE["Deduplicate by span key<br/>&amp; assign_ids()"]

    M["morph/<canticle>/NN.tsv<br/>Layer 2 lemma &amp; POS"] --> P2
    G2["gazetteer.py<br/>GROUPS dictionary"] --> P2
    P2["Pass 2: Lowercase / adjectival<br/>demonym &amp; faction capture"] --> MERGE

    P1 --> P3
    M --> P3
    D["dep/<canticle>/NN.tsv<br/>Layer 4 nmod / child edges"] --> P3
    G3["gazetteer.py<br/>RELATIONAL_PERIPHRASIS_TARGET"] --> P3
    P3["Pass 3: Relational periphrasis<br/>expansion via dep nmod"] --> MERGE

    SRC --> P4
    G4["gazetteer.py<br/>CLASSIC_TOKEN_PERIPHRASES"] --> P4
    P4["Pass 4: Fixed multi-token<br/>periphrasis matching"] --> MERGE

    MERGE --> TSV["entity/<canticle>/NN.tsv<br/>(2,171 mentions, 100 cantos)"]
    TSV --> IDX["entity/index.tsv<br/>(--index)"]
    TSV --> VAL["validate_entities()<br/>(--check / --stats)"]
```

### The Four Deterministic Passes (`gazetteer.py`)

1. **Pass 1 — Proper-Noun Anchor Alignment & Classification**
   - Reads `proper_noun/<canticle>/NN.tsv` line by line via `load_proper_noun_seed()` (falls back gracefully to `{}` if absent).
   - Aligns each surface string to 1-based alpha-token coordinates with `entity.align_line_substring()`.
   - Classifies `(mention_type, category, canonical)` via `classify_proper_surface()` against seven curated Dante dictionaries in `gazetteer.py`:
     - `WORKS` (30 entries), `ASTRONOMY` (25), `DEITIES` (93), `CREATURES` (48), `GROUPS` (143), `PLACES` (350), and `PERSON_CANONICAL` (174).
     - Unlisted surfaces default to `("proper", "PERSON", cleaned_surface)`.
     - Context-specific disambiguation handles homographs such as `Savio` (epithet for `Virgilio` in *Inf.* 7:3 vs. the river `Savio` in *Inf.* 27:52).

2. **Pass 2 — Lowercase & Adjectival Demonyms from Layer 2 (`morph/`)**
   - Scans tokens not already covered by Pass 1 using Layer-2 `morph/` rows (`word` and `lemma`).
   - Matches against `demonym` entries in `GROUPS` (filtering ambiguous common adjectives such as `bianco`, `nero`, `corso`, `franco`, singular adjectival `latino`, and personal name `francesco`), emitting `demonym` / `GROUP` mentions.

3. **Pass 3 — Syntactic Relational Periphrases via Layer 4 (`dep/`)**
   - Uses Pass 1's proper-noun tokens as anchors and inspects their Layer-4 dependency edge.
   - When a proper-noun anchor attaches to a non-proper head token with `deprel == "nmod"`, and `(head_lemma, anchor)` matches `RELATIONAL_PERIPHRASIS_TARGET` (28 curated relational pairs such as `("figliuolo", "anchise") → ("PERSON", "Enea")` or `("cantore", "spirito santo") → ("PERSON", "Davide")`), the span is expanded over leading modifiers of the head (`det`, `det:poss`, `amod`) and attached dependents of the anchor (`case`, `det`, `amod`, `flat`).
   - Because Layer 4 parses multi-line sentence units, this pass naturally captures **cross-line periphrases** (e.g., *Inf.* 1:73–74 `quel giusto figliuol d'Anchise` → `Enea`).

4. **Pass 4 — Classic Multi-Token Theological & Poetic Periphrases**
   - Flattens the canto's alpha-token stream across line boundaries and matches fixed token sequences in `CLASSIC_TOKEN_PERIPHRASES` (21 curated phrases without literal proper-noun anchors, e.g., `imperador del doloroso regno` → `Lucifero`, `sommo Giove` → `Dio`).

### Corpus Breakdown (Current Frozen State)
- **Total**: 2,171 mentions (4 multi-line), 1,092 distinct canonical entities
- **By `mention_type`**: `proper` (1,911), `demonym` (208), `periphrasis` (52)
- **By `category`**: `PERSON` (828), `PLACE` (547), `DEITY` (349), `GROUP` (265), `CREATURE` (91), `ASTRONOMY` (54), `WORK` (35), `OTHER` (2)

---

## 4. Optional LLM Refinement Path (`dante_corpus.harness`)

[`entity.py`](entity.py) also implements `EntityAdapter` on top of `dante_corpus.harness.CorpusRunner` for optional LLM extraction/refinement (`uv run entity/entity.py <canticle> -m <model>`):

- **Parse units**: Sentence groups from `dep.sentence_groups()` (aligned with Layer 4/5 units).
- **Seeding**: `EntityAdapter.load_canto()` computes the deterministic bootstrap mentions as `UnitSpec.initial` and presents them in the user prompt alongside the numbered token stream so the model can keep, refine, or add mentions using [`PROMPT.md`](PROMPT.md).
- **Resume behavior**: Decided from the TSV alone (the `--log` file is never read). A unit is settled, and skipped without `--force`, iff one of its lines holds a row — a mention or a zero-mention sentinel (`dante_corpus.entity.load_row_lines()`). Only processed units are written back, and a unit that fails its gate is not written, so an interrupted or failed unit is retried on the next run.
- **Mechanical gate**: Replies are parsed by `parse_llm_unit_reply()` (7-column TSV or `NONE`) and validated by `dante_corpus.entity.validate_entities()` inside the bounded harness retry loop before writing to disk.

### `--bootstrap` vs. LLM Output Differences

Both modes write the same 8-column `EntityMention` TSV schema and pass the same `validate_entities()` checks, but the extracted mentions differ:

| Aspect | `--bootstrap` (current committed data) | LLM pass (`-m MODEL --force`) |
| :--- | :--- | :--- |
| **Mechanism** | Deterministic generation from `proper_noun/`, `morph/`, `dep/`, and `gazetteer.py` | Presents `--bootstrap` mentions as `UnitSpec.initial` seed and asks the LLM to keep, refine, or add missing mentions (`PROMPT.md`) |
| **Periphrases (`periphrasis`)** | Limited to fixed dictionary patterns (28 relational + 21 classic phrases; 52 mentions across 100 cantos) | Can discover context-dependent epithets, titles, and periphrases not listed in `gazetteer.py` |
| **Category & `canonical`** | Unlisted proper nouns fall back to `proper / PERSON`; canonical names are strictly uniform | Can correct categories/canonicals from context, but introduces risk of canonical drift, over-extraction, or dropped seed rows |
| **Reproducibility** | 100% deterministic | Model- and sampling-dependent (still gated by `validate_entities()`) |

> **Note**: `--bootstrap` writes a row (mention or sentinel) for every sentence unit, so running `-m MODEL` **without `--force`** over freshly bootstrapped cantos performs zero LLM calls; `--force` is required to invoke LLM refinement over them. Bootstrap TSVs written before sentinels existed leave their zero-mention units unmarked, and those units would be sent to the LLM.

---

## 5. Module Architecture

| Module | Responsibility |
| :--- | :--- |
| [`dante_corpus/entity.py`](../dante_corpus/entity.py) | Pure runtime library (free of `api` and `harness`): `EntityMention`, closed vocabularies, `alpha_token_offsets()`, `expected_span_text()`, `align_line_substring()`, `validate_entities()`, `load_entities()`, `write_entities()`. |
| [`entity/gazetteer.py`](gazetteer.py) | Curated Dante entity dictionaries, relational/classic periphrasis tables, `classify_proper_surface()`, and `extract_canto_mentions_bootstrap()`. |
| [`entity/entity.py`](entity.py) | CLI driver (`--bootstrap`, `--check`, `--stats`, `--index`, and `-m MODEL` harness runs) plus `EntityAdapter` and `load_proper_noun_seed()`. |
| [`entity/PROMPT.md`](PROMPT.md) | System prompt for the optional LLM refinement pass (loaded via `dante_corpus.harness.load_prompts`). |
| [`entity/Makefile`](Makefile) | Build targets (`all`, `bootstrap`, `check`, `stats`, `index`), including `../model.mk`. |
