# Dante Corpus: Grammatical Analysis & Entity Extraction Architecture Plan

## Goal & Scope

`dante-corpus` is the queryable corpus package for Dante's *Divina Commedia*, designed as a direct foundation for **translation** (e.g., `dante-dravidian`) and **literary/structural interpretation** (e.g., `dante-analyze`).

Rather than forcing downstream projects to re-derive Italian morphosyntax, argument structure, or named/periphrastic entities in their own prompts, `dante-corpus` computes, normalizes, validates, and serves two unified pillars across all 100 cantos:

1. **Canonical Grammatical Analysis Stack** (`Line.tokens`, `quotes/`, `morph/`, `case/`, `np/`, `dep/`, `skel/`)
   - Token-aligned morphological, syntactic, and predicate-argument representations passing all current `--check` gates with **0 hard / 0 soft violations** across all 100 cantos (see [`ARCHITECTURE.md`](ARCHITECTURE.md) for the step-by-step pipeline and serve-time joins).
   - Layer 5 (`skel/`) serves a **single canonical schema** (verb-headed copular predications when a copula verb is present, elided-copula nominal predications only when verbless, 0 duplicate copula+complement predicate pairs, complete clausal complements `ccomp`/`xcomp`, and complete bound/reflexive clitic arguments corroborated by `case/`).
   - Documented in [`skel/RULES.md`](skel/RULES.md) (English) and [`skel/RULES-ja.md`](skel/RULES-ja.md) (Japanese), synchronized directly with live corpus firing counts and verified textual citations.
