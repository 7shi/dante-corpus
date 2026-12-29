# entity — Entity Mention Layer Architecture & Design

> **Historical reference** — The per-layer drivers described here are
> available at `541aca1`. See the [Stage 7.6 audit](../migration/RETIREMENT.md)
> for the replacement commands and retained resources.

This document describes the **purpose, data model, how the committed data was built (deterministic seed, two LLM runs, rule-based merge with a review table), the LLM path, and module architecture** of the Entity Mention Layer (`entity/`).

For related documents:
- **Quick reference, schema, and CLI usage**: [`README.md`](README.md)
- **LLM prompt specification**: [`PROMPT.md`](PROMPT.md)
- **Corrections applied when adopting the data**: [`CORRECTIONS.md`](CORRECTIONS.md)
- **Proper-noun extraction seed**: Retired. Read the original instructions with `git show 37936fc:proper_noun/README.md`. For current queries see the [API and CLI](../../../dante_corpus/README.md).
- **Repository-wide architecture & dependencies**: [`../ARCHITECTURE.md`](../../../ARCHITECTURE.md)
- **Harness framework guide**: [Harness guide](../../HARNESS.md)

---

## 1. Purpose & Design Boundaries

The Entity Mention Layer captures token-addressed, multi-line capable entity mentions across all 100 cantos of Dante's *Divina Commedia* (**2,894 verified mentions** across **1,239 distinct canonical entities**, `0 hard / 0 soft` violations), served with **zero model calls at query time**.

### Why `entity/` Exists Alongside `proper_noun/` and `np/`
- **`proper_noun/`** is a standalone, line-by-line LLM extraction of literal proper nouns. It stores raw surface strings without token coordinates, excludes periphrases/epithets, and has no runtime reader in `dante_corpus/`.
- **`np/`** (Layer 3) enumerates single-line noun phrases only and is over-inclusive for entity resolution.
- **`entity/`** upgrades `proper_noun/` into a first-class corpus layer integrated into the SDK (`Canto.entities()`) and CLI (`dante-corpus text entity`), adding:
  - 1-based `(start_line, start_token)` to `(end_line, end_token)` coordinates spanning single or multiple verse lines,
  - Closed `mention_type` (`proper`, `periphrasis`, `demonym`) and `category` (`PERSON`, `DEITY`, `CREATURE`, `PLACE`, `GROUP`, `ASTRONOMY`, `WORK`, `OTHER`) vocabularies,
  - Normalized Italian `canonical` names and a corpus-wide concordance (`resources/entity/index.tsv`).

### Explicit Non-Goals
- `entity/` does **not** perform general noun-phrase linking (`np/` is not consumed) or open-ended discourse coreference resolution (e.g., linking bare pronouns `io`/`tu`/`lui` or pro-drop subjects across scenes). Those remain downstream responsibilities (see [`../PLAN.md`](../../../PLAN.md)). (2026-12-29: no longer a non-goal of the repository. It is a [layer of its own](../../COREFERENCE.md).)
- `entity/` is independent of Layer 5 (`skel/`) at build time: neither layer's build or validation reads the other. `skel.arg_entity()` joins them at serve time only (see [`../skel/ARCHITECTURE.md`](../skel/ARCHITECTURE.md) §2).

### Scope Rules
These rules decide what counts as a mention; the LLM prompt ([`PROMPT.md`](PROMPT.md)) states the same rules. The mechanical ones are code in `dante_corpus/entity.py`: `trim_span()` (span boundaries), `mention_issues()` (role/deictic periphrases, composite or lowercase canonicals, spans opening with a preposition), `is_role_noun_phrase()` (a `PERSON` role noun with adjectives, in any case, a lone demonym, or a demonstrative + one word), and `is_non_name_group()`. `validate_entities()` reports `mention_issues()` as soft violations (`tag`) when given `morph/` rows, and, when given `dep/` rows, a mention whose tokens leave the span through more than one Layer-4 head (`mention_exits()`; either the span or the parse is wrong, and `skel.arg_entity()` relies on one head), as `--check` and the LLM gate do.

