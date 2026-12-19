# dante_corpus

Python library and CLI serving the Italian source text of Dante's *Divina Commedia*, quote trees, the frozen grammatical analysis stack (`morph/`, `case/`, `np/`, `dep/`, `skel/`), the Entity Mention Layer (`entity/`), and per-canto SHA-256 content hashes — all offline with zero model calls at query time.

---

## CLI

```bash
dante-corpus list canticles
dante-corpus list cantos <canticle>

dante-corpus text lines|tokens|morph|case|np|dep|phrase|skel|entity <canticle> <reference> [--format text|json]
dante-corpus quote show <canticle> <canto> [--format xml|json]
dante-corpus canto show <canticle> <canto> [--format text|json]
dante-corpus hash <canticle> <canto> [--format text|json]
```

`<reference>` accepts a canto number or line range (`1`, `1:1-12`).

```bash
dante-corpus text morph  inferno 1:1-2
dante-corpus text phrase inferno 1:1-3
dante-corpus text skel   inferno 1:67-78
dante-corpus text entity inferno 1:70-78 --format json
dante-corpus hash        inferno 1
```

---

## Directory Layout

```text
src/       <canticle>/NN.txt    Italian source lines (one line per file line)
quotes/    <canticle>.xml       Speech-quote tree (see quotes/README.md)
morph/     <canticle>/NN.tsv    Layer 2: per-token morphology + lemma (see morph/README.md)
case/      <canticle>/NN.tsv    Layer-2 annex: pronoun case, sparse (see case/README.md)
np/        <canticle>/NN.tsv    Layer 3: single-line noun phrases (see np/README.md)
dep/       <canticle>/NN.tsv    Layer 4: UD dependency trees (see dep/README.md)
skel/      <canticle>/NN.tsv    Layer 5: canonical predicate-argument skeleton (see skel/README.md)
entity/    <canticle>/NN.tsv    Entity mentions: proper nouns, periphrases, demonyms (see entity/README.md)
```

---

## Public API

### Corpus Access & Canto Selection (`api.py`)

```python
canticles() -> tuple[str, ...]
cantos(canticle: str) -> tuple[int, ...]
canto(canticle: str, number: int) -> Canto
ref(spec: str) -> tuple[Line, ...]        # e.g. "inferno 1:1-12"
```

Shared `-c`/`--canto` selection helpers for build drivers: `CANTO_SPEC_HELP`, `parse_canto_spec(spec)`, `select_cantos(canticle, spec)`, and `check_canto_spec(canticles, spec)`.

### `Canto` Methods

```python
c = canto("inferno", 1)
c.line(number) -> Line
c.lines(start=1, end=None) -> tuple[Line, ...]
c.quotes()   -> tuple[QuoteSpan, ...]
c.morph()    -> dict[int, tuple[MorphRow, ...]]
c.case()     -> dict[int, tuple[CaseRow, ...]]
c.np()       -> tuple[NPSpan, ...]
c.dep()      -> dict[int, tuple[DepRow, ...]]
c.phrases()  -> tuple[Phrase, ...]         # serve-time, from dep/ (+ morph/)
c.bracketed() -> dict[int, str]           # line -> text with nested brackets
c.skel()     -> tuple[SkelTuple, ...]
c.entities() -> tuple[EntityMention, ...]
c.hashes()   -> dict[str, str]            # layer -> sha256
```

### Core Data Types

All of them, and `SkelArg`, are importable from the package root (`from dante_corpus import DepRow, SkelTuple`).

