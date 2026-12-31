# Examples

What can be built on the corpus with a model. The corpus settles where each [scene](../docs/SCENES.md) lies, who is there, who speaks and
who does what; the model only writes. Nothing in the corpus depends on these examples.

| Directory | Output per scene |
|---|---|
| [`scenes/`](scenes/README.md) | Title and one-sentence summary in English and Japanese (`<canticle>/<NN>.jsonl`) |
| [`digests/`](digests/README.md) | Retelling in a few sentences in English and Japanese (`<canticle>/<NN>.jsonl`) |

Each example lives in its own directory with a `PROMPT.md`, `__main__.py`, `Makefile`, and its generated JSONL files under
`inferno/`, `purgatorio/`, and `paradiso/` (generated with GPT-6 Luna). Both use `dante_corpus.harness.FieldAdapter` for `label: text`
parsing, retries, progress, logging, and resume.
