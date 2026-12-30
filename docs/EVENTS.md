# Events: who does what to whom, and on whose word

Three views that rules derive from the skeleton, the dependencies and the [coreference](COREFERENCE.md) when they are asked for.
No model is asked, nothing is stored, and a corrected annotation carries over by itself.

```bash
uv run dante-corpus text events inferno 13                      # verse by verse
uv run dante-corpus text events inferno 5 --figure Francesca    # one figure
uv run dante-corpus text graph inferno 5                        # who does something that concerns whom
uv run dante-corpus graph --figure Ulisse                       # the same in the whole poem
uv run dante-corpus text presence inferno 5                     # who is on stage, who is only spoken of
```

The Python side is in the [API reference](../dante_corpus/README.md#events-graph-and-presence-events). *Inf.* 13:104 *ma non però
ch'alcuna sen rivesta* reads:

```text
104.7 rivestire (subj: one of «l'anima feroce» (94)) [present subjunctive · negative] said by Pier della Vigna > wish > negated
```

## Events

An event is an individual, and its arguments, attributes and contexts are stated about it (Neo-Davidsonian style).

- **Predicates are verb lemmas**, which can be checked in the verse. Senses are not chosen.
- **Roles are syntactic**, as in `skel`. Agent, theme and the like are not assigned. Only `Event.pairs()` turns a passive around.
- **A figure** has the id of `coref`: its canonical name, or a position in the canto. Pairs and companies are several figures.
- **Things** are arguments like persons. A rule about persons has to ask what a figure is.
- **Tense, mood, modals, voice** are attributes, from `skel.proposition()`.
- **A quote is an act of its own** (`Events.sayings`): who speaks to whom, from the speaker and addressee of the corpus, in the contexts
  of the verb that brings it in. *Non disse Cristo* (*Par.* 29:109) is `negated`. Its pairs have the label `speaks-to`.
- **A noun says what someone is to someone** (`Events.ties`): *lo mio maestro*, *figliuol d'Anchise*.
- **The poet calls upon someone** outside of any quote (`Events.calls`): *O muse*.

## Contexts

An event does not simply hold. It holds *in contexts*, listed from the outermost in. Without any, the poet tells it as having
happened (`told`). With speech alone, a figure says so (`claimed`).

| Kind | Decided by |
|---|---|
| `speech` | the quotes around it, each with its speaker |
| `negated` | *non*, *né*, *nessun*; also *sanza* with an infinitive |
| `condition` | *se* before a clause beside another. *Se* before a clause that is an object is "whether", thus `content` |
| `hypothetical` | conditional mood |
| `command`, `wish` | imperative, and *non* with an infinitive; subjunctive of a main clause |
| `aim` | *per*, *a*, *perché*, *acciò che*, *sì che* where the mood leaves open whether it comes about |
| `content` | a clause that completes a verb, with the verb and **whose** view it is: its subject, or the *mi* of *mi piace*. Not after *fare*, *vedere*, *cominciare* and the like, which say that it is done |
| `compared` | the picture of a simile: *come*, *quale*, *quanto*, *a guisa di*, *altrimenti che*. After *non altrimenti* the clause itself, and what follows with *che* is the fact (*Purg.* 9:34–40). Not *come* for "how", "when", "the more", nor *come vedi*, nor what someone of the canto does in fact: *come s'appressava Barbariccia* |

How they pass on:

- A clause that completes a verb or stands under it inherits everything. A coordinate clause inherits what stands over both.
- A relative clause inherits only the simile, unless it is subjunctive: *non vedea persona che 'l facesse* denies the doing too.
- Clauses of time, place and reason in the indicative are taken for granted: *quando li alti versi scrissi* is not part of
  the condition beside it.

**Measured** by reading each event in its verse, without commentary. Each canto was read before any rule was made from them:

| Canto | Events | Wrong contexts | Right |
|---|---|---|---|
| *Inf.* 26, after rules from *Inf.* 1, 5 and 13 | 177 | 21, of which 14 in two similes | 88% |
| *Purg.* 3, after rules from *Inf.* 26 | 185 | 9 | 95% |
| *Par.* 22, after all rules above | 186 | 10 | 95% |

The last two meet the aim of 95%, but each is one canto and one reader. *Par.* 22 has wrong, among others, a sworn wish taken for a condition (*S'io torni mai*, 106), a
verb left out of a condition (*e io ridendo*, 11) and *come* for "how" beside another clause (150).

| | Events | Told by the poet | Said, and claimed as true | In other contexts |
|---|---|---|---|---|
| *Inferno* | 6,072 | 2,167 | 1,886 | 2,019 |
| *Purgatorio* | 6,100 | 2,133 | 1,857 | 2,110 |
| *Paradiso* | 5,473 | 1,436 | 2,129 | 1,908 |

A third of all events are neither told nor claimed.

Of the 1,224 quotes, 1,119 are told by the poet, 55 are claimed by a speaker and 50 stand in other contexts, such as *come dicesse*. Read in
their verses, two of the 50 are wrong: at *Par.* 16:33 and 17:34 *non* and *né* deny how it is said, not that it is.

## What the rules miss

- *Sì ... che non* with a subjunctive is marked `aim`, though it can state a result (*Inf.* 1:44).
- The scope of a denial over several clauses, and of *alcuno* and *ciascuno*, is not analysed.
- *Vero è che*, *dico che* stay `content` though the speaker stands behind it.
- A prophecy is a claim in the future tense. Whether it counts as one is left to the reader.
- Who someone is said to be (*io fui da Montefeltro*) and what a simile likens to what are not listed as such.
- No word senses, no allegory.

## Graph of figures

`Event.pairs()` gives who does something that concerns whom. Together with sayings, commands, ties and calls these are the edges of the
[graph of figures](GRAPH.md).

## Presence

A figure is **shown** where the narration has it outside a simile, where it speaks or is spoken to, and where a speaker points at
it: *Vedi Parìs, Tristano*, *quell' altro ... è Opizzo da Esti*, *Ell' è Semiramìs*, *quivi è Alessandro*, *di qua punge quell' Attila*, *Rabano è qui*, or
orders a devil about: *Libicocco vegn' oltre*. It is only **mentioned** where a quote refers to it otherwise.
Where a figure leaves is seldom said, so only the verses that show it are given, no entrances or exits.

**Measured** against the verdicts of a model in `dante-analyze`: of 4,284 on a figure in a scene, 3,807 agree. Of the others, 60 were
drawn that no rule was made from and read in the verse. The rules were right in 28, so about 6% of all are wrong. About half of these
mistakes are stories within the narration (the Trojans whom the Harpies once chased, *Inf.* 13:11) and comparisons, half are figures who
are there but only spoken of (*Tesifón è nel mezzo*, *Inf.* 9:48).

## Code

| Module of [`dante_corpus/events/`](../dante_corpus/events/) | Content |
|---|---|
| `reading.py` | events, contexts, sayings, ties, calls |
| `graph.py` | edges of a canto and of the poem |
| `presence.py` | who is shown, who is mentioned |
| `stage.py` | who is somebody, and what a speaker points at |
| `tables.py` | the relation labels |

Examples read in the verse are in [`tests/test_events.py`](../tests/test_events.py). Rules made from a few cantos lose on the next one, so a new
measurement needs a canto not used before. How the views came about, and the graph made with a model before them, is in their [history](history/events/README.md).
