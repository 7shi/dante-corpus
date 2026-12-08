# proper_noun — Standalone Proper-Noun Extraction

`proper_noun.py` extracts **literal proper nouns** from Dante's *Divina Commedia* line by line via an LLM (`llm7shi`), writing one variable-length TSV per canto under `proper_noun/<canticle>/NN.tsv`.

> **Note**: For token-addressed, multi-line entity mentions integrated into the `dante_corpus` SDK/CLI (covering proper nouns, periphrases, and demonyms), see [`../entity/README.md`](../entity/README.md).

## Scope & Validation

- **Literal proper nouns only**: Collects people, deities, mythological/biblical figures, peoples/factions, places, stars/planets, and work titles; excludes periphrases/epithets (`il maestro`, `colui che ...`) and ordinary capitalized nouns.
- **Verbatim substring check**: Every extracted noun must appear verbatim in its Italian source line (case and apostrophe variants tolerated). Malformed rows or hallucinations trigger `BlockClient.should_retry`.
- **Resumable TSV output**: Each processed line has a row (`<line>\tNoun1\tNoun2...`, or bare `<line>` if none). Reruns request only lines missing from `<NN>.tsv`, keeping rows sorted by line number; `<NN>.log` records the run trace (gitignored).

## Usage

```bash
uv run proper_noun/proper_noun.py -m openai:gpt-5.6-terra -b 30 inferno -c 1-2
```

Options:
- Positional: one or more canticles (`inferno`, `purgatorio`, `paradiso`)
- `-c`/`--canto`: canto spec (`N`, `N-M`, `N-`, `-M`, or comma-separated mix; omit for all)
- `-m`/`--model`: `llm7shi` model (`ollama:`, `google:`, or `openai:` prefix)
- `-b`/`--block-size` (default `3`), `--temperature` (default `1.0`), `--think`, `--test`

Requires `dante_corpus`, `llm7shi` (with `statusline` extra; see [`STATUSLINE.md`](STATUSLINE.md)), and a configured LLM backend. Standalone utility outside the [`../ARCHITECTURE.md`](../ARCHITECTURE.md) harness lineage.
