# Coreference: who or what each word stands for

The view `coref` of [`annotations/`](TOKEN_STORAGE.md#coreference) holds the referent of every pronoun, unexpressed subject and
noun phrase for a figure, and the speaker and addressee of every quote. All 100 cantos were drafted with a model, read in full
beside the commentaries and corrected by hand. Samples of 200 positions for each canticle were 98%, 99% and 97% right. How it was
made is in its [history](history/coref/README.md).

```bash
uv run dante-corpus text coref inferno 10         # the verse, and who is meant
uv run dante-corpus check                         # errors
uv run python tools/review/coref.py inferno -c 10 --list    # what is worth reading again
```

To read it from Python see [who is meant](../dante_corpus/README.md#who-is-meant-corefreadingpy), to correct it
[editing](EDITING.md).

## Why it belongs here

- "Which word does this *li* take up?" is answered with a coordinate and can be checked in the verse and the
  commentaries, like a case or a dependency head.
- Translation, the knowledge graph and any other reader of the poem need the same answer.
- Mistakes in it and in the other layers turn up together: checking the figures of *Inferno* 13 found seven
  misread places ([pattern 59](history/morph/CORRECTIONS.md)).

The [entity design](history/entity/ARCHITECTURE.md) first left coreference to later projects, and excluded *'l duca mio* and
*'l maestro* for that reason only: they do point to one person, but not without the scene. They are named here.

## What it decides

| Position | Answer |
|---|---|
| Pronoun, unexpressed subject | the word it takes up (coordinate) |
| Adverb of place (*qui*, *là*, *quivi*) | the place: a word (coordinate), or a name |
| Speaker, addressee of a quote | a word, or the party of another quote |
| Noun phrase for a figure that has a name (*maestro*, *mio segnor*) | the name |
| Possessive (*suo*, *loro*, *nostro*, *vostro*) | whose: a word (coordinate) or the party of a quote |

- **All positions are stored**, also those a rule settles, so that a correction is not lost when the rules run
  again ([token storage](TOKEN_STORAGE.md#record-contract)).
- **A draft goes in and is corrected**, as with the grammar. Rows carry no "checked" mark. Corrections are
  recorded by pattern in the [corrections](history/coref/CORRECTIONS.md).
- **No name, no entity.** The suicide of Florence (*Inf.* 13:131) and *i peccator carnali* have no canonical name.
  They are the group around their first noun phrase. A made-up description differs from canto to canto and
  joins people who are not the same.
- **Several people**: a plural may have several targets (*due*, 13:115: Lano and Iacopo). `entity` keeps one name
  per row.
- **Allegory stays out**: *la meretrice* (13:64) is not resolved to Envy.
- **`entity` gets no type `role`.** A mention there is identified by its span alone, and *'l maestro* is not. A second
  copy of the 810 named nouns would also have to be kept in step.

## Format

One row per position in reading order. The columns are those of `Canto.coref()` and of an exported table. In the JSONL
they are [fields of a token](TOKEN_STORAGE.md#coreference).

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
| `one:115.3` | one of those meant by the word there. Two rows with this target are two of them: for the same one, point to its first row. `one:travellers` is one of the company |
| `addressee:13:55 (others)` | the one spoken to, and others not named |
| `narrator`, `travellers` | who tells the story; he and whoever travels with him: his guide, and Stazio from *Purg.* 21 on |
| `(self)` | introduces its own figure (*color che*), or is named by `name` |
| `(anyone)`, `(clause)` | no one in particular; what a clause says, or nothing |
| `(anywhere)` | no place in particular (*di qua, di là*). An adverb for a point in time or in what is said has `(clause)`, one that points to a place without a word or name `(self)` |
| `(unknown)` | not settled yet |

Every pronoun, unexpressed subject, adverb of place and party has a row. A noun phrase has one only if it points to another word or
gets a name. The adjectives *suo*, *loro*, *nostro* and *vostro* have one, 1,136 in the poem, which says whose something is: *nostra vita* that of
mankind, `(anyone)`, *la nostra via* that of the `travellers`, *nostra terra* that of `speaker:16:8 (others)`. No gender or number is compared there, since
*suo* agrees with what is owned. *Mio* and *tuo* have none: they are the speaker's and the listener's. Relative pronouns and predicate nouns have none: `Canto.links()` gives them. The subject that an infinitive or
gerund leaves out has a row (`117.2:subj`) where the grammar does not settle it: 1,588 in the poem. After *fare*, *vedere* and the like it is
whoever does the act, even if the grammar has the noun as an object. A language without infinitives needs these rows, since it translates them with a clause.

A verb joined to another by *e* takes over its subject, and the [skeleton](../dante_corpus/skel/rules.py) names it. Where another is meant and the number does not
show it, the skeleton leaves the subject out (`0.0`) and the row says who it is: *Purg.* 25:46–50 *l'uno e l'altro s'accoglie … e poi avviva*, where only *l'altro*
gives life. A row that points to the subject of the verb before is an error there.

## Checks

Errors: a position without a row (a draft may still lack all of those for infinitives and gerunds, and all of those for possessives), a row without a position,
a word that differs, a target that does not exist, a circle, two names for one figure. To be read, since they may be right: a target that disagrees in
number or gender, a singular with several targets, a figure that speaks to itself, a name found nowhere else,
`(unknown)`. Errors stop a save and `dante-corpus check`. What is to be read is listed by
[`tools/review/coref.py`](../tools/review/coref.py): 599 rows, all looked at. A mistake that breaks no rule shows in neither,
and neither does a noun that means a known figure and has no row.

## Generation

[`experiments/generate.py`](../experiments/generate.py) makes a draft from the text, coreference included
([how](WORKFLOW.md#coreference)).

| Module | Content |
|---|---|
| [`dante_corpus/coref/`](../dante_corpus/coref/) | what checking and reading need |
| `rows.py`, `layer.py` | the rows; the checks, and the figure each position ends in |
| `reading.py` | figures, referents and parties for the [API](../dante_corpus/README.md#who-is-meant-corefreadingpy) |
| `index.py` | the positions of a canto, and what syntax fixes about each |
| `frame.py` | joins positions into groups: quote parties, *Chi fosti*, calls, links, answers |
| `names.py`, `tables.py` | comparing names; [`nouns.tsv`](../resources/coref/nouns.tsv) (person, creature, either) and who guides Dante |
| [`experiments/coref/`](../experiments/coref/) | what only a draft needs |
| `questions.py`, `stage.py` | the open questions, one judgement each ([prompts](../experiments/coref/QUESTIONS.md)); asking them and storing the answers |
| `drafting.py` | rows from the answers |
| `answer_key.py`, `scoring.py` | answers against the key of *Inf.* 1 and 5 ([`key/`](../experiments/coref/key/README.md)). No question, rule or prompt may be written from it |

The questions run on the [harness](HARNESS.md), which the package itself does not import.
A question is answered with a letter (or a name, for a place) and the deciding line. Each is a call of its own, without a prose reading of
the scene. Trials on *Inf.* 1 and 5 showed no gain from either a running conversation or a reading. Answers are the
raw material of a draft and are not kept in the repository. Model runs are started by the maintainer.