| Case | Rule |
| :--- | :--- |
| Role nouns and deictic/anaphoric descriptions (`'l duca mio`, `la mia donna`, `'l poeta`, `quel di mezzo`, `l'idropico`; also capitalized vocatives and adjective phrases such as `Maestro`, `Lo buon maestro`, `santo padre`, `la benedetta fiamma`; a demonstrative + one word such as `quel da Lucca`, `quel di Spagna`) | Excluded: a periphrasis is a mention only if the span alone identifies its referent, without knowing the speaker or the scene (the coreference non-goal above). Since 2026-12-29 the view [`coref`](../../COREFERENCE.md) names them |
| Common cosmological nouns (`sole`, `luna`, `terra`, `cielo`, `mondo`) | `proper` / `ASTRONOMY` (or `PLACE` for `cielo`) only where the adopted data has them, which follows the `proper_noun/` seed the merge used; the current `proper_noun/` excludes these lowercase nouns (and `inferno`, `paradiso`, `purgatorio`, `limbo`), so a new `--bootstrap` would not seed them; periphrases of the Sun, Moon, or Earth and named planets, constellations, and heavens are mentions |
| Expressions referring to two or more individuals (`tre donne benedette`, `li primi parenti`) | Excluded; named peoples, families, orders, and groups remain `GROUP` |
| A demonym naming one person | Alone (`'l Mantoan`, `quel Greco`, `il Guasco`): excluded as a role noun. With other words (`gran Lombardo` → Bartolomeo della Scala): `periphrasis` / `PERSON` with that person's canonical |
| Span boundaries | `proper` / `demonym`: the name only, without articles or prepositions; `periphrasis`: the full noun phrase without a leading preposition |
| Words that are not names here (`indi` adverb, `perse`/`corsi` verbs) | Excluded: a one-word `GROUP` name that `morph/` tags as an adverb or verb |
| Canonical names | Italian form; one entity per row (no composites such as `A e B`, `A / B`). When scholars dispute the referent, the bare name stays as the canonical rather than a guessed full name (`Carlo` *Par.* 8:72, `Giovanni` *Par.* 4:29, `Arrigo` *Inf.* 6:80) |

---

## 2. Data Model & Storage Contract

