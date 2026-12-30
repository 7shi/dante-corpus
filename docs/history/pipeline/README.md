# The first analysis, made with a model

Before coreference, events and scenes were views of this corpus, a pipeline of fifteen passes in
[dante-analyze](https://github.com/7shi/dante-analyze) drew them from the bare text with a local model. It was completed for all
100 cantos, and each pass was compared with its successor before it was removed. This record keeps how it worked, what replaced
it, and what was learned. The knowledge graph within it has [its own record](../events/README.md).

## The passes

Every pass followed one pattern: the model proposes; code checks, normalizes, joins and resumes. No outside knowledge of the poem was put into a
prompt, so that the method would carry over to obscure works.

| Pass | Question | Model | In git up to |
|---|---|---|---|
| `01-scenes` | Where are the scenes, and what are their titles and summaries? | yes | `0e00478` |
| `02-markup` | Which words mean a person? | yes | `40ba9e9` |
| `03-reading` | What happens in the scene? Free prose | yes | `40ba9e9` |
| `04-tags` | Who is each marked word, according to the reading? | yes | `40ba9e9` |
| `05-registry` | Which names are one figure? | only for the type | `40ba9e9` |
| `06-speech` | Who speaks each quote? | no | `40ba9e9` |
| `07-relations` | Who does what to whom? | yes | `40ba9e9` |
| `08-kg` | Join of these into a graph | no | `51467aa` |
| `09-location`, `10-topography` | Where is the scene, and in which region? | yes; for the borders | `357e935` |
| `11-presence` | Who is there, and who is only mentioned? | yes, from a closed list | `40ba9e9` |
| `12-addressee` | To whom is each quote spoken? | where two or more were possible | `40ba9e9` |
| `13-cohort` | Which souls are there? | where two or more were possible | `40ba9e9` |
| `14-lock` | Join of all this by scene, as a context to translate from | no | `0e00478` |
| `15-digest` | A retelling in English and Japanese, bound to the names of the lock | yes | `0e00478` |

## What replaced it

| Passes | Now |
|---|---|
| `01` | the [scenes](../../SCENES.md); titles and summaries are an [example](../../../examples/README.md) |
| `02` to `06`, `12` | [coreference](../../COREFERENCE.md), reviewed word by word |
| `07`, `08` | [events](../../EVENTS.md) and the [graph of figures](../../GRAPH.md) |
| `09`, `10`, `11`, `13`, `14` | the [journey and scenes](../../SCENES.md) |
| `15` | an [example](../../../examples/README.md) |

A model is no longer asked for anything that is stored, but for the draft of the coreference.

A redesign between the two asked a model twice for each scene, first who is who, then who does what. It was given up after five runs over
*Inf.* 1 and 5: hard errors fell from 36 to none, but one judgement tied to a scene could not see evidence outside it, such as the feminine *nata fui*
(*Inf.* 5:97) that identifies the speaker of the scene before. Its code is in commit `3020d9b` of `dante-analyze`.

## The scenes against the first ones

Of the 298 boundaries inside the cantos, 223 are where `01-scenes` has one, 69 within three verses, and 6 elsewhere. The first scenes were
shorter, so they have many boundaries more.

Of the 142 places where the location of `14-lock` changes, 85 have no boundary now. Most name the same place in other words, or a place that is
only spoken of. That list was looked through and not read against the verse.

Figures with a name who are present in `14-lock` but not on stage now, names compared by their first letters:

| | Present in `14-lock` | Not on stage | Of these, mentioned |
|---|--:|--:|--:|
| *Inferno* | 1,168 | 75 | 26 |
| *Purgatorio* | 1,031 | 72 | 19 |
| *Paradiso* | 746 | 73 | 34 |

Of the rest, most are other spellings (*Nimrod*, Nembrot) or slips of the lock, such as *Caronte* in *Inf.* 9 and *Sibilla Cumana* for Carlo Martello in *Par.* 8.

## Lessons

- **Checks of form do not find a wrong reading.** The digest kept to the names of the lock 99.5% of the time. Where the lock was wrong, as
  with *San Francesco* for San Pietro in *Par.* 24, so was the digest.
- **Ask a model only what is left.** Where code leaves one candidate, no call is needed. Where it leaves several, the model picks from the list.
- **One call, one question, one check.** A model that has to find, decide and format at once does all three worse.
- **Independent calls are better than one long conversation**, which joined Francesca and Paolo with "the lustful".
- **Local models write tables and labelled lines, not JSON.** What code can put right, such as brackets and elisions, it should, without asking again.
- **A second model as reviewer brought new errors** unless it read better than the first.
- **State a position in the rule itself**, such as "before the whole group of pronouns". An instruction to check afterwards is followed only where the
  model has a doubt.
- **Rules made from a few cantos lose on the next one**: 88% on *Inf.* 26 against almost all in the cantos they came from. Every
  measurement needs a canto not used before.
- **Comparing finds mistakes on both sides.** The model was more often wrong than the corpus, but where the two differed the corpus was corrected in subjects
  and objects that were exchanged, subjects taken from the wrong clause, and groups and places without their name.
