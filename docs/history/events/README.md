# How events and the graph of figures were made

The current descriptions of [events](../../EVENTS.md) and the [graph](../../GRAPH.md) say what the views are. This record keeps what came before them: a knowledge graph made with a
model in [dante-analyze](https://github.com/7shi/dante-analyze), how the rules compared with it, and what was learned.

| Commit of `dante-analyze` | Holds |
| --- | --- |
| `40ba9e9` | the last state of the scripts of the first graph and their inputs (`02-markup` to `08-kg`) |
| `51467aa` | the last state of its output, `08-kg`, and the comparison in `REARCHITECTURE.md` |
| `60876f0` | the last state of the rules before they moved here |

## The first graph

It was made scene by scene, with understanding and extraction kept apart. Each pass answered one question and left the join to the next.

| Pass | Question | Model |
| --- | --- | --- |
| `02-markup`, `03-reading`, `04-tags` | Which words mean a person, and who is it? A free prose reading, then one name for each numbered word | yes |
| `05-registry` | Which names are one figure, and of what type? | only for the type |
| `06-speech` | Who speaks each quote? | no |
| `07-relations` | Who does what to whom? Edges between the numbers of the words | yes |
| `08-kg` | Join of all this, with the speaker as the one on whose word an edge stands | no |

An edge had one of 31 relation labels or `relates-to`, and one of four frames:

```text
- [13] tells [14] | frame: reported | lines 73-73
- [6] guides [4] | frame: prophecy | lines 113-113
```

| Canticle | Nodes | Edges | Quotes |
| --- | --: | --: | --: |
| *Inferno* | 1,045 | 2,142 | 500 |
| *Purgatorio* | 936 | 2,010 | 495 |
| *Paradiso* | 1,050 | 1,604 | 227 |

The 31 labels came from the English verbs of the prose readings, without those that only talk about the text (*describes*, *explains*). They
live on in [`verbs.tsv`](../../../resources/events/verbs.tsv).

## Where it fell short, and what replaced it

| First graph | Now |
| --- | --- |
| The checks proved the form only: the number exists, the label is in the list, the verse is in the scene. Whether an edge was true was left open | an edge comes from a predicate and its arguments, which were reviewed |
| A figure was a name given anew in each scene. Folding case and articles made 2,712 nodes of 2,923 names, but *Maestro Adamo* and *Mastro Adamo* stayed two until a list of aliases was written by hand and another pass corrected single words | [coreference](../../COREFERENCE.md): one canonical name, and a position for whoever has none |
| The speaker was found by an *io* within the quote: 488 of 1,222 quotes had one | speaker and addressee of every quote are annotated |
| `literal`, `reported`, `prophecy` and `simile` excluded one another, so nothing could be denied within a speech | [contexts](../../EVENTS.md#contexts), listed from the outermost in |
| A label had to be chosen, or `relates-to` | the lemma of the verb always, a label only where it has one meaning |

## The rules against the first graph

It was compared before it was removed. It was no key: both sides were read in the verse where they differed.

**Virgilio**: of its 1,325 edges of him, 866 are in the graph with the same two figures at the same verse. At the verses of 289 more the graph has
another edge of him, mostly the same with another name or a quote cut otherwise. The other 170 name or describe someone (49), are part
of a saying, are wrong, or say what the verse leaves to be understood: who walks ahead (*io dietro mi mossi*), who is met on the way.

**All cantos**, with things and places in the graph, names compared loosely and verses one line apart allowed:

| Of its 5,756 edges | Number |
| --- | --: |
| the same two ends in the same direction | 2,531 |
| the same two ends, reversed | 203 |
| one end the same | 2,554 |
| other edges at the verse | 433 |
| none | 35 |

`names`, `relates-to` and `compares` left out, these were read: "reversed", "other edges", "none", and of "one end the same" the 576 whose two ends both
have a name in the canto. The rest of that row was not read. The reversed ones are mostly another view of the same act (*m'apparve*: "Dante
sees"). The others give a figure another name, take what is seen or told from the situation, or are wrong.

What the comparison and the reading of the graph changed:

- **In the rules**: the poet calling and commanding outside of any quote (*O muse ... m'aiutate*); persons after an adverb of place
  (*Vien dietro a me*, *sovr' a noi*); pictures without a sign (*com' om che torna*); a clause no longer taken for the person who
  stands in it (*disse a me: «Elli stessi s'accusa»*).
- **In the annotations**: 60 verbs in the wrong mood, two quotes between dashes, and subjects, objects and calls that were mixed up. They are in the
  corrections of [morphology](../morph/CORRECTIONS.md), [dependencies](../dep/CORRECTIONS.md) and [coreference](../coref/CORRECTIONS.md).

## Lessons

- **Measure before writing a prompt.** The verbs of the readings came down to 31 labels, few enough for one closed list. Grouping epithets would have
  left some 300 undecided nodes in each canticle, so it was not attempted.
- **A merge that no check can verify is worse than two nodes** that are marked as possibly one.
- **Type a figure once**, not in every scene, or it gets several types.
- **What code derives follows a correction by itself; stored answers of a model do not.** When the identity of a figure changed, every
  pass that had asked a model about it kept its old answers without a sign, and only a full new run was safe. This is why events, graph and presence are
  not stored. Where answers are kept, as those of a draft are, each carries a [digest of its question](../../WORKFLOW.md#coreference), so that only
  questions that read differently are asked again.
- **Interpretation is not needed for most of it.** Once figures and speakers were annotated, rules gave the edges without a model.
