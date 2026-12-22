# Verb inflection

[`conjugation.py`](../dante_corpus/conjugation.py) relates verb forms and
infinitives in both directions. It runs offline and calls no model.

```sh
uv run dante-corpus verb forms tenere            # modern forms
uv run dante-corpus verb forms tenere --all      # with old and shortened forms
uv run dante-corpus verb analyze fuggiro         # readings of a form
uv run dante-corpus verb analyze dirotti --infinitive dire
```

In Python, use `generate(infinitive, mood, tense, person, number)`,
`paradigm(infinitive)`, `Analyzer(infinitives).analyze(word)` and `guess(word)`.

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
- **Clitics** are split by `Analyzer`, with doubling (*dirotti*) and
  assimilation (*tiemmi*). `guess` does not split them.

`guess` accepts any stem, so it also offers verbs that do not exist
(`fuggirare` for *fuggiro*). Prefer `Analyzer` when the infinitives are known.

## Checking the annotations

```sh
uv run tools/morph/check_verbs.py
```

The tool lists each verb token whose features its lemma cannot produce.
Such a token is a wrong annotation or a gap in the rules. Do not add a form
to the rules only because the annotations have it. That would hide the error.

Four tokens remain: two Latin words, *nonpossa* and *raccogli* (*raccoglie* + *li*).

The check cannot see a wrong choice between readings that share a form, such
as *canti* (indicative or subjunctive). The sentence decides those.
