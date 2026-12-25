# coref — who or what each word stands for (in preparation)

A new layer: the referent of every pronoun, unexpressed subject and noun phrase for a figure, and the
speaker and addressee of every quote. It is built here, apart from `annotations/`, as the earlier layers
were ([entity](../docs/history/entity/README.md), [skel](../docs/history/skel/README.md)). Nothing reads it
until it is generated and checked for all 100 cantos. How it fits with the other layers is settled after that.

**Status (2026-12-25)**: design. No code and no data yet.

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
  recorded by pattern in a `CORRECTIONS.md`.
- **No name, no entity.** The suicide of Florence (*Inf.* 13:131) and *i peccator carnali* have no canonical name.
  They are the group around their first noun phrase. A made-up description differs from canto to canto and
  joins people who are not the same.
- **Several people**: a plural may have several targets (*due*, 13:115: Lano and Iacopo). `entity` keeps one name
  per row.
- **Allegory stays out**: *la meretrice* (13:64) is not resolved to Envy.
- **`role` is a type of its own.** `periphrasis` keeps its meaning: the span alone identifies the referent. The
  check that now reports role nouns as misplaced will ask for the type `role` instead.

## Draft format

`coref/<canticle>/NN.tsv`, one row per position in reading order:

| Column | Content |
|---|---|
| `line`, `token` | the word; for a quote, its first word |
| `part` | empty, `subj` (unexpressed subject), or `0`, `1`... (pronoun fused into the word), as in `Mention` |
| `kind` | `pronoun`, `subject`, `noun`, `speaker`, `addressee` |
| `quote` | the quote ID for `speaker` and `addressee`, else empty |
| `word` | the word there, so that a change of the text is noticed |
| `target` | see below; several are separated by a space |

| Target | Meaning |
|---|---|
| `119.3` | the word or position there, which may have a target of its own |
| `speaker:13:35`, `addressee:13:35` | the party of a quote |
| `narrator`, `travellers` | who tells the story; he and his guide |
| `=Federico II` | a canonical name (rows of kind `noun`) |
| `(self)` | introduces its own figure (*color che*) or has no name |
| `(anyone)`, `(clause)` | no one in particular; a clause or nothing |

A name may contain spaces, so a row with `=` has that one target.

## Checks

Errors: a position without a row or a row without a position, a word that differs, a target that does not
exist, a cycle, two names in one group. To be read, since they may be right: a target that disagrees in number or
gender, a singular with several targets, a figure that speaks to itself, a plural noun joined with a singular one.

## Generation

The rules and the questions exist in `../dante-analyze` and have to move here, since this repository depends on
no other:

| Now in `dante-analyze` | Here |
|---|---|
| `frame.py`: parties of quotes, *Chi fosti*, calls, similes, groups | rules; those that hold everywhere go to `Canto.links()` |
| `corpus_adapter.py`: the slots, impersonal verbs, own foreign words | the part `frame.py` and `questions.py` use |
| `questions.py`, `interpretations/{ask.py,QUESTIONS.md}` | the generator, on the [harness](../docs/HARNESS.md) |
| `scoring.py`, `answer_key.py`, `ref/answers/` | the test of the generator (*Inf.* 1 and 5) |
| `interpretations/tables/nouns.tsv`: person, creature, either | a table under `resources/` |
| `corrections/inferno/13.tsv` | applied to the first draft of *Inf.* 13 |

A question asks for one judgement and is answered with a letter and the deciding line. Model runs are started
by the maintainer.

## Order of work

1. Move the generator and write the format, the exporter and the checks. The questions must stay word for word
   the same, which the prompt digests show.
2. Export *Inf.* 1, 5 and 13 from the answers at hand. For 13 this includes the corrections.
3. Run one canto not seen so far and check it. In *Inf.* 13, 80% of 205 positions were right (88% up to line 108,
   63% after it). Options, questions and annotations have been corrected since, and the effect is not measured.
4. Generate the remaining cantos. *Inf.* 13 took 93 minutes for 108 questions, so all 100 take roughly 100 to 150
   hours, one after the other.
5. Check: errors first, then the list to be read, then samples against the commentaries. Correct by pattern.
6. Only then consider the whole: the storage in `annotations/`, the entity type `role`, the API and its hash, the
   [scope](../PLAN.md#architectural-boundaries) in `PLAN.md`, and the redesign of `dante-analyze`
   (`../dante-analyze/REARCHITECTURE.md`).

Until step 6 the accepted layers change only where a mistake is found.
