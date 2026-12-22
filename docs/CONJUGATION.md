# Verb inflection

[`conjugation.py`](../dante_corpus/conjugation.py) relates verb forms and
infinitives in both directions. It runs offline and calls no model.

[Rules first, model for the rest](RULES_BEFORE_MODELS.md) explains why the
corpus needs it.

## Command line

```sh
# infinitive and features -> forms
uv run dante-corpus verb forms tenere
uv run dante-corpus verb forms tenere --mood indicative --tense "remote past" --person 3
uv run dante-corpus verb forms tenere --all           # with old and shortened forms

# form -> readings
uv run dante-corpus verb analyze fuggiro dirotti
uv run dante-corpus verb analyze dirotti --infinitive dire
uv run dante-corpus verb analyze parlottava --any     # verbs outside the corpus
```

`analyze` considers the verbs that occur in the corpus unless told otherwise.
Both commands accept `--format json`. They exit with status 1 when nothing matches.

## Python

```python
from dante_corpus import conjugation

conjugation.generate("tenere", "indicative", "remote past", "3", "sg.")
# [("tenne", frozenset()), ("tenee", frozenset({"archaic"})), ...]
for reading, form in conjugation.select("tenere", mood="subjunctive", number="pl."):
    print(form, reading.features, reading.marks)

known = conjugation.attested_infinitives()
conjugation.analyze("dirotti", known)     # Reading(lemma="dire", ..., clitics=("ti",)), ...
conjugation.analyze("parlottava")         # any conceivable infinitive
```

| Function | Result |
| --- | --- |
| `generate(infinitive, mood, tense, person, number, gender)` | Forms for exactly these features, modern first |
| `select(infinitive, **features)` | Forms and readings; features left out are free |
| `paradigm(infinitive)` | Every form with its readings |
| `analyze(word, infinitives=None, clitics=True)` | Readings of a form, simplest first |
| `Analyzer(infinitives).analyze(word)` | The same for many words, from an index |

A `Reading` has `lemma`, `mood`, `tense`, `person`, `number`, `gender`,
`marks` and `clitics`, with the values the annotations use.

## Design

- **One description.** Only generation knows endings. Analysis looks a form
  up among the generated ones, so the two directions cannot disagree.
- **Regular endings** are in `conjugation.py`, with the old ones apart
  (*avea*, *venieno*, *fuggiro*, *vedemo*).
- **Irregular verbs** are in
  [`conjugation_data.py`](../dante_corpus/conjugation_data.py): one line per
  simple verb. Compounds such as *contenere* inherit it. `VARIANTS` lists
  other infinitives filed under the same lemma (*gittare* under `gettare`).
- **Marks** say how a form departs from the modern full form: `archaic`,
  `apocope` (*cantar*), `elision` (*cred'*), `aphaeresis` (*'ntese*), and
  `negative` for the infinitive in *non temer*. An unmarked form is modern.
- **Clitics** are split in analysis, with doubling (*dirotti*) and
  assimilation (*tiemmi*). Generation gives the bare verb.

Analysis without a list of infinitives accepts any stem, so it also offers
verbs that do not exist (`fuggirare` for *fuggiro*).

## Checking the annotations

```sh
uv run tools/morph/check_verbs.py
uv run tools/morph/check_verbs.py --reverse    # also how much the form alone decides
```

The tool lists each verb token whose features its lemma cannot produce.
Such a token is a wrong annotation or a gap in the rules. Read the sentence
before adding a form that only one token supports. Otherwise the rules
would [hide the error](RULES_BEFORE_MODELS.md#cautions).

Four tokens remain: two Latin words, *nonpossa* and *raccogli* (*raccoglie* + *li*).

The check cannot see a wrong choice between readings that share a form, such
as *canti* (indicative or subjunctive). The sentence decides those.
