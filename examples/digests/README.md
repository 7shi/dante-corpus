# Scene Digests

A retelling in a few sentences, in English and Japanese, for every [scene](../../docs/SCENES.md) of the *Divina Commedia*.
The scene boundaries, figures, speakers and events are computed by the corpus (`Canto.scenes()`); the model only writes the retelling.

## Usage

From the repository root:

```bash
uv run python -m examples.digests inferno 1 --show              # print prompts without calling a model
uv run python -m examples.digests inferno,purgatorio 1-5 -m ollama:gemma4:31b-it-qat
uv run python -m examples.digests -m ollama:gemma4:31b-it-qat   # all 100 cantos (default: all all)
```

With [Makefile](Makefile) (uses the model in [`model.mk`](../../model.mk)):

```bash
make -C examples/digests                                        # show usage
make -C examples/digests show CANTICLE=inferno CANTO=1
make -C examples/digests build                                  # all 100 cantos (CANTICLE=all CANTO=all)
make -C examples/digests build CANTICLE=inferno,purgatorio CANTO=1-10,12
```

## Output format

The JSONL files in `inferno/`, `purgatorio/`, and `paradiso/` were generated with GPT-6 Luna (`gpt-6-luna`) and have not been hand-edited.

Results are written directly to `examples/digests/<canticle>/<NN>.jsonl` (override with `--out`), appending one JSON object per scene as soon
as it settles:

```json
{"lines": [1, 12], "en": "...", "ja": "...", "asked": "..."}
```

- `lines`: `[first, last]` verse numbers of the scene.
- `en`, `ja`: model retelling with every name in brackets (e.g. `[Dante]`, `[Virgilio]`).
- `asked`: SHA-256 digest of the model name, prompt digest, and rendered user prompt.

An interrupted run resumes from the existing JSONL files. A scene is asked again only if its verses, its analysis, the prompt or the model have
changed (or with `--force`).

## How it works

- **One call per scene**, passing the Italian verses, `SceneView.names`, and `str(scene)` using [`PROMPT.md`](PROMPT.md).
- **Line-oriented answers** (`en:`, `ja:`) parsed by `dante_corpus.harness.FieldAdapter`, which local models handle more reliably than JSON.
- **Bracketed name check** ([`__main__.py`](__main__.py)): every name must be enclosed in brackets in its exact Italian spelling from
  `SceneView.names`, in both `en` and `ja`. A bracketed name not in the scene, or a line with no bracketed name at all, is sent back for
  correction. This catches out-of-scene names and spelling drift, though it cannot detect an unbracketed name or a wrong statement about someone
  who is present.
- Retries, progress bar, JSONL persistence, logs (`tmp/examples/digests.log`) and usage tracking come from the [harness](../../docs/HARNESS.md).
