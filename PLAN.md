# Plan: Serve-time query helpers and lexical glossary

`dante-corpus` has completed its primary six-layer morphosyntactic and entity
annotations across all 100 cantos (`annotations/<canticle>/NN.jsonl`, schema
`token-v1`). See [ARCHITECTURE.md](ARCHITECTURE.md) for the current storage and
validation model, [dante_corpus/README.md](dante_corpus/README.md) for the API,
and [docs/WORKFLOW.md](docs/WORKFLOW.md#evaluate-a-proposed-reading) for
reviewing annotation fixes.

The next milestone extends `dante-corpus` in two coordinated, non-breaking
steps so downstream analysis and translation projects (`dante-analyze`,
`dante-dravidian`, `dante-la-el`) can consume both syntactic structure and
14th-century lexical/encyclopedic meaning without circular repository
dependencies or churn to the frozen `token-v1` files:

1. **Phase 1 — Syntactic & geometric serve-time API + glossary schema** (in
   this repository).
2. **Phase 2 & 3 — Lexical & entity glossary ingestion** (compiled offline from
   public-domain scholarly editions in `../dante-la-el/glossary/`, then
   committed here as static CC0 tables under `resources/glossary/` and checked
   by `dante-corpus check`).

---

## Architectural boundaries

- **Zero upstream repository dependencies**: `dante-corpus` remains the root of
  the workspace dependency DAG (`pyproject.toml` never depends on
  `dante-la-el` or `dante-analyze`). Semantic tables compiled in
  `../dante-la-el/glossary/` enter `dante-corpus` strictly as self-contained
  static files validated offline by `dante-corpus check`.
- **Preserve `token-v1` and existing view hashes**: Neither Phase 1 nor Phase 3
  alters `annotations/<canticle>/NN.jsonl` or the eight existing `c.hashes()`
  digests (`text`, `morph`, `np`, `dep`, `skel`, `case`, `entity`, `quotes`).
  Glossary data lives under `resources/glossary/` with its own independent
  `"glossary"` hash so wording refinements never invalidate grammatical caches.
- **Lexical & encyclopedic semantics vs. discourse interpretation**:
  - *In scope for `dante-corpus`*: what a content lemma, foreign quotation,
    technical Dantean term, or `(canonical, category)` entity means (including
    Old Tuscan false friends such as *parenti*, *noia*, *onesto*,
    *terra*, *villa*, *salute*), plus objective English entity names
    and one-line identifying glosses.
  - *Out of scope (downstream responsibilities)*: political/theological
    allegory, scene segmentation, narrative frames
    (`literal`/`reported`/`prophecy`/`simile`), knowledge graphs, and
    translation locks (`dante-analyze`).
  - *In scope since 2026-12-29*: who or what pronouns, unexpressed subjects, adverbs of
    place and names for a figure stand for, and the speaker and addressee of each quote
    ([Coreference](docs/COREFERENCE.md)). It was a downstream responsibility before. The view
    `coref` and its hash were added after the eight above, which did not change.

---

## Coreference

The layer is complete and part of `annotations/` ([description](docs/COREFERENCE.md), [history](docs/history/coref/README.md)).
Work on it is in the branch `coref`, which is pushed when its pull request is made. Open:

1. **Subjects of infinitives and gerunds.** *Parlar* (*Inf.* 6:78) leaves its subject out. A language without infinitives needs it,
   since it translates them with a clause. The grammar leaves 1,592 open. In a trial of [`--stage subjects`](docs/WORKFLOW.md#subjects-of-infinitives-and-gerunds)
   on *Inf.* 5 and 10, *Purg.* 14 and *Par.* 11 the model was right in 68 of 73. A plain rule (the subject of the governing verb, or
   its object after *fare*, *vedere* and the like) gave the same answer in 45, of which 44 were right. It differed in 5 and had no answer in 23, where the
   model was wrong in 4. The questions stay as they are. Next: the model answers the other 96 cantos (1,520 places), then every answer on which the rule
   differs or is silent is read beside the verse, a sample of the rest is, and the rows go into `annotations/`.
   Once the rows are accepted, `check` requires them.
2. **Pull request**, when the maintainer asks for it, then `../dante-analyze` is adapted to the layer.

Model runs are started by the maintainer. `experiments/coref/key/` is for scoring, and no question, rule or prompt is written from it.

---

## Cold-start checklist (for a fresh branch/session)

```bash
uv sync
make check
uv run pytest -q
```

Read before coding:
- [ARCHITECTURE.md](ARCHITECTURE.md) and [dante_corpus/README.md](dante_corpus/README.md)
- [dante_corpus/api.py](dante_corpus/api.py), [dante_corpus/phrase.py](dante_corpus/phrase.py),
  [dante_corpus/case.py](dante_corpus/case.py), [dante_corpus/morph.py](dante_corpus/morph.py),
  [dante_corpus/entity.py](dante_corpus/entity.py), and [dante_corpus/skel/io.py](dante_corpus/skel/io.py)
- Companion plans: `../dante-la-el/glossary/PLAN.md` and
  `../dante-analyze/REARCHITECTURE.md`

---

## Phase 1A — Serve-time syntactic & geometric helpers

All four additions below are deterministic, zero-LLM projections over the
pinned `Canto` snapshot.

### 1. Parse-unit ranges and unit-scoped phrase bracketing (`api.py`, `phrase.py`)

- **Problem**: `Canto` already holds `self._snapshot` (`CantoAnalysis`), yet
  callers must call `analysis.load(canticle, number)`—re-reading and decoding
  the JSONL file from disk—to inspect parse-unit boundaries. Meanwhile,
  `c.bracketed()` allocates `{0}`, `{1}` discontinuity labels across the entire
  canto, so slicing a unit range `[u_start, u_end]` can start at `{1}` from an
  earlier open gap.
- **Additions**:
  - Expose `c.unit_ranges() -> tuple[tuple[int, int], ...]` and
    `c.enclosing_unit_range(start_line: int, end_line: int) -> tuple[int, int]`
    on `Canto`.
  - Add optional `start: int = 1, end: int | None = None` to
    `c.phrases(start, end)` and `c.bracketed(start, end)`, scoping to the
    enclosing parse units of `[start, end]` so every constituent bracket closes
    cleanly and `{n}` labels always start at `{0}` within the slice.

### 2. Token-coordinate `QuoteSpan` geometry and syntactic quote frames (`quotes.py`, `api.py`)

- **Problem**: Annotation layers address 1-based `(line, token)` coordinates,
  whereas `QuoteSpan` uses 0-based character columns `(start_col, end_col)`
  (and character-offset tokenization is duplicated between
  `entity.alpha_token_offsets` and `np.token_spans`). Line-only containment
  cannot separate in-quote tokens from outside reporting tokens on single-line
  speeches (e.g. *Inf.* 1:65 `«Miserere di me», gridai a lui`: `65.1 Miserere`
  is inside `1:65`, `65.4 gridai` is outside). Across all 1,222 `QuoteSpan`s,
  1,147 carry a syntactic `dep` edge crossing the quote boundary, including
  ~140 elliptical nominal/pronoun speaker heads (*Inf.* 1:130 `E io a lui:`,
  *Inf.* 3:34 `Ed elli a me:`) where the pronoun/noun itself is `root`
  governing `ccomp` inside the quote and `obl:a` outside.
- **Additions**:
  - Unify character-span tokenization on `Line.token_spans -> tuple[tuple[str, int, int], ...]`
    (`(token, start_col, end_col)`).
  - Add `dante_corpus/quotes.py` (re-exported on `Canto` / package root):
    - `walk_quotes(spans)` — depth-first `(span, depth)` iterator.
    - `quote_tokens(canto, span, *, own: bool = False) -> tuple[tuple[int, int], ...]`
      — 1-based `(line, token)` positions strictly inside `span` (excluding
      nested child quotes when `own=True`).
    - `enclosing_quote(canto, pos: tuple[int, int]) -> QuoteSpan | None` —
      innermost `QuoteSpan` containing token `pos`.
    - `quote_frame(canto, span) -> QuoteFrame` — purely syntactic cues for
      `span` from `dep` + `skel` + `morph` + `case`:
      - boundary-crossing reporting links (`verbal_inquits` with their `skel`
        `subj` and `iobj`/`obl:a` argument coordinates, distinguished from
        `elliptical_speakers` where the nominal/pronoun head token itself is
        the speaker expression and its `iobj`/`obl:a` child is the addressee);
      - `vocatives`: `dep` `vocative` / `case` `vocative` token coordinates in
        `span`'s `own` region;
      - `first_person` and `second_person`: 1st/2nd-person pronoun slots and
        finite `pro_drop` predicates in `span`'s `own` region.

### 3. Decomposed `CaseSlot` view (`case.py`, `api.py`)

- **Problem**: `c.case()` holds 13,725 pronoun slots across the corpus,
  including fused tokens (`Rispuosemi` = 3sg verb + 1sg dative `+mi`; `sen` =
  `reflexive+ablative`), 2,974 `relative pronoun` slots (21.9%, whose
  antecedent is syntactic via `acl:relcl`), ~1,700 non-argument/passive/
  impersonal reflexives (where fused `verb+pronoun` rows carry the *verb's*
  `deprel` rather than `expl`), and adverbial `ci`/`vi`/`ne` slots.
- **Additions**:
  - Define `CaseSlot(line, token, slot_idx, word, lemma, pos, case, person, number, gender, is_relative, antecedent, is_pleonastic, is_adverbial)`
    and expose `c.case_slots() -> tuple[CaseSlot, ...]`:
    - Routes standalone pronouns to `MorphRow` features and fused components to
      `morph.clitic_features(lemma, case)`.
    - Sets `is_relative` (`pos == "relative pronoun"`) with syntactic
      `antecedent` coordinate when inside an `acl:relcl` clause.
    - Sets `is_pleonastic` from `skel` + `skel.props`: passive/impersonal `si`,
      or `case == "reflexive"` not cited as an argument (`obj`/`iobj`/`obl*`)
      in `c.skel()` (handling both standalone `expl` like *Inf.* 1:2 `mi` and
      fused `verb+pronoun` reflexives like `trarresi`).
    - Sets `is_adverbial` when `lemma in ("ci", "vi", "ne")` and
      `case in ("locative", "ablative", "genitive")`.

### 4. `skel` implicit-subject (`subj == (0, 0)`) classification and `conj` features (`skel/io.py`)

- **Problem**:
  1. `pro_drop_features()` returns `""` on 14 coordinated predicates that share
     a finite auxiliary/copula attached to the first conjunct (e.g. *Inf.* 4:41
     `semo perduti, e sol di tanto offesi`).
  2. Predicates with `subj == (0, 0)` mix ~3,700 finite verbal/copular
     pro-drops with ~950 non-finite clauses (infinitives, gerunds,
     participles), ~100 zero-subject impersonals (*Inf.* 3:1 `Per me si va`),
     and ~232 verbless/elliptical nominal roots (*Inf.* 1:130 `E io a lui:`,
     where `130.2 io` already has its own nominative `case` row).
- **Additions**:
  - Walk `conj` chains in `pro_drop_features()` to inherit shared finite
    `aux`/`aux:pass`/`cop` features when the conjunct has none of its own.
  - Add `skel.implicit_subject_kind(pred, dep_idx, kids_idx, morph_idx, case_idx) -> str`
    returning `""` (explicit subject or no `subj=(0,0)`), `"finite_pro_drop"`,
    `"nonfinite"`, `"impersonal"`, or `"verbless_head"`.

---

## Phase 1B — Glossary & lexicon schema, API, and validator (`glossary.py`)

Define the schema, readers, independent hashing, and `dante-corpus check`
validation hooks **before** Phase 2 extraction in `dante-la-el`, so the
exporter targets a frozen contract.

### Static files under `resources/glossary/`

1. **`resources/glossary/entities.tsv`** — one row per distinct
   `(canonical, category)` in `annotations/` (**1,257 rows**):
   - Columns: `canonical`, `category`, `en`, `gloss`
   - Primary key: `(canonical, category)` (disambiguates homographs such as
     `Sesto` `PERSON` vs. `Sesto` `PLACE`, and `Argo` `CREATURE` vs.
     `Argo (nave)` `OTHER`).
   - `en`: standard English name (`""` only while in staged draft; non-empty
     required on final check). English is the language of description here.
     Names in other languages belong to the translation projects, so that no
     target language is singled out.
   - `gloss`: concise, neutral one-line identifying description (who/where/what
     in historical, geographical, mythological, or cosmological terms; **no**
     political/moral allegory).

2. **`resources/glossary/lexicon.tsv`** — numbered lexical senses covering all
   content `(lemma, pos)` pairs (`noun` 2,792, `verb` 1,666, `adjective` 1,280,
   `adverb` 246 = **5,984 `(lemma, pos)` pairs**, one or more rows per lemma):
   - Columns: `lemma`, `pos`, `sense_id`, `gloss_en`, `flags`
   - Primary key: `(lemma, pos, sense_id)` where `sense_id` is `1`, `2`, … in
     order for that `(lemma, pos)`.
   - `gloss_en`: concise lexical gloss grounded in 14th-century Tuscan usage.
   - `flags`: comma-separated structured tags from a closed prefix vocabulary
     (`""` when none):
     - `archaic`, `latinism`, `poetic`, `gallicism`
     - `false_friend:<modern_sense>` (e.g. `noia`: `false_friend:boredom`;
       `parenti`: `false_friend:relatives`; `onesto`: `false_friend:honest`)
     - `realm_term` (structural terms of Hell, Purgatory, and Paradise:
       `bolgia`, `girone`, `cornice`, `emisperio`, `contrappasso`, `veltro`, …)
     - `verb:<class>` on verbs where applicable (`speech`, `perception`,
       `motion`, `guidance`, `conflict`, `cognition`, …).

3. **`resources/glossary/foreign.tsv`** — verse-anchored glosses for spans
   carrying the `FOREIGN` morphology note (**257 tokens**: Latin, Arnaut
   Daniel's Occitan in *Purg.* 26:140–147, *Elì*, and the words without
   meaning of *Inf.* 7:1 and 31:67):
   - Columns: `canticle`, `canto`, `line`, `start_token`, `end_token`, `text`,
     `lang`, `gloss_en`, `use` (`own`, `quote` or `nonsense`)
   - Primary key: `(canticle, canto, line, start_token, end_token)`, checked to
     cover exactly the `FOREIGN`-noted tokens in `morph()` with verbatim `text`.

### API, CLI, and independent hashing

- `dc.entity_glossary() -> dict[tuple[str, str], EntityGloss]`
- `dc.lexicon() -> dict[tuple[str, str], tuple[LemmaSense, ...]]`
- `c.tokens()` — one `Token` per word with its morphology and glosses.
- `c.glossary()` — canto-scoped view returning the `EntityGloss`,
  `LemmaSense`, and `ForeignGloss` entries attested in `c`, with convenience
  filters (e.g. `false_friends` / `archaic` / `realm_term` / `entities` for
  lines `[start, end]`).
- `c.hashes()["glossary"]` — deterministic SHA-256 over **only the glossary
  rows attested in `c`**, computed alongside (without changing) the existing
  eight layer hashes. Editing an entity or lemma that occurs only in *Paradiso*
  20 therefore leaves *Inferno* 1's `"glossary"` hash unchanged.
- `dante-corpus check` — validates TSV formatting, uniqueness, closed flag
  syntax, 100% coverage of all 1,257 `(canonical, category)` entity pairs,
  100% coverage of all 5,984 content `(lemma, pos)` pairs, and 100% alignment
  of `FOREIGN` tokens once `resources/glossary/` is populated (tolerant `--glossary`
  / staged-root mode during Phase 2 drafting).
- CLI: `dante-corpus text glossary <canticle> <reference> [--flag F] [--format text|json]`.
- `dc.Glossary()` and `dante-corpus glossary lookup|search` — the same tables by
  word, name or English description, with the places of each entry.

---

## Phase 3 — Glossary ingestion and cleanup (after `dante-la-el` Phase 2)

1. Import validated `entities.tsv`, `lexicon.tsv`, and `foreign.tsv` from
   `../dante-la-el/glossary/build/` into `resources/glossary/`. Done: 1,257
   entities, 6,677 senses of 5,984 lemmas and 69 foreign passages. When a table
   changes there, copy it again.
2. Enable mandatory glossary coverage in `dante-corpus check` and add unit
   tests (`tests/test_glossary.py`, `tests/test_quotes_tokens.py`,
   `tests/test_case_slots.py`, `tests/test_phrase_scoped.py`).
3. Archive or remove superseded working drafts under `tmp/italian_review/` and
   `tmp/proper_names_check/` once their verified entries are absorbed. Done: both
   are in `tmp/archive/`.

---

## Optional future extension (Phase G3 — out of current mainline scope)

- **Contextual word-sense disambiguation (WSD) for polysemous lemmas**:
  2,662 of the 5,984 content `(lemma, pos)` pairs are hapax legomena (and many
  more have a single `sense_id` in `lexicon.tsv`), so their token meaning is
  already uniquely fixed by `(lemma, pos)`. For high-frequency polysemous
  lemmas (`len(senses) >= 2`, e.g. *terra*, *salute*, *virtù*, *ombra*, *lume*,
  *mondo*, *parere*), a future sparse `sense` view can bind `(line, token)` →
  `sense_id`, validated strictly by membership in `lexicon()[(lemma, pos)]`
  with its own `"sense"` hash.