2. **Entity Mention Layer** (`entity/`)
   - Token-addressed, multi-line capable entity mentions covering **literal proper nouns** (`proper`), **epithets & periphrases** (`periphrasis`, e.g., *quel giusto figliuol d'Anchise* → `Enea`), and **demonyms / factions** (`demonym`, e.g., *lombardi*, *mantoani*).
   - Every mention carries `(start_line, start_token)` to `(end_line, end_token)`, verbatim surface text, `mention_type`, closed `category` (`PERSON`, `DEITY`, `CREATURE`, `PLACE`, `GROUP`, `ASTRONOMY`, `WORK`, `OTHER`), and normalized Italian `canonical` name.

---

## Corpus Layer Stack

All layers are built across all 100 cantos (`inferno` 1–34, `purgatorio` 1–33, `paradiso` 1–33), content-addressed via SHA-256 (`dante_corpus/hashes.py`), and served with zero model calls at query time:

- **Source & Speech Quotes** (`src/`, [`quotes/README.md`](quotes/README.md)): Normalized Project Gutenberg Italian text (guillemets `«»` separated from ASCII `'` elisions) and recursive speech-quote span trees.
- **Layer 1 — Tokens** (`dante_corpus/tokenizer.py`): Deterministic alpha-token stream served via `Line.tokens`.
- **Layer 2 — Morphology + Lemma** ([`morph/README.md`](morph/README.md)): Per-token lemma, POS, and inflectional features (`morph/<canticle>/NN.tsv`).
- **Pronoun Case Annex** ([`case/README.md`](case/README.md)): Grammatical case (`nominative`, `accusative`, `dative`, `genitive`, `ablative`, `locative`, `vocative`, `reflexive`) for every pronoun and fused clitic component (`case/<canticle>/NN.tsv`).
- **Layer 3 — Noun Phrases** ([`np/README.md`](np/README.md)): Nested noun-phrase spans and heads (`np/<canticle>/NN.tsv`).
- **Layer 4 — Dependency Trees** ([`dep/README.md`](dep/README.md)): Universal Dependencies trees across multi-line sentence units (`dep/<canticle>/NN.tsv`), from which nested phrase brackets are derived at serve time (`Canto.bracketed()`, `dante-corpus text phrase`), discontinuous constituents joined by local labels `{n}`.
- **Layer 5 — Canonical Predicate-Argument Skeleton** ([`skel/README.md`](skel/README.md), [`skel/ARCHITECTURE.md`](skel/ARCHITECTURE.md), [`skel/RULES.md`](skel/RULES.md), [`skel/RULES-ja.md`](skel/RULES-ja.md)): Canonicalized predicate ↔ argument tuples (`skel/<canticle>/NN.tsv`) combining deterministic UD/case derivation with resolved pro-drop and control subjects.
- **Entity Mention Layer** ([`entity/README.md`](entity/README.md)): Multi-line token-addressed entity mentions (`entity/<canticle>/NN.tsv`) with mention type, entity category, and canonical name, served via `Canto.entities()` and `dante-corpus text entity`.

---

## Future Direction: Morphosyntactic & Propositional Completeness

**Status (2026-12-15)**: Items 1–3 below are implemented: `morph/` is canonicalized in place ([`morph/PLAN.md`](morph/PLAN.md) Phases 1–4.1), and propositional attributes and clause links are served by `skel.proposition()` ([`skel/ARCHITECTURE.md`](skel/ARCHITECTURE.md) §2).

`dante-corpus` intentionally stops short of generating full abstract semantic representations such as **AMR** or **UNL** (which require interpretive word-sense disambiguation, deep thematic role mapping, and discourse-wide coreference graphs). At the same time, bare predicate-argument token coordinates (`skel/`) alone omit inflectional and clausal operators that downstream translation (especially into morphologically rich target languages such as Dravidian languages) and knowledge-graph extraction require.

To supply everything grammatically determined by the Italian text without crossing into open-ended interpretation — and **without introducing redundant sibling TSV annexes** that duplicate existing columns — future evolution splits cleanly between **in-place Layer-2 refinement** for single-token features and **serve-time Layer-5 derivation** for multi-token/clausal operators:

1. **In-Place Layer-2 (`morph/`) Canonicalization** (see [`morph/PLAN.md`](morph/PLAN.md))
   - Refine `morph/<canticle>/NN.tsv` directly in place (preserving its 9-column schema as the single source of truth rather than splitting verb inflection into a separate annex like [`case/`](case/README.md)).
   - Complete the deferred *measure-then-freeze* closure of `pos`, `mood`, and `tense`, enforcing closed, orthogonal vocabularies in `morph --check` alongside `gender`, `number`, and `person`, and filling all missing non-finite verb tags (`infinitive`, `participle`, `gerund`).
   - Standardize **fused tokens** (`verb+pronoun`, etc.) so stored `MorphRow` inflectional columns always record the **host head's** features (leaving `person` empty on non-finite verbs), while closed-class enclitic person/number/gender features are derived deterministically at runtime from decomposed `+clitic` lemmas in `MorphRow.lemma` and [`case/`](case/README.md).
2. **Predicate-Level Propositional Attributes on `skel/` (Separated as Serve-Time Derivations)**
   - Keep multi-token grammatical operators out of `morph/*.tsv` and derive them deterministically on demand in `dante_corpus/skel/` from `morph/` + `dep/` + `case/` (zero new TSV artifacts):
     - **Composite tense, mood & aspect**: Combining auxiliaries and copulas (`aux`, `aux:pass`, `cop`) with lexical heads (e.g., pluperfect, compound past, periphrastic passive).
     - **Grammatical voice**: Distinguishing active, periphrastic passive (`aux:pass`), impersonal/passive `si`, and reflexive/pronominal voice (`case=reflexive`).
     - **Polarity (negation)**: Attaching clausal negation (`non`, `né`, negative arguments) from Layer-4 dependents so consumers know immediately whether a proposition is affirmed or negated.
3. **Inter-Clausal Connective Linkage (Separated as Serve-Time Derivations)**
   - Surface non-complement clausal links already encoded in Layer 4 (`advcl` edges paired with their subordinating `mark` tokens such as causal *ché/perché*, temporal *quando/mentre*, conditional *se*, purpose *acciò che*, and `parataxis`) alongside `skel/` propositions, providing deterministic clause-to-clause structure for translation and knowledge-graph pipelines without inventing speculative discourse labels.

---

## Consumer Responsibilities (Out of Scope for the Base Corpus)

To keep `dante-corpus` reproducible and strictly text-grounded, open-ended semantic and interpretive tasks remain downstream:
- **Full AMR / UNL semantic-graph abstraction** (lexical sense / PropBank frame disambiguation and deep thematic roles such as `Agent`/`Theme` abstracted across voice alternations).
- **Discourse-wide pronominal & zero-subject coreference chains** (linking every bare `io`, `tu`, `lui`, or `∅` across scenes to narrative speakers).
- **Closed knowledge-graph relation ontologies** and allegorical/theological commentary framing.
- **Target-language translation alignment** (e.g., Dravidian, English, or Japanese rendering choices).

---

## Future Direction: Bracket Anomaly Census

Phrase bracketing is the structural coherence check of the layer stack ([`ARCHITECTURE.md`](ARCHITECTURE.md) §3.5). [`dep/bracket_census.py`](dep/bracket_census.py) counts bracket anomalies; each finding is fixed as a pattern in the owning layer's `CORRECTIONS.md`, and a convention driven to zero becomes a soft check there. Splits that hyperbaton explains are the poem's own word order and stay out of the count. It is a report, not a gate, because what it still lists is mostly legitimate.

- **Done (2026-12-16)**: chained coordination flattened ([`dep/CORRECTIONS.md`](dep/CORRECTIONS.md) pattern 15); coordinators on their own conjunct, same-relation sisters coordinated (pattern 16, with `dep.py` soft checks); remnants of gapped conjuncts as `orphan` (pattern 17, 17 of 29 cut coordinators); prepositions before their nominal (pattern 18, soft check); the first conjunct as head (pattern 19, 104 → 3 backward `conj`), with Layer-2 clitic fixes and skel `D15` backward gapping. The residue read position by position: 12 cut coordinators, 3 cut prepositions, 1 backward `conj` and 5 lines with overlapping gaps were mis-parses (pattern 21; the cut function words now a soft check); the census no longer counts a displacement passed down to a nested constituent (overlapping gaps 132 → 65); the 2 backward `conj` across a quote edge and 11 more narration sentences hung on a quote: one root per sentence on each side of a quote edge the parse unit starts inside (pattern 22, with the `dep.py` root check reading quote contexts). Skel `D15` reads a gapped conjunct hung on the argument it parallels (11 elided clauses that had no arguments) and pairs remnants by kind rather than only by position ([`skel/CORRECTIONS.md`](skel/CORRECTIONS.md) §17), so pattern 17's shape no longer needs the UD promotion. Non-finite verbs as `advmod` (24 gerunds, 3 participles, 2 infinitives, 3 finite forms) were read as clauses, `advcl`, or re-attached (pattern 24, with a `dep.py` soft check). Verbs as `nsubj` (117 infinitives, 3 participles, 16 finite forms) are clausal subjects, `csubj` (pattern 25, with a `dep.py` soft check), and four *e'* tagged *essere* are the pronoun *egli*. Verbs in `obj`, `obl` and `nmod` slots (180 infinitives, 28 infinitives as `xcomp` of a noun, 63 finite verbs, participles and gerunds) head clauses, `ccomp`/`xcomp`/`advcl`/`acl` (pattern 26, with a `dep.py` soft check); `D2` 186 → 32. Verbs as `appos`, `attr`, or `amod` with an argument head clauses too, `acl`/`advcl`/`ccomp` (pattern 27, with a `dep.py` soft check); `D2` 32 → 13, the rest `orphan` remnants and unlike coordination. Noun-phrase spans headed by a finite verb, mostly proposed before Layer 2 retagged their head, are removed, narrowed or re-headed ([`np/CORRECTIONS.md`](np/CORRECTIONS.md) pattern 18, with an `np.py` soft check), exposing *suppe*, *temon*, *mitrio* and *il* as mistagged (morph pattern 24); `skel.py --check` now sees a sentinel left beside predicate rows. Noun-phrase spans headed by a bare infinitive (351, every one a clause in Layer 4) are removed; an infinitive heads an NP only with an article, possessive, adjective or numeral on it (np pattern 19, with a `dep.py` soft check, `np_head_violations`). An audit of the stored skeleton against `derive` past `--check` synced 29 roles `--check` accepts under either label and four stored predicates `derive` does not propose ([`skel/CORRECTIONS.md`](skel/CORRECTIONS.md) §24), exposing *lontana* as a verb (morph pattern 26). Prepositions on infinitives were `case` 471 and `mark` 318 for one construction: 450 on bare infinitives are now `mark`, those on substantivized ones `case` (dep pattern 31, with a `dep.py` soft check). The unregistered divergence exemptions of `--check` were inventoried: about 45 that accepted nothing were removed, eight more after syncing the stored rows they admitted to `derive` (52 cantos, +19/−71 rows), and the gapped-clause exemptions stay until `D15` is fixed ([`skel/CORRECTIONS.md`](skel/CORRECTIONS.md) §26). The last seven were then resolved: `D15` gives a backward-gapped clause's remnants only to the predicate supplying its verb, four Layer-4 parses with two subjects were fixed (dep pattern 32), and the role and auxiliary normalizations went with their single rows; `--check` now accepts a divergence only for the unstored argumentless predicate (§27). Stored rows cite a coordinated argument by its head as `derive` does (237 conjunct citations dropped or re-keyed, two reparses in dep pattern 33), and `skel.arg_conjuncts()` serves the other members (§28). `S1`, `S4` and the coordination-head match accept a stored subject only where Layer 2 lets it agree with the verb: 41 refused under `∅` (vocative addressees and quoting speakers on imperatives among them) and 129 inherited onto a coordinated verb of another person were synced or traced to Layer 2, and the 28 disagreements left over exposed Layer-2 person/number errors (morph pattern 27) and objects parsed as subjects (dep pattern 34) (§29). Roles that agree with `derive` were then read against `case/` and against prepositions on `nsubj`/`obj`: 8 vocative pronouns that agree with their verb, 5 locative *ci* as arguments and about 50 prepositional complements or subjects (*ricorditi di me*, *offende a Dio*, *ne l'uno è più colpa*) were Layer-4 errors (dep pattern 35), exposing *de'* as the verb *deve* and *co* as *capo* (morph pattern 28) and 17 `case/` values (case pattern 24); the stored rows were synced (§30). The 37 stored subjects whose `case/` value is dative or ablative were read one by one: most are free relatives, clitics on clausal subjects and dative causees; four Layer-4 parses (dep pattern 36), six `case/` values (case pattern 25) and one stored subject were wrong, and `D16` reads a prepositional pronoun remnant (*teco*) as an oblique (§31).
- **Remaining**: *Purg.* 10:60 *l'altro 'Sì, canta'* (a finite remnant with no clausal slot); 65 lines with overlapping gaps, read once and taken as hyperbaton (*Purg.* 16:89 *salvo che, mossa da lieto fattore, … torna* and *Purg.* 30:88 keep a depictive participle on the subject across the verb's own dependents).

