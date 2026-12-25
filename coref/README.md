# coref — who or what each word stands for (in preparation)

A new layer: the referent of every pronoun, unexpressed subject and noun phrase for a figure, and the
speaker and addressee of every quote. It is built here, apart from `annotations/`, as the earlier layers
were ([entity](../docs/history/entity/README.md), [skel](../docs/history/skel/README.md)). Nothing reads it
until it is generated and checked for all 100 cantos. How it fits with the other layers is settled after that.

**Status (2026-12-25)**: the generator, the format and the checks work. *Inferno* 1, 5 and 13 are filled and corrected.
The next step is a canto not seen so far ([order of work](#order-of-work)).

```bash
make -C coref ask CANTO=10 MODEL=...     # asks the model; answers go to tmp/coref/answers/
make -C coref draft CANTO=10             # coref/inferno/10.tsv from the answers; never replaces a table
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
| Speaker, addressee of a quote | a word, or the party of another quote | new view `coref` |
| Noun phrase for a figure that has a name (*maestro*, *mio segnor*) | the name | `entity`, new type `role` |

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
- **`role` is a type of its own.** `periphrasis` keeps its meaning: the span alone identifies the referent. The
  check that now reports role nouns as misplaced will ask for the type `role` instead.

## Format

`coref/<canticle>/NN.tsv`, one row per position in reading order. It is edited by hand once it is drafted.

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
| `narrator`, `travellers` | who tells the story; he and his guide |
| `(self)` | introduces its own figure (*color che*), or is named by `name` |
| `(anyone)`, `(clause)` | no one in particular; what a clause says, or nothing |
| `(unknown)` | not settled yet |

Every pronoun, unexpressed subject and party has a row. A noun phrase has one only if it points to another word or
gets a name. Relative pronouns and predicate nouns have none: `Canto.links()` gives them.

## Checks

Errors: a position without a row, a row without a position, a word that differs, a target that does not
exist, a circle, two names for one figure. To be read, since they may be right: a target that disagrees in
number or gender, a singular with several targets, a figure that speaks to itself, a name found nowhere else,
`(unknown)`.

## Generation

Code in [`dante_corpus/coref/`](../dante_corpus/coref/), moved from `../dante-analyze`:

| Module | Content |
|---|---|
| `index.py` | the positions of a canto, and what syntax fixes about each |
| `frame.py` | joins positions into groups: quote parties, *Chi fosti*, calls, links, answers |
| `questions.py` | the open questions, one judgement each, and the answer files. Prompts: [`QUESTIONS.md`](QUESTIONS.md) |
| `layer.py` | the tables: drafting, reading, checking |
| `answer_key.py`, `scoring.py` | answers against the key of *Inf.* 1 and 5 ([`key/`](key/README.md)). No pass may read it |
| `names.py`, `tables.py` | comparing names; [`nouns.tsv`](../resources/coref/nouns.tsv) (person, creature, either) and who guides Dante |

[`ask.py`](ask.py) runs the questions on the [harness](../docs/HARNESS.md), which the package itself does not import.
A question is answered with a letter and the deciding line. Each is a call of its own, without a prose reading of
the scene. Trials on *Inf.* 1 and 5 showed no gain from either a running conversation or a reading. Answers are the
raw material of a draft and are not kept in the repository. Model runs are started by the maintainer.

## Order of work

1. ~~Move the generator and write the format and the checks.~~ Done. All 10,872 questions of a trial run over the 100
   cantos read the same as before the move.
2. ~~Fill *Inf.* 1, 5 and 13 from the answers at hand.~~ Done. In 5 and 13 the answers were corrected by hand.
3. Run one canto not seen so far and check it. In *Inf.* 13, 80% of 205 positions were right (88% up to line 108,
   63% after it). Options, questions and annotations have been corrected since, and the effect is not measured.
4. Generate the remaining cantos. *Inf.* 13 took 93 minutes for 108 questions, so all 100 take roughly 100 to 150
   hours, one after the other.
5. Check: errors first, then the list to be read, then samples against the commentaries. Correct by pattern.
6. Only then consider the whole: the storage in `annotations/`, the entity type `role`, the API and its hash, the
   [scope](../PLAN.md#architectural-boundaries) in `PLAN.md`, and the redesign of `dante-analyze`
   (`../dante-analyze/REARCHITECTURE.md`).

Until step 6 the accepted layers change only where a mistake is found.
