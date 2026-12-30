# Plan

All 100 cantos have accepted annotations, coreference and glosses included, and the views derived from them are in place. What is left is upkeep, a few known gaps, and
extensions that wait for a use. The design is in [ARCHITECTURE.md](ARCHITECTURE.md), the API in [dante_corpus/README.md](dante_corpus/README.md), and
how to review a correction in the [workflow](docs/WORKFLOW.md#evaluate-a-proposed-reading).

## Done

| Part | Description |
| --- | --- |
| Morphology, case, dependencies, spans, predicate arguments, entities | [Annotation conventions](docs/rules/ANNOTATION.md) |
| Quote geometry and frames, case slots, unit ranges, kinds of unexpressed subjects, links and candidate phrases | [API](dante_corpus/README.md) |
| Glosses of names, words and foreign passages, imported from `dante-la-el` and required by `check` | [Glossary](dante_corpus/README.md#glossary-glossarypy) |
| Who or what each word stands for, who speaks and to whom | [Coreference](docs/COREFERENCE.md) |
| Events with their contexts, graph of figures, presence | [Events](docs/EVENTS.md), [graph](docs/GRAPH.md) |

The plan these followed, with the reasons for each API, is in this file at `33aee11`.

## Architectural boundaries

- **No dependency on other repositories.** `dante-la-el`, `dante-analyze` and `dante-dravidian` build on this one or supply static files to it. Glosses are
  corrected in `../dante-la-el/glossary/` and copied here again.
- **`token-v1` and the hashes are stable.** A new view gets a hash of its own and leaves the existing ones as they are. A derived view has none.
- **What belongs here** can be checked in the verse or a commentary, is agreed on by most readers, can be written with coordinates or a closed list, and is
  needed by more than one project: the grammar, who is meant, what a word or name means, and what rules take from these.
- **What does not**: allegory, the journey, scenes and their titles, a view by scene (`dante-analyze`), and names or glosses in the languages translated into
  (the translation projects).

## Open

Nothing here blocks a user of the corpus. Mistakes found in reading are corrected as they turn up, with an entry in the
[history](docs/history/README.md).

### Coreference

- A noun for a named place mostly has no row unless an adverb points to it: *questa palude* (*Inf.* 9:31) is the Stige.

### Events and graph

- Measure the contexts on a canto of *Paradiso*, whose long periods of argument no rule was made from.
- *Non* and *né* that deny how something is said, not that it is (*Par.* 16:33, 17:34).
- *Purg.* 13:36 *Amate da cui male aveste*, a quote without a listener in the verse, is taken for a command to the travellers.
- *Né* before a subject (*Inf.* 26:94), *non ch'altri* and *non sanza* are handled in the events. They could move into the polarity of
  `skel.proposition()`, where other readers would profit.
- The graph lists no nodes by themselves and gives none a kind. For a figure with a name it could come from the category of the entity.

## Extensions without a date

- **Which sense a word has in its verse.** `lexicon.tsv` lists the senses of a lemma but not the one meant. A sparse view `sense` could bind a token to a
  `sense_id`, checked against the lexicon and with its own hash. It is needed only for lemmas with several senses, such as *terra*, *salute*, *virtù*, *ombra*.
  The translation trial in `dante-analyze` will show for which.

## Working rules

- Model runs are started by the maintainer. `experiments/coref/key/` is for scoring, and no question, rule or prompt is written from it.
- For a fresh checkout or session run `uv sync`, `make check` and `uv run pytest -q`, and read the [architecture](ARCHITECTURE.md) and the
  [API reference](dante_corpus/README.md) first. The work that builds on this is planned in `../dante-analyze/REARCHITECTURE.md`.
