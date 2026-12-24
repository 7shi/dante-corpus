# Inflection of nouns, adjectives and pronouns

[`declension.py`](../dante_corpus/declension.py) relates nominal forms and
lemmas in both directions, as [verb inflection](CONJUGATION.md) does for
verbs. It covers nouns, adjectives, pronouns, articles, numerals and
contractions, runs offline and calls no model.

## Command line

```sh
# lemma and features -> forms
uv run dante-corpus nominal forms bello
uv run dante-corpus nominal forms braccio --number pl
uv run dante-corpus nominal forms alto --degree superlative
uv run dante-corpus nominal forms anima --all        # with old and shortened forms

# form -> readings
uv run dante-corpus nominal analyze nel anella altissimo
```

`forms` uses every class the lemma has in the corpus. Give `--pos` for one
class or for a word the corpus lacks. Both commands accept `--format json`
and exit with status 1 when nothing matches.

## Python

```python
from dante_corpus import declension

for reading, form in declension.select("braccio", "noun", number="pl."):
    print(form, reading.features, reading.marks)
declension.analyze("altissimo")   # Reading(lemma="alto", pos="adjective", ..., degree="superlative")
```

| Function | Result |
| --- | --- |
| `select(lemma, pos, **features)` | Forms and readings; features left out are free |
| `paradigm(lemma, pos, gender="")` | Every form with its readings |
| `analyze(word, lemmas=None)` | Readings of a form, contractions included |
| `noun_genders(lemma)` | `m`, `f` or `mf` |
| `word_class(tag)` | The class a stored tag belongs to |

A `Reading` has `lemma`, `pos`, `gender`, `number`, `person`, `degree` and
`marks`. A feature the form does not show is empty: *io* has no gender.
Marks are those of the verbs.

## Classes

- **Kinds of a class.** A proper noun is a noun and a relative pronoun is
  a pronoun. The stored tags keep the distinction and `word_class` maps them.
- **Degree** is a property of adjectives, computed from form and lemma and
  not stored. A regular superlative in *-issimo* has the lemma of its
  adjective (*altissimo*, `alto`). *Maggiore, minore, migliore, peggiore,
  massimo, minimo, ottimo, pessimo, sommo, supremo* and *infimo* keep their own
  lemma, and `COMPARISON` gives the degree and the base. *Novissimo* means
  "last" and is a word of its own. *Più bello* is syntax and has no degree here.
- **Contractions** are a closed list, since each is a whole word:
  preposition + article (*del*), pronoun + pronoun (*gliel*), pronoun +
  preposition (*meco*), *nol* and *lunghesso*. One form may have two readings,
  such as *nel* (`in+il`, once `ne+lo`). A verb with clitics is analyzed by the
  verb rules.

## Design

- **One description.** Only generation knows endings.
- **Closed classes** (pronouns, articles, numerals) are written out in full in
  [`declension_data.py`](../dante_corpus/declension_data.py).
- **Nouns and adjectives** follow their ending. Lists hold what the ending
  does not tell: the gender of nouns in *-e*, masculines in *-a*, hard and soft
  *-co* and *-go*, plurals in *-a* and *-ora*.
- **Old endings** are rules: *cittade*, *animai*, *piage*, *molte gregge*.
- **Variants** are a table from the lemma to its other spellings (*disio* under
  `desiderio`, *alma* under `anima`). The lemma keeps the modern word, as
  it does for verbs. Each entry was read in its verse.
- **Not covered**: Latin and Provençal, uninflected words, and proper nouns. Nine
  names in ten follow the noun rules, and the rest are individual spellings
  such as *Iesù* for `Gesù`.

## Checking the annotations

```sh
uv run tools/morph/check_nominals.py
uv run tools/morph/check_nominals.py --missing     # features the row lacks
uv run tools/morph/check_nominals.py --gender      # evidence for noun genders
uv run tools/morph/check_nominals.py --reverse     # how much the form alone decides
```

| Finding | Meaning |
| --- | --- |
| `form` | The lemma cannot produce the form with these features |
| `agreement` | A modifier disagrees with its noun, by its own form (`form`) or only in the annotation (`row`) |
| `tag` | An uninflected word with features, or a contraction outside the list |

Each is a wrong annotation or a gap in the rules. Read the sentence before
adding a form that only one token supports.

**The gender of a noun must not confirm itself.** The gender list was written
from knowledge of Italian and checked against the annotation, so agreement
between the two proves little. `--gender` therefore counts only genders
that articles and adjectives show by their own form. 2,120 of 2,742 nouns
have such a witness and 622 (911 tokens) have none.

What remains is known:

- *presente* (Par. 17:93), a masculine plural in *-e* in rhyme.
- Agreement with the sense or across a phrase: *tanto … gravezza* (Inf. 1:52),
  *due e nessun* (Inf. 25:77), *la creatura bella, biancovestito*
  (Purg. 12:88), *gaudïose* (Par. 12:24), *quante … carezza* (Par. 25:33),
  *al venti* (Par. 29:49) and the adverbial *fiso* (Purg. 13:43).

*Loro* is left out of the agreement check because its number is the possessor's.
