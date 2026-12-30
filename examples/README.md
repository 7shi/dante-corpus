# Examples

What can be built on the corpus with a model. The corpus settles where a scene lies, who is there, who speaks and who does what; the model
only writes. Nothing in the corpus depends on these examples.

| Example | What the model writes for each [scene](../docs/SCENES.md) |
|---|---|
| [`scenes/titles.py`](scenes/titles.py) | a title and a one-sentence summary, in English and Japanese |
| [`scenes/digest.py`](scenes/digest.py) | a retelling in a few sentences, in English and Japanese |

```bash
uv run python -m examples.scenes.digest inferno 1 --show              # what the model would be given; no model needed
uv run python -m examples.scenes.digest inferno 1 -m ollama:gemma4:31b-it-qat
make -C examples/scenes titles CANTICLE=inferno CANTO=1-10,12       # with the model of model.mk
```

The result is written to `tmp/examples/` as `NN.json` and `NN.md` after every scene. A run that was interrupted goes on where it stopped, and a scene is
asked again only if its verses, its analysis, the prompt or the model have changed.

How they are made, as a pattern for others:

- **One call for one scene**, with its verses and what `Canto.scenes()` says of it. The prompts are in [`TITLES.md`](scenes/TITLES.md) and
  [`DIGEST.md`](scenes/DIGEST.md).
- **The answer is a few lines** such as `en: ...`, which local models manage better than JSON.
- **The digest puts names in brackets**, and a name that is not in the scene is sent back. This does not find a name without brackets, nor a
  wrong statement about somebody who is there.
- Retries, progress and logs come from the [harness](../docs/HARNESS.md).