| Type | Module | Fields / Notes |
| :--- | :--- | :--- |
| `Line` | `api.py` | `no`, `text`, cached `tokens` (alpha-only Layer-1 tokens) |
| `QuoteSpan` | `quotes.py` | `quote_id`, `start_line`, `end_line`, `start_col`, `end_col`, `marker`, `head`, nested `children` |
| `MorphRow` | `morph.py` | `word`, `lemma`, `pos`, `gender`, `number`, `person`, `tense`, `mood`, `note` (closed vocabularies: `CLOSED_ATOMIC_POS`, `MOOD_TENSES`; helpers: `feature_violations`, `pronoun_lemma_violations`, `is_verbal`, `clitic_features` — an enclitic's person/number/gender from its lemma component) |
| `CaseRow` | `case.py` | `line`, `token`, `word`, `case` (helpers: `scope_slots`, `case_index`) |
| `NPSpan` | `np.py` | `line`, `start`, `end`, `head`, `text`, serve-time `np_id`, nested `children` |
| `DepRow` | `dep.py` | `line`, `token`, `word`, `deprel`, `head_line`, `head_token` (helpers: `index`, `np_role`) |
| `Phrase` | `phrase.py` | `kind` (`verbal`/`dependent`), `deprel`, `head`, `tokens`, `pieces` (contiguous runs; several when discontinuous); `bracket()` renders them (see Phrase Bracketing below) |
| `SkelTuple` / `SkelArg` | `skel/` | `line`, `token`, `word`, `skel_id`, `args` (helpers: `antecedent`, `pro_drop_features`, `arg_conjuncts`, `proposition`, `arg_np`, `arg_entity`, `derive_unit`, `canonicalize_unit`) |
| `EntityMention` | `entity.py` | `start_line`, `start_token`, `end_line`, `end_token`, `text`, `mention_type`, `category`, `canonical` |

### Phrase Bracketing (`phrase.py`)

`Canto.phrases()` / `Canto.bracketed()` / `dante-corpus text phrase` read nested constituents off the `dep/` tree at serve time (no artifact; `morph/` only tells verbal heads apart). Under a clause head every dependent is bracketed, even a single word, and the head with its `aux`/`aux:pass`/`cop` forms one verbal constituent; under a nominal head `case`/`det` and single-word modifiers stay bare; `mark`/`cc` stay bare everywhere; the sentence unit itself is not bracketed.

```text
1: (Nel mezzo (del cammin (di nostra vita)))
2: (mi) (ritrovai) (per una selva oscura),
3: (ché (la diritta via) (era smarrita)).
```

A constituent interrupted by another (hyperbaton) is split into pieces joined by local labels, as in an assembler: a piece that continues ends with `{n}` before its `)`, and the continuation starts with the same `{n}` after its `(`, so `(foo {0}) (bar) ({0} baz)` reads `(foo baz) (bar)`. A label is the smallest number not held by another pending continuation, so it grows past 0 only while gaps overlap:

```text
13: Ma (poi) (ch'(i') (fui {0}) (al piè (d'un colle)) ({0} giunto),
19: (Allor) (fu {0}) (la paura {1}) (un poco) ({0} queta),
```

Labels are allocated over the whole canto, so a line range may show brackets opened or closed outside it. The source's own parentheses (*Purg.* 14:108, 16:144, 32:14–15) are shown as `[` `]`. `--format json` gives `{"lines": [{"no", "bracketed"}], "phrases": [Phrase.to_dict()]}`.

### Hashes & Tokenizer (`hashes.py`, `tokenizer.py`)

- `hashes.py`: `LAYERS = ("text", "morph", "np", "dep", "skel", "case", "entity", "quotes")`, `artifact_path()`, `artifact_bytes()`, `artifact_hash()`, `canto_hashes()`. A `quotes` hash covers only the canto's `<canto n="N">` element of the canticle XML.
- `tokenizer.py`: `tokenize(text)` (keeps trailing apostrophes with preceding token, leading apostrophes with following token) and `has_alpha(text)`.

---

## Generic LLM Execution Framework (`harness/`)

`dante_corpus.harness` is a self-contained, corpus-agnostic LLM-in-the-loop execution framework (enforced to import nothing else from `dante_corpus` by `tests/test_harness_boundary.py`). Layer build drivers declare prompts in `PROMPT.md`, plug in a `LayerAdapter`, and run through `CorpusRunner` + `add_harness_args` to inherit all standing patterns automatically (stateful `llm7shi` Client, structured `<verdict>` retry loop, `HarnessStatusLine`, per-unit durability, resume from the layer's own artifacts, streaming JSONL logs, `RunReport`, and `StubGenerate` deterministic testing); see `dante_corpus/harness/__init__.py` and [`../HARNESS.md`](../HARNESS.md).

## Reading staged JSONL

During migration the default source for annotations remains the six TSV
layers. To read a [staged tree](../redesign/MIGRATION.md), point at the
directory containing `inferno/`, `purgatorio/` and `paradiso/`. Place the
global CLI option before the command.

```bash
uv run dante-corpus --annotation-root tmp/migration-first/annotations text skel paradiso 20:103-105
uv run dante-corpus --annotation-root tmp/migration-first/annotations hash paradiso 20 --format json
```

```python
from pathlib import Path
from dante_corpus import canto, hashes

root = Path("tmp/migration-first/annotations")
c = canto("paradiso", 20, annotation_root=root)
assert c.hashes() == hashes.canto_hashes("paradiso", 20, annotation_root=root)
print(c.dep()[105][0])
```

A JSONL-backed canto pins its six annotation views to the version read
when opened. Open another canto object to see later file changes. Missing
or invalid snapshots raise an error. Text and quote data still come from
the normal source directories.

The optional `annotation_root` keyword also applies to `artifact_bytes`,
`artifact_hash` and `canto_hashes`. Each annotation hash covers the same
TSV byte stream as before, including ordering and layout. For physical
paths, `hashes.artifact_path` still addresses legacy artifacts and
`AnnotationStore(root).path(canticle, number)` addresses the JSONL file.

## Checking staged JSONL

Select the complete tree, a canticle or specific cantos. The explicit
root is required during migration. The command checks the source alignment
and all six annotation views without falling back to TSV files. Missing,
unreadable or invalid cantos produce diagnostics and a nonzero exit status.

```bash
uv run dante-corpus --annotation-root tmp/migration-first/annotations check
uv run dante-corpus --annotation-root tmp/migration-first/annotations check inferno -c 1-3
```
