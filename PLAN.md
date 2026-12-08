# Dante Corpus: Grammatical Analysis & Entity Extraction Architecture Plan

## Goal & Scope

`dante-corpus` is the queryable corpus package for Dante's *Divina Commedia*, designed as a direct foundation for **translation** (e.g., `dante-dravidian`) and **literary/structural interpretation** (e.g., `dante-analyze`).

Rather than forcing downstream projects to re-derive Italian morphosyntax, argument structure, or named/periphrastic entities in their own prompts, `dante-corpus` computes, normalizes, validates, and serves two unified pillars across all 100 cantos:

1. **Canonical Grammatical Analysis Stack** (`Line.tokens`, `quotes/`, `morph/`, `case/`, `np/`, `dep/`, `skel/`)
   - Normalized, self-consistent morphological, syntactic, and predicate-argument representations with **0 hard / 0 soft violations** across all 100 cantos.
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
- **Layer 4 — Dependency Trees** ([`dep/README.md`](dep/README.md)): Universal Dependencies trees across multi-line sentence units (`dep/<canticle>/NN.tsv`).
- **Layer 5 — Canonical Predicate-Argument Skeleton** ([`skel/README.md`](skel/README.md), [`skel/ARCHITECTURE.md`](skel/ARCHITECTURE.md), [`skel/RULES.md`](skel/RULES.md), [`skel/RULES-ja.md`](skel/RULES-ja.md)): Canonicalized predicate ↔ argument tuples (`skel/<canticle>/NN.tsv`) combining deterministic UD/case derivation with resolved pro-drop and control subjects.
- **Entity Mention Layer** ([`entity/README.md`](entity/README.md)): Multi-line token-addressed entity mentions (`entity/<canticle>/NN.tsv`) with mention type, entity category, and canonical name, served via `Canto.entities()` and `dante-corpus text entity`.

---

## Consumer Responsibilities (Out of Scope for the Base Corpus)

To keep `dante-corpus` reproducible and text-grounded, open-ended interpretive tasks remain downstream:
- **Full pronominal & zero-subject coreference chains** (linking every bare `io`, `tu`, `lui`, or `∅` across scenes to narrative speakers).
- **Closed knowledge-graph relation ontologies** and allegorical/theological commentary framing.
- **Target-language translation alignment** (e.g., Dravidian, English, or Japanese rendering choices).

---

## Standing Engineering Disciplines

- **Canonical Output First**: Rules exist to define and enforce a clean, uniform representation for downstream consumers — never to hide duplicate, missing, or contradictory output behind permissive checker exceptions.
- **0-Violation Regression Gate**: Every refactoring or corpus update must pass all layer `--check` gates (`0 hard / 0 soft`) and the full `uv run pytest` suite.
- **Verified Documentation**: Every rule registered in `dante_corpus/skel/registry.py` must be wired in code, measured by actual firing count, and illustrated in `skel/RULES.md` / `skel/RULES-ja.md` using verified corpus citations extracted from the source text.
- **Cross-Layer Hygiene**: Upstream fixes in `morph/`, `case/`, `np/`, or `dep/` are recorded in each layer's `CORRECTIONS.md` and applied via token-asserting scripts with strict `\n` line endings.