| Artifact / Type | Location | Role |
| :--- | :--- | :--- |
| **Per-canto TSV** | `entity/<canticle>/NN.tsv` | Frozen 8-column TSV: `start_line`, `start_token`, `end_line`, `end_token`, `text`, `mention_type`, `category`, `canonical`. A processed sentence unit with no mentions is stored as one sentinel row `L 0 L 0` (empty text and tags, `L` = the unit's first line); `load_entities()` skips it. |
| **Canonical concordance** | `resources/entity/index.tsv` | Corpus-wide index grouped by `(canonical, category)` with occurrence counts, mention types, surface variants, and `c:canto:line.tok` locations. |
| **Runtime dataclass** | `dante_corpus.entity.EntityMention` | Frozen dataclass carrying span coordinates, verbatim `text`, `mention_type`, `category`, `canonical`, and serve-time `entity_id` (`<start_line>.<ordinal>`). |

### Verbatim Span Rule
Every mention's `text` must match `dante_corpus.entity.expected_span_text()` deterministically computed from the Layer-1 alpha-token offsets of `src/<canticle>/NN.txt`. For multi-line spans, each line's slice is joined with a single space.

---

## 3. How the Committed Data Was Built

The committed `entity/<canticle>/NN.tsv` files (December 2026) were built in four steps:

1. **Seed**: the deterministic `--bootstrap` pipeline (§3.1; 2,115 mentions after the Pass 2 POS filter).
2. **Two independent LLM runs** over all 100 cantos through `EntityAdapter` (§4), each seeded with the bootstrap rows: `gemma-4-31b-it` (3,856 mentions) and `Qwen3.8-Flash-Next` (3,550).
3. **Merge** (§3.2): `entity.py --merge` aligns the three sets, applies the scope rules, and settles the remaining rows with the review table `resources/entity/review.tsv` (3,011 mentions).
4. **Post-adoption review**: direct edits of the TSVs that give one-name canonicals the person they denote, fix referents and planet/god categories, and drop the role nouns, lone demonyms, and `quel di X` descriptions that the extended `is_role_noun_phrase()` rule reports (2,894 mentions; [`CORRECTIONS.md`](CORRECTIONS.md) §3).

The comparison sets were working copies and are not kept in the repository; `review.tsv` and [`CORRECTIONS.md`](CORRECTIONS.md) record every decision. Rerunning `make -C entity bootstrap` therefore **replaces the adopted data with the seed only**.

### 3.1 The Seed (`--bootstrap`)

`make -C entity bootstrap` (`entity/entity.py --bootstrap`) generates mentions **deterministically with zero LLM calls** via `extract_canto_mentions_bootstrap()` in [`gazetteer.py`](../../../resources/entity/gazetteer.py).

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

    MERGE --> TSV["entity/<canticle>/NN.tsv<br/>(seed, 100 cantos)"]
    TSV --> IDX["resources/entity/index.tsv<br/>(--index)"]
    TSV --> VAL["validate_entities()<br/>(--check / --stats)"]
```

#### The Four Deterministic Passes (`gazetteer.py`)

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
   - Drops one-word matches that `morph/` tags as an adverb or verb (`entity.is_non_name_group()`: `indi`, `perse`, `corsi`, `galli`).

3. **Pass 3 — Syntactic Relational Periphrases via Layer 4 (`dep/`)**
   - Uses Pass 1's proper-noun tokens as anchors and inspects their Layer-4 dependency edge.
   - When a proper-noun anchor attaches to a non-proper head token with `deprel == "nmod"`, and `(head_lemma, anchor)` matches `RELATIONAL_PERIPHRASIS_TARGET` (28 curated relational pairs such as `("figliuolo", "anchise") → ("PERSON", "Enea")` or `("cantore", "spirito santo") → ("PERSON", "Davide")`), the span is expanded over leading modifiers of the head (`det`, `det:poss`, `amod`) and attached dependents of the anchor (`case`, `det`, `amod`, `flat`).
   - Because Layer 4 parses multi-line sentence units, this pass naturally captures **cross-line periphrases** (e.g., *Inf.* 1:73–74 `quel giusto figliuol d'Anchise` → `Enea`).

4. **Pass 4 — Classic Multi-Token Theological & Poetic Periphrases**
   - Flattens the canto's alpha-token stream across line boundaries and matches fixed token sequences in `CLASSIC_TOKEN_PERIPHRASES` (21 curated phrases without literal proper-noun anchors, e.g., `imperador del doloroso regno` → `Lucifero`, `sommo Giove` → `Dio`).

### 3.2 The Merge (`--merge`, [`merge.py`](../../../tools/entity/merge.py))

```bash
uv run entity/entity.py inferno purgatorio paradiso --merge bootstrap gemma4 qwen3.8fn [--merge-dry-run] [--merge-draft draft.tsv]
```

- **Alignment** ([`compare.py`](../../../tools/entity/compare.py)): rows of the three sets are clustered by overlapping spans and classified: `B:*` (seed row and what the models did with it), `A` (both models agree), `C` (both found it but disagree), `1:<model>` (one model only).
- **Rules** on every candidate: `trim_span()`; canonical first letter capitalized; model rows dropped when `mention_issues()` reports anything or when they are a bare cosmological common noun absent from the seed; seed rows dropped when `is_non_name_group()`.
- **Defaults**: seed rows and `A` rows kept; `C` rows (preferring the Qwen row) and single-model rows go to the review table.
- **Review table** (`resources/entity/review.tsv`: `loc`, `class`, `text`, `action` keep/drop, `mention_type`, `category`, `canonical`, `note`): overrides the default of the candidate at `loc`; non-empty cells replace the row's values. The merge refuses to write while any row awaits review; `--merge-draft` writes those rows, with the alternatives and context, for drafting decisions.
- **Canonical unification** (`unify_canonicals()`): an entity is the folded canonical without parentheticals, mapped through `FORM_ALIASES` (`Geryon` → `Gerione`, `Gesù Cristo`/`Cristo`); it gets one category (majority, except homonym pairs such as the god and the planet `Giove`) and one written form (most frequent form without issues, then the shortest, unless `PREFERRED_FORMS` fixes it).
- **Overlaps** (`resolve_overlaps()`): of identical spans, or overlapping rows of one entity, the best-ranked row is kept (seed, then `A`, `C`, single-model; reviewed rows first; then the shorter).

### Corpus Breakdown (Current Frozen State)
- **Total**: 2,894 mentions (76 multi-line), 1,239 distinct canonical entities
- **By `mention_type`**: `proper` (1,970), `periphrasis` (770), `demonym` (154)
- **By `category`**: `PERSON` (1,001), `PLACE` (742), `DEITY` (546), `GROUP` (258), `CREATURE` (161), `ASTRONOMY` (118), `WORK` (49), `OTHER` (19)

---

## 4. LLM Refinement Path (`dante_corpus.harness`)

`entity.py` also implements `EntityAdapter` on top of `dante_corpus.harness.CorpusRunner` for LLM extraction/refinement (used for the two runs in §3) (`uv run entity/entity.py <canticle> -m <model>`):

- **Parse units**: Sentence groups from `dep.sentence_groups()` (aligned with Layer 4/5 units).
- **Seeding**: `EntityAdapter.load_canto()` computes the deterministic bootstrap mentions as `UnitSpec.initial` and presents them in the user prompt alongside the numbered token stream so the model can keep, refine, or add mentions using [`PROMPT.md`](PROMPT.md).
- **Resume behavior**: Decided from the TSV alone (the `--log` file is never read). A unit is settled, and skipped without `--force`, iff one of its lines holds a row — a mention or a zero-mention sentinel (`dante_corpus.entity.load_row_lines()`). Only processed units are written back, and a unit that fails its gate is not written, so an interrupted or failed unit is retried on the next run.
- **Mechanical gate**: Replies are parsed by `parse_llm_unit_reply()` (7-column TSV or `NONE`) and validated by `dante_corpus.entity.validate_entities()` (with `morph/` and `dep/` rows, so scope-rule issues and multi-head spans come back as soft violations) inside the bounded harness retry loop before writing to disk.

### `--bootstrap` vs. LLM Output Differences

Both modes write the same 8-column `EntityMention` TSV schema and pass the same `validate_entities()` checks, but the extracted mentions differ:

| Aspect | `--bootstrap` (seed) | LLM pass (`-m MODEL --force`) |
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
| [`dante_corpus/entity.py`](../../../dante_corpus/entity.py) | Pure runtime library (free of `api` and `harness`): `EntityMention`, closed vocabularies, `alpha_token_offsets()`, `expected_span_text()`, `align_line_substring()`, scope rules (`trim_span()`, `mention_issues()`, `is_non_name_group()`), `mention_tokens()` / `mention_exits()`, `validate_entities()`, `load_entities()`, `write_entities()`. |
| [`resources/entity/gazetteer.py`](../../../resources/entity/gazetteer.py) | Curated Dante entity dictionaries, relational/classic periphrasis tables, `classify_proper_surface()`, and `extract_canto_mentions_bootstrap()`. |
| `entity/entity.py` | CLI driver (`--bootstrap`, `--check`, `--stats`, `--index`, `--compare`, `--merge`, and `-m MODEL` harness runs) plus `EntityAdapter` and `load_proper_noun_seed()`. |
| [`tools/entity/compare.py`](../../../tools/entity/compare.py) | Aligns several entity sets by span and classifies the clusters (`--compare` report; input to the merge). |
| [`tools/entity/merge.py`](../../../tools/entity/merge.py) | Builds the adopted data from the seed, the model sets, and `review.tsv` (§3.2). |
| [`resources/entity/review.tsv`](../../../resources/entity/review.tsv) | Review decisions applied by the merge (one row per decided candidate, with a note). |
| [`docs/history/entity/PROMPT.md`](PROMPT.md) | System prompt for the optional LLM refinement pass (loaded via `dante_corpus.harness.load_prompts`). |
| `git show 541aca1:entity/Makefile` | Build targets (`all`, `bootstrap`, `check`, `stats`, `index`), including `../model.mk`. |
