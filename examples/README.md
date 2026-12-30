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

## Samples

[Titles](scenes/sample/titles-inferno-01.md) and [digest](scenes/sample/digest-inferno-01.md) of *Inf.* 1, as `google:gemma-4-31b-it` wrote them on
2026-12-31. Every scene passed the checks at the first try, in about three and eight minutes. They were read against the verse and not corrected. Who is meant is
right throughout but for one reversal, and what is wrong shows what the checks cannot find:

| Verse | The digest says | The verse says |
|---|---|---|
| 30 | the lower foot was always firm | the firm foot was always the lower |
| 135 | those who make Virgilio so sad | those whom he makes out to be so sad; the analysis it was given has this right |

The titles say that Virgilio *agrees* to guide Dante, but he offers it (113) before he is asked (130). The English ones call the *Lonza* a leopard.

## How they are made

- **One call for one scene**, with its verses and what `Canto.scenes()` says of it. The prompts are in [`TITLES.md`](scenes/TITLES.md) and
  [`DIGEST.md`](scenes/DIGEST.md).
- **The answer is a few lines** such as `en: ...`, which local models manage better than JSON.
- **Names keep their Italian spelling**, in Japanese too. `titles.py` sends back an answer whose Japanese lacks a name that the English has.
- **The digest puts names in brackets**, and a name that is not in the scene is sent back. This does not find a name without brackets, nor a
  wrong statement about somebody who is there.
- Retries, progress and logs come from the [harness](../docs/HARNESS.md).
