# proper_noun — Standalone Proper-Noun Extraction

`proper_noun.py` extracts **literal proper nouns** from Dante's *Divina Commedia* line by line via an LLM (`llm7shi`), writing one variable-length TSV per canto under `proper_noun/<canticle>/NN.tsv`.

> **Note**: For token-addressed, multi-line entity mentions integrated into the `dante_corpus` SDK/CLI (covering proper nouns, periphrases, and demonyms), see [`../entity/README.md`](../entity/README.md).

## Scope & Validation

- **Literal proper nouns only**: Collects people, deities, mythological/biblical figures, peoples/factions, places, stars/planets, and work titles; excludes periphrases/epithets (`il maestro`, `colui che ...`) and ordinary capitalized nouns.
- **Verbatim substring check**: Every extracted noun must appear verbatim in its Italian source line (case and apostrophe variants tolerated). Malformed rows or hallucinations trigger `BlockClient.should_retry`.
- **Conventions**: Demonyms count as peoples, including one naming a person (`Tosco`, `Guasco`). The lowercase common nouns `sole`/`sol`, `luna`, `terra`, `ciel`, `inferno`/`'nferno`, `purgatorio`, `paradiso`, `limbo`, `empireo` are excluded; a capitalized `Sol`/`Sole`/`Terra` is kept. A name with `da`/`de'`/`di` stays one entry (`Opizzo da Esti`, `Campo di Siena`), while an epithet (`Simon mago` → `Simon`), a periphrasis (`Figliuol di Dio` → `Dio`), and a leading article (`l'Eneïda` → `Eneïda`) are left out.
- **Resumable TSV output**: Each processed line has a row (`<line>\tNoun1\tNoun2...`, or bare `<line>` if none). Reruns request only lines missing from `<NN>.tsv`, keeping rows sorted by line number; `<NN>.log` records the run trace (gitignored).

## Provenance of the Committed Data

The committed `<canticle>/NN.tsv` merges two full runs: `ollama:gemma4:31b-it-qat` (assumed; the original run left no model record) and `strata:iq3_s` (Qwen3.8-Flash-Next). A name both runs give on the same line is kept, except for the excluded common nouns above. Each name only one run gives, and each removed agreed name, has a row in [`review.tsv`](review.tsv) (`loc`, `source` = `gemma4` / `qwen3.8fn` / `both`, `name`, `action` = `keep` / `drop`, `note`). The two raw runs are not kept.

## Usage

```bash
uv run proper_noun/proper_noun.py -m openai:gpt-5.6-terra -b 30 inferno -c 1-2
```

Options:
- Positional: one or more canticles (`inferno`, `purgatorio`, `paradiso`)
- `-c`/`--canto`: canto spec (`N`, `N-M`, `N-`, `-M`, or comma-separated mix; omit for all)
- `-m`/`--model`: `llm7shi` model (`ollama:`, `google:`, or `openai:` prefix)
- `-b`/`--block-size` (default `3`), `--temperature` (default `1.0`), `--think`, `--test`
- `-o`/`--out-dir`: directory holding `<canticle>/<NN>.tsv` (default `proper_noun/`); point it elsewhere for a comparison run, e.g. `-o proper_noun/qwen3.8fn`, since a rerun only asks about lines missing from the existing TSVs

Requires `dante_corpus`, `llm7shi` (with `statusline` extra; see [`STATUSLINE.md`](STATUSLINE.md)), and a configured LLM backend. Runs on `dante_corpus.harness` (see [`../HARNESS.md`](../HARNESS.md)).