---

## Future Direction: Downstream Verification Loop (Concept)

The layer `--check` gates prove format and cross-layer consistency, not correctness: a row can be well-formed and consistent with every other layer and still be wrong (relative `cui` filed as a plain `pronoun` passed all gates until a per-lemma survey found it; [`morph/CORRECTIONS.md`](morph/CORRECTIONS.md) pattern 14). Correctness needs a reading of the analysis as meaning.

- **`skel/` as a lightweight formalization**: Short of AMR/UNL (above), `skel/` tuples with their serve-time propositional attributes (`skel.proposition()`: tense/mood/aspect, voice, polarity, clause links) are the corpus's simplified formal representation of each proposition. They are the surface to verify, since an error in any lower layer (`pos`, attachment, role, voice) surfaces there.
- **Verification belongs downstream**: Rendering `skel/` mechanically into English and judging whether the result makes sense is the intended check. It is not built here, and it is not judged against the existing translations, which already consume `dante-corpus` — scoring the corpus against them would be circular. A separate verification project attached to the translation side renders and judges, and feeds its findings back.
- **Feedback contract**: A finding names the position (`canticle canto:line.token`), the layer, and the phenomenon, so it enters a layer's `CORRECTIONS.md` as a pattern rather than as a one-off spot fix, and it carries the content hashes of the cantos it read (`Canto.hashes()`, `dante-corpus hash`) so findings against an older artifact can be told apart from open ones. Any reference translation the verifier uses is a readout, never a target for the rules.
- **This repository's side**: Keep `skel/` and `skel.proposition()` stable and served through the API and CLI (`dante-corpus text skel --format json`); the English renderer, its lemma glossary and the judging stay in the verification project.

