# np — Layer 3: Noun-Phrase Enumeration

> **Storage update** — Accepted annotations live in `annotations/`.
> Use `make check` at the project root. The per-layer generation commands
> below describe the historical workflow at `541aca1`. See the
> [retirement record](../../../redesign/RETIREMENT.md) for current tools.

Exhaustive, over-inclusive enumeration of single-line noun phrases (including nested phrases) across all 100 cantos of the *Divina Commedia*. Lists every syntactic NP candidate without making interpretive entity or coreference judgments (see [`../PLAN.md`](../../../PLAN.md)).

**Status**: Complete across all 100 cantos, verified offline at **0 hard / 0 soft** (`make -C np check`). See [`CORRECTIONS.md`](CORRECTIONS.md) for correction patterns.

## Key Design Points

- **Token-anchored, single-line spans**: Each NP is stored as 1-based `start`/`end`/`head` indices over Layer-1 tokens plus verbatim source `text`. Cross-line enjambment is intentionally rejoined at Layer 4 (`dep/`).
- **Serve-time nesting**: Parent/child tree structure and NP IDs are derived by span containment at query time rather than stored.
- **Deterministic fused-enclitic mentions (`+lemma`)**: Because Layer 1 does not split fused `verb+pronoun` tokens (e.g. `udirmi`), Layer 3 derives synthetic single-token `+lemma` spans (e.g. `+me`) deterministically from Layer 2's compound POS (`clitic_mentions()`).

## Output Format

`np/<canticle>/NN.tsv` — one tab-separated row per NP (`line  start  end  head  text`). A processed line with no NPs carries a sentinel row with `start=0`.

Example (*Inferno* 1:1–3 and fused enclitic *Purgatorio* 16:145 `udirmi`):

```tsv
line	start	end	head	text
1	2	7	2	mezzo del cammin di nostra vita
1	4	7	4	cammin di nostra vita
1	6	7	7	nostra vita
2	4	6	5	una selva oscura
3	2	4	4	la diritta via
145	7	7	7	+me
```

## Check

`--check` validates all committed artifacts offline (`dante_corpus.np.validate_line`):

- **Hard**: Contiguous Layer-1 token runs, `head` inside `[start, end]`, verbatim source substring match (or valid pronoun component in Layer 2 for `+lemma` clitic mentions), and full line coverage (or zero-NP sentinel).
- **Soft**: Content-word head POS (flagging function-word heads and finite verbs: an infinitive or participle may be substantivized, a finite verb heads a clause; a *bare* infinitive heading a span is flagged by `dep/dep.py --check`, which can see its dependents), noun/proper-noun coverage (excluding bare pronouns and tokens carrying Layer-2 `NO_NP` / `CONT_NEXT` flags), and full fused-clitic mention coverage.

## Usage

### Querying (Consumers, Zero Model Calls)

```bash
dante-corpus text np inferno 1:1-3
dante-corpus text np inferno 1:1-3 --format json
```

In Python, read the nested `NPSpan` forest via `Canto.np()`.

### Validation & Build (Build-Time Only)

```bash
make -C np check                     # validate all 100 cantos offline (0 hard / 0 soft)
make -C np fix                       # regenerate lines with soft violations

make -C np MODEL=ollama:gpt-oss
uv run np/np.py inferno [-c SPEC] [-m MODEL] [--force] [--check] [--fix-clitics] [--fix-repeats] [--fix]
```

`-c`/`--canto` accepts specs such as `1`, `11-20`, `12-`, `-20`, or comma-separated mixes (`1,3-5,11-`). Build model defaults come from [`../model.mk`](../../../model.mk).
