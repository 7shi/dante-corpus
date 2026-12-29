# coref — who or what each word stands for (in preparation)

A new layer: the referent of every pronoun, unexpressed subject and noun phrase for a figure, and the
speaker and addressee of every quote. It was built here, apart from `annotations/`, as the earlier layers
were ([entity](../docs/history/entity/README.md), [skel](../docs/history/skel/README.md)), and is being moved in.

**Status (2026-12-29)**: the generator, the format and the checks work. All 100 cantos are filled,
read in full and corrected. The rows are now part of [`annotations/`](../docs/TOKEN_STORAGE.md#coreference) and are
[edited there](../docs/EDITING.md). The tables here are the copy they were taken from: do not edit them. They go once the
integration is finished. What comes next, and how to start, is in [`PLAN.md`](PLAN.md).

```bash
make -C experiments draft CANTO=10 STAGE=coref     # asks the model, for a draft in tmp/drafts/
make -C coref check                      # errors, and how much there is to read (layer.py check --notes lists it)
make -C coref show CANTO=10              # the verse, and who is meant
```

## Why it belongs here

- "Which word does this *li* take up?" is answered with a coordinate and can be checked in the verse and the
  commentaries, like a case or a dependency head.
- Translation, the knowledge graph and any other reader of the poem need the same answer.
- Mistakes in it and in the other layers turn up together: checking the figures of *Inferno* 13 found seven
  misread places ([pattern 59](../docs/history/morph/CORRECTIONS.md)).

[`PLAN.md`](../PLAN.md) and the [entity design](../docs/history/entity/ARCHITECTURE.md) left coreference to
later projects. The entity layer excluded *'l duca mio* and *'l maestro* for that reason only: they do point
to one person, but not without the scene. With coreference in scope the reason is gone.

## What it decides

| Position | Answer | Later home |
|---|---|---|
| Pronoun, unexpressed subject | the word it takes up (coordinate) | new view `coref` |
| Adverb of place (*qui*, *là*, *quivi*) | the place: a word (coordinate), or a name | new view `coref` |
| Speaker, addressee of a quote | a word, or the party of another quote | new view `coref` |
| Noun phrase for a figure that has a name (*maestro*, *mio segnor*) | the name | new view `coref` |

- **All positions are stored**, also those a rule settles, so that a correction is not lost when the rules run
  again ([token storage](../docs/TOKEN_STORAGE.md#record-contract)).
- **A draft goes in and is corrected**, as with the grammar. Rows carry no "checked" mark. Corrections are
  recorded by pattern in [`CORRECTIONS.md`](CORRECTIONS.md).
- **No name, no entity.** The suicide of Florence (*Inf.* 13:131) and *i peccator carnali* have no canonical name.
  They are the group around their first noun phrase. A made-up description differs from canto to canto and
  joins people who are not the same.
- **Several people**: a plural may have several targets (*due*, 13:115: Lano and Iacopo). `entity` keeps one name
  per row.
- **Allegory stays out**: *la meretrice* (13:64) is not resolved to Envy.
- **`entity` gets no type `role`.** A mention there is identified by its span alone, and *'l maestro* is not. A second
  copy of the 810 named nouns would also have to be kept in step.

## Format

`coref/<canticle>/NN.tsv`, one row per position in reading order. The view `coref` has the same columns.

| Column | Content |
|---|---|
| `coord` | the position as `Mention` writes it: `13.7`, `7.2:subj` (unexpressed subject), `59.2:0` (fused pronoun); or the party of a quote, `speaker:5:88` |
| `word` | the word there (the first of a quote), so that a change of the text is noticed |
| `target` | see below; several are separated by a space |
| `name` | who it is, on the row that the others point to, unless `entity` gives the name there. Several are separated by `; ` |

| Target | Meaning |
|---|---|
| `119.3` | the word or position there, which may have a target of its own |
| `speaker:13:35`, `addressee:13:35` | the party of a quote |
| `one:115.3` | one of those meant by the word there. Two rows with this target are two of them: for the same one, point to its first row |
| `addressee:13:55 (others)` | the one spoken to, and others not named |
| `narrator`, `travellers` | who tells the story; he and whoever travels with him: his guide, and Stazio from *Purg.* 21 on |
| `(self)` | introduces its own figure (*color che*), or is named by `name` |
| `(anyone)`, `(clause)` | no one in particular; what a clause says, or nothing |
| `(anywhere)` | no place in particular (*di qua, di là*). An adverb for a point in time or in what is said has `(clause)`, one that points to a place without a word or name `(self)` |
| `(unknown)` | not settled yet |

Every pronoun, unexpressed subject, adverb of place and party has a row. A noun phrase has one only if it points to another word or
gets a name. Relative pronouns and predicate nouns have none: `Canto.links()` gives them.

## Checks

Errors: a position without a row, a row without a position, a word that differs, a target that does not
exist, a circle, two names for one figure. To be read, since they may be right: a target that disagrees in
number or gender, a singular with several targets, a figure that speaks to itself, a name found nowhere else,
`(unknown)`.

## Generation

[`experiments/generate.py`](../experiments/generate.py) makes a draft from the text, coreference included
([how](../docs/WORKFLOW.md#coreference)).

| Module | Content |
|---|---|
| [`dante_corpus/coref/`](../dante_corpus/coref/) | what checking and reading need |
| `rows.py`, `layer.py` | the rows; the checks, and the figure each position ends in |
| `index.py` | the positions of a canto, and what syntax fixes about each |
| `frame.py` | joins positions into groups: quote parties, *Chi fosti*, calls, links, answers |
| `names.py`, `tables.py` | comparing names; [`nouns.tsv`](../resources/coref/nouns.tsv) (person, creature, either) and who guides Dante |
| [`experiments/coref/`](../experiments/coref/) | what only a draft needs |
| `questions.py`, `stage.py` | the open questions, one judgement each ([prompts](../experiments/coref/QUESTIONS.md)); asking them and storing the answers |
| `drafting.py` | rows from the answers |
| `answer_key.py`, `scoring.py` | answers against the key of *Inf.* 1 and 5 ([`key/`](../experiments/coref/key/README.md)). No question, rule or prompt may be written from it |

The questions run on the [harness](../docs/HARNESS.md), which the package itself does not import.
A question is answered with a letter (or a name, for a place) and the deciding line. Each is a call of its own, without a prose reading of
the scene. Trials on *Inf.* 1 and 5 showed no gain from either a running conversation or a reading. Answers are the
raw material of a draft and are not kept in the repository. Model runs are started by the maintainer.
