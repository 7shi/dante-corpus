# Scene Titles and Summaries

A title (at most ten words) and a one-sentence summary in English and Japanese for every [scene](../../docs/SCENES.md) of the *Divina Commedia*.
The scene boundaries, figures, speakers and events are computed by the corpus (`Canto.scenes()`); the model only writes the text.

## Usage

From the repository root:

```bash
uv run python -m examples.scenes inferno 1 --show               # print prompts without calling a model
uv run python -m examples.scenes inferno,purgatorio 1-5 -m ollama:gemma4:31b-it-qat
uv run python -m examples.scenes -m ollama:gemma4:31b-it-qat    # all 100 cantos (default: all all)
```

With [Makefile](Makefile) (uses the model in [`model.mk`](../../model.mk)):

```bash
make -C examples/scenes                                         # show usage
make -C examples/scenes show CANTICLE=inferno CANTO=1
make -C examples/scenes build                                   # all 100 cantos (CANTICLE=all CANTO=all)
make -C examples/scenes build CANTICLE=inferno,purgatorio CANTO=1-10,12
```

## Output format

The JSONL files in `inferno/`, `purgatorio/`, and `paradiso/` were generated with GPT-6 Luna (`gpt-6-luna`) and have not been hand-edited.

Results are written directly to `examples/scenes/<canticle>/<NN>.jsonl` (override with `--out`), appending one JSON object per scene as soon as
it settles:

```json
{"lines": [1, 12], "title_en": "...", "title_ja": "...", "summary_en": "...", "summary_ja": "...", "asked": "..."}
```

- `lines`: `[first, last]` verse numbers of the scene.
- `title_en`, `title_ja`, `summary_en`, `summary_ja`: model output.
- `asked`: SHA-256 digest of the model name, prompt digest, and rendered user prompt.

An interrupted run resumes from the existing JSONL files. A scene is asked again only if its verses, its analysis, the prompt or the model have
changed (or with `--force`).

## How it works

- **One call per scene**, passing the Italian verses, `SceneView.names`, and `str(scene)` using [`PROMPT.md`](PROMPT.md).
- **Line-oriented answers** (`title_en:`, `title_ja:`, `summary_en:`, `summary_ja:`) parsed by `dante_corpus.harness.FieldAdapter`, which local
  models handle more reliably than JSON.
- **Name spelling check** ([`__main__.py`](__main__.py)): names from `SceneView.names` keep their Italian spelling in Japanese too. An answer
  whose `title_ja` or `summary_ja` omits a name present in the corresponding English line is sent back for correction.
- Retries, progress bar, JSONL persistence, logs (`tmp/examples/scenes.log`) and usage tracking come from the [harness](../../docs/HARNESS.md).
