# Rules first, model for the rest

This records a lesson from building the corpus. Read it before starting an
annotation layer or another language.

> Build the morphological rules early, before annotating the whole work and
> before any layer depends on the morphology. Collect the verbs of the work
> itself and generalize from them. Let the rules go as far as they can, and
> give the language model what remains ambiguous.

We did this last, as a check on a finished corpus. It should have come first.

## What we set out to do

The first morphology came from a [prompt](history/morph/PROMPT.md) alone.
We left out any machinery for Italian on purpose. If a model's own knowledge
were enough, the same procedure would work for any language with no special
preparation. The checks that followed tested form: columns, vocabularies,
alignment and agreement between layers. None of them knew how an Italian
verb is conjugated.

## What happened

The annotations went through generation, validation and many rounds of
[correction](history/morph/CORRECTIONS.md). Impossible verb readings still
survived. On 2026-12-23 we wrote a [paradigm generator](CONJUGATION.md) and
compared it with every verb. The first run found about 160 wrong tokens.
Cleaning up the generator itself exposed a dozen more. A review
of endings earlier that day had already corrected about 200 verbs.

| Passage | Annotated as | Correct reading |
| --- | --- | --- |
| Inf. 12:56 *corrien* | present | imperfect |
| Inf. 13:21 *torrien* | present | conditional |
| Inf. 22:149 *porser* | `porre` | `porgere` |
| Inf. 33:2 *forbendola* | `forbendore`, a verb that does not exist | `forbire+la` |

Such errors look plausible one at a time, so rereading passes them over.
A paradigm rejects them without understanding the sentence.

## How far each side reaches

`uv run tools/morph/check_verbs.py --reverse` measures what the form alone
decides for the 18,616 Italian verb tokens. A reading here is a lemma with
its mood, tense, person, number and gender.

| Known in advance | Annotated reading offered | One lemma left | One reading left |
| --- | ---: | ---: | ---: |
| The infinitives of the corpus | 99.9% | 92.0% | 44.0% |
| Nothing but the rules | 99.9% | 20.1% | 11.7% |

- **Rules bound the answer.** With a word list they nearly always include
  the right reading, and they settle fewer than half of the tokens.
- **Context has to choose the rest.** *Canti* can be indicative or
  subjunctive. *Avea* can be first or third person. These are questions for
  a model and a reviewer.
- **The word list matters.** Without one, *fuggiro* also yields `fuggirare`.
- **The part of speech is a separate question.** The measurement assumes the
  token is a verb. More than a quarter of the other tokens are spelled like
  some form of a verb in the corpus.

### Nominals

Two days later we did the same for [nouns, adjectives, pronouns, articles and
numerals](NOMINALS.md), 49,274 tokens. `check_nominals.py --reverse` gives:

| Known in advance | Annotated reading offered | One lemma left | One reading left |
| --- | ---: | ---: | ---: |
| Lemmas of the corpus and the word class | 100.0% | 95.6% | 71.1% |
| Lemmas of the corpus | 100.0% | 50.9% | 38.9% |

- **Endings say less, agreement says more.** Many nouns occur once, and
  the ending does not give the gender of *fonte* or *poeta*. The article or
  adjective beside it often does.
- **The first rules explained 92% of the nouns.** Nearly all of the
  rest were old spellings, so most of the work was a table of variants.
  Fewer than a hundred tokens were misread words or wrong features. The other
  corrections were mechanical, such as a number on a conjunction.
- **The errors that remained had survived everything else.** *Par.* 24:28
  *che sì ne prieghe divota* had been read as "devout in prayers". The form
  *prieghe* does not belong to `preghiera`, and the verb was found that way.
- **A list can confirm its own mistakes.** Noun genders were tested against
  words that agree with them, by the form of those words and not by
  their annotation.

## Why the end was too late

- **Other layers had been built on the errors.** Case, dependencies and
  predicates were derived from or reviewed against the morphology. In
  Inf. 2:122 *allette* was read as third person, so *viltà* became its subject.
  Correcting the verb meant correcting the tree and the predicate too.
- **The same mistakes were made and corrected many times.** Without
  a paradigm, each round of review found some of the impossible forms and
  left others. The rules find them all in seconds.
- **The model was asked too much.** It had to produce every feature
  freely, when for many verbs a rule could have settled them or left a short
  list to choose from.

## Building the rules from the work

There are two extremes. A model alone needs no preparation but makes errors
that nobody notices. A grammar brought in from outside is explicit, but it
describes a standard language and misses the old, regional and poetic forms
of the work. The practical course lies between them: the work supplies
the forms, and the rules are generalized from what occurs.

We recommend this order for new work. It is the procedure we followed at the
end, moved to the beginning, and has not been tried in this order.

1. **Collect the verbs first.** Before full annotation, have the model go
   through the text and list only the verb forms with their infinitives.
   Here the whole work has about 6,000 forms of 1,665 verbs.
2. **Generalize.** Describe the endings that recur across many verbs as
   rules, and only the remainder verb by verb. Mark old and shortened forms.
   The model can draft this too.
3. **Compare and sort.** List the forms the paradigms do not explain. Each is
   a gap in the rules or a wrong infinitive. Decide in context and repeat.
   Our first rules explained 96.3% of the tokens, and the loop ended with
   four known exceptions.
4. **Annotate with the rules in place.** Generate candidates, accept a unique
   one if the part of speech is certain too, and have the model choose among
   the others in context or answer that none fits.
5. **Check every reading as it is accepted**, and keep the check as a test.
6. **Only then build the layers that depend on morphology**: case,
   dependencies and predicates.

For a long work, run steps 1–5 on a first portion, then extend the rules as
new verbs appear.

## Cautions

- **One annotated token does not justify a rule.** Induction works because
  errors are scattered while real patterns recur across verbs. A form that
  rests on a single token has to be confirmed in its sentence or by a
  parallel in other verbs. We first copied some of these unchecked. They
  made wrong readings look right, such as *pinse* under `pungere`
  (Par. 20:83), and removing them exposed the errors.
- **A repeated error can pass for a pattern.** The old imperfects in *-ien*
  were tagged present so often that the first rules listed *-ieno* as a
  present ending. Compare a suspicious ending across tenses and conjugations.
- **Rules cannot see a wrong choice between possible readings.** Passing the
  check means a reading is possible. It does not mean it is correct.
- **The figures describe this corpus.** The rules were refined against it, so
  the 99.9% is no estimate for another author.
- **The rules were also written from a model's knowledge**, and have not been
  collated with a reference grammar. They help because they are explicit,
  apply everywhere alike and can be corrected in one place.

## Beyond morphology

The same held for who is meant, who does what and where a scene ends. Those were first drawn from the text by a model and later by rules over
the annotations. The [record of that pipeline](history/pipeline/README.md#lessons) has the lessons about asking a model.

## For another language

Follow the same order. No analyzer or grammar has to be prepared in
advance, so any language can start the same way. The machinery grows out of
the work, and covers what the work contains. Plan for it at the start: a
model's draft alone is not enough for an accepted reference. Begin with the
class of words that carries most of the inflection, as verbs do in Italian.
An existing grammar or analyzer remains useful for settling a doubtful form.