---

## Standing Engineering Disciplines

- **Canonical Output First**: Rules exist to define and enforce a clean, uniform representation for downstream consumers — never to hide duplicate, missing, or contradictory output behind permissive checker exceptions.
- **0-Violation Regression Gate**: Every refactoring or corpus update must pass all layer `--check` gates (`0 hard / 0 soft`) and the full `uv run pytest` suite. `--check --strict` (what `make check` runs) exits non-zero on soft violations too.
- **Hard vs. Soft**: A check with no room for interpretation, decidable within its own layer (alignment, coordinates, tree shape, closed vocabularies, the morph feature matrix), is hard: a model's output that fails it is never stored. A convention adopted case by case, or one that has exceptions or reads another layer's judgement (dep patterns, the skeleton's divergence from `derive`, the pronoun lemma convention), is soft (`tag`). Closed vocabularies were soft while they were being measured; once frozen, they became hard (`vocab`, morph `feature`, entity `canonical`; case's `tag` was already counted as hard and is now `vocab`).
- **Verified Documentation**: Every rule registered in `dante_corpus/skel/registry.py` must be wired in code, measured by actual firing count, and illustrated in `skel/RULES.md` / `skel/RULES-ja.md` using verified corpus citations extracted from the source text.
- **Cross-Layer Hygiene**: Upstream fixes in `morph/`, `case/`, `np/`, or `dep/` are recorded in each layer's `CORRECTIONS.md` and applied via token-asserting scripts with strict `\n` line endings.
