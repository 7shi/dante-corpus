# dante-corpus

Query and edit the Italian text of Dante’s *Divina Commedia*. All 100
cantos have reviewed annotations for morphology, pronoun case, dependency
syntax, noun phrases, predicate arguments, entity mentions and coreference:
who or what each word stands for, and who speaks to whom. Each canto
has one accepted [token file](annotations/inferno/01.jsonl).

From these, rules derive further views without a model: phrases,
[events](docs/EVENTS.md) with the contexts they hold in, a
[graph of the figures](docs/GRAPH.md) of the poem, and who is on stage.
With two small tables of a reader they also follow the journey and cut each
canto into [scenes](docs/SCENES.md).

## First checkout

Use Python 3.10 or later, uv, Make and wget. Run from the repository root
on a POSIX system.

```bash
uv sync --locked
make
make check
uv run pytest -q
```

The first build downloads [Project Gutenberg ebook 1000](https://www.gutenberg.org/ebooks/1000)
to `src/pg1000.txt` if absent. It splits the text into cantos and builds
the nested speech records in `quotes/`. With dependencies installed and
that file cached, the same commands work offline. No API key is needed.
The accepted `annotations/` files are tracked in Git and survive a rebuild.

## Read a passage

```bash
uv run dante-corpus text lines paradiso 20:103-105
uv run dante-corpus text skel paradiso 20:103-105
uv run dante-corpus text entity inferno 1:74 --format json
uv run dante-corpus text coref inferno 5:100-107
uv run dante-corpus text events inferno 13:103-108
uv run dante-corpus text graph inferno 5 --figure Francesca
uv run dante-corpus text scenes inferno 8:41
uv run dante-corpus text proper-noun inferno 1 --format tsv
uv run dante-corpus graph --figure Ulisse
uv run dante-corpus hash paradiso 20
```

```python
from dante_corpus import canto

passage = canto("paradiso", 20)
print(passage.line(105).text)
for edge in passage.dep()[105]:
    print(edge.word, edge.deprel, edge.head_line, edge.head_token)
```

The first word on line 105 depends on token 6 of line 103. A query can
display a single verse while the annotation retains the cross-line link.
Use `passage.proper_nouns()` for proper names and demonyms in verse order.
The TSV command above derives one row per verse from accepted entity mentions.
See the [CLI and Python reference](dante_corpus/README.md) for more views.

## Correct or generate annotations

- **Correct accepted data.** Open an [editing session](docs/EDITING.md)
  for the canto. Edit related decisions together, inspect the preview and
  resolve protected choices before saving. Check the affected canto with
  `uv run dante-corpus check paradiso -c 20` and inspect the Git diff.
- **Try a fresh analysis.** Follow the [draft workflow](docs/WORKFLOW.md#validation-and-generation).
  Plan and replay work offline. Only an explicit generation run contacts a
  model. Keep the draft directory separate from the accepted tree.
- **Export for an older consumer.** Run
  `uv run python -m tools.migration.migrate export tmp/current-exports` with a
  fresh destination. The seven TSVs per canto are disposable views.

## Repository guide

| Path | Purpose |
| --- | --- |
| `src/`, `quotes/` | Text normalization and nested speech extraction |
| `annotations/` | One [token-v1 JSONL](docs/TOKEN_STORAGE.md) file per canto |
| `dante_corpus/` | Readers, validators, linguistic rules, editing and CLI |
| `tools/migration/` | [Offline TSV conversion and comparison](docs/history/migration/MIGRATION.md) |
| `experiments/` | [Draft generation](docs/WORKFLOW.md), [evaluation scripts and historical results](experiments/README.md) |
| `docs/rules/` | [Annotation conventions](docs/rules/ANNOTATION.md) and predicate rules in [English](docs/rules/RULES.md) and [Japanese](docs/rules/RULES-ja.md) |
| `docs/COREFERENCE.md` | [Who or what each word stands for](docs/COREFERENCE.md), who speaks and to whom |
| `docs/EVENTS.md`, `docs/GRAPH.md` | [Who does what to whom](docs/EVENTS.md), in which contexts and on whose word, and the [graph of figures](docs/GRAPH.md) made from it |
| `docs/SCENES.md` | [Where the travellers are, who comes and goes](docs/SCENES.md), and what each scene holds |
| `examples/` | [Titles and a retelling](examples/README.md) of the scenes, written by a model |
| `docs/pitfalls/`, `docs/history/` | [Worked examples](docs/pitfalls/README.md) and [original decisions](docs/history/README.md) |
| `resources/` | Hand-made or imported tables: `entity/` (gazetteer, reviewed decisions and derived catalog), `coref/` (which nouns are persons), `events/` (relation labels of verbs), `scenes/` ([exceptions and regions](docs/SCENES.md) of the journey), `glossary/` ([glosses](dante_corpus/README.md#glossary-glossarypy) of names, words and foreign passages) |
| `tools/` | [Passage review](tools/review/README.md), [verb](docs/CONJUGATION.md) and [nominal](docs/NOMINALS.md) form checks, skeleton review, rule census, dependency and entity utilities |

[PLAN.md](PLAN.md) lists maintenance priorities.
[Architecture](ARCHITECTURE.md) explains the data flow, design decisions,
[phrase bracketing](docs/PHRASE_BRACKETING.md) and
[experimental evidence](ARCHITECTURE.md#evidence-behind-the-design).
[Rules first, model for the rest](docs/RULES_BEFORE_MODELS.md) records the main lesson for similar projects.
The [review workflow](docs/WORKFLOW.md#evaluate-a-proposed-reading) connects
the conventions, worked examples and historical material. Use the [verification guide](docs/VERIFICATION.md)
to check documentation against the accepted annotations.
The [retirement record](docs/history/migration/RETIREMENT.md) maps historical commands
to their replacements.

## Use from another project

The intended consumer flow is to add `dante-corpus` from a local directory:

```bash
cd /path/to/dante-corpus
make

cd /path/to/other-project
uv add --editable /path/to/dante-corpus
```

That keeps `dante-corpus` as a normal package dependency while the repository still
lives locally outside the consuming project. Run `make` first so the source tree already
contains the materialized source text and quote XML that the editable install will read.

## Downstream Projects

- [dante-analyze](https://github.com/7shi/dante-analyze) - The interpretation layer: the journey, scenes and other readings that rules alone cannot take from the text, and the per-scene context the translation consumes (see dante-dravidian `PLAN.md`). Companion project; not required just to run the translation pipeline.
- [dante-dravidian](https://github.com/7shi/dante-dravidian) - A translation of Dante's Divine Comedy into Dravidian languages (Telugu, Tamil, Kannada, and Malayalam) using a structured 4-stage translation process powered by Large Language Models (LLMs).

## Related Previous Projects

- [dante-llm](https://github.com/7shi/dante-llm) - A comparative study of Divine Comedy translation using multiple LLMs (Gemini 1.0 Pro, Gemma 3 27B, GPT-OSS 120B), verifying that locally-runnable models can match Gemini 1.0 Pro quality, with side-by-side comparisons of translations, word tables, and etymology analysis.
- [dante-gemini-25](https://github.com/7shi/dante-gemini-25) - A complete translation of Dante's Divine Comedy using Gemini 2.5 Pro, focusing specifically on English and Japanese translations across the three canticles. This project also includes illustrations generated using Nano Banana (Gemini 2.5 Flash Image Preview) in a classical Renaissance art style inspired by Gustave Doré.
- [dante-gemini](https://github.com/7shi/dante-gemini) - A multilingual exploration of Dante's Divine Comedy using Gemini 1.0 Pro, featuring detailed linguistic analysis of the opening lines in Italian, English, Hindi, Chinese, Ancient Greek, Arabic, Bengali and other languages with word-by-word breakdowns, grammatical details, and etymologies. 
- [dante-la-el](https://github.com/7shi/dante-la-el) - Originally started as a project to transcribe historical Latin and Ancient Greek translations of Dante's Divine Comedy, but evolved into an early LLM experimentation project when AI became the primary focus, exploring computational linguistic analysis methods.
