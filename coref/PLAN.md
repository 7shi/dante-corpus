# Plan of the coreference layer

Read this first in a new session. [`README.md`](README.md) says what the layer is and how its files look; this file says
how the work goes, what is still to be done, and when it is finished.

**Now**: all 100 tables are generated, read in full and corrected. The samples are 98% ([*Inferno*](#inferno)), 99%
([*Purgatorio*](#purgatorio)) and 97% ([*Paradiso*](#paradiso)) right. The names agree [across
cantos](#3-check-and-correction). The rows are in `annotations/`.
Next is step 4 of the [integration](#4-integration).

## Starting

```bash
git switch coref                 # never work on this layer in main
uv sync
make -C coref check              # 100 cantos, 0 errors, 508 rows to read, all looked at
uv run python tools/migration/coref.py    # the rows in annotations/ equal the tables here
uv run pytest -q tests/test_coref_*.py
ls tmp/coref/answers/*/          # what the maintainer has run so far (not in Git)
```

Read, in this order: [`README.md`](README.md) (format, checks, modules), [`CORRECTIONS.md`](CORRECTIONS.md) (what drafts
get wrong), [`QUESTIONS.md`](../experiments/coref/QUESTIONS.md) (what the model is asked). For changes of the grammar:
[`docs/EDITING.md`](../docs/EDITING.md).

### Working rules

- **Model runs are started by the maintainer.** Give the full command and wait. Checks without a model are free.
- **Commit only when told**, naming the files. No `Co-Authored-By` line.
- **`coref` is not pushed until the pull request is made.** `main` is published up to `b124e59`.
- No switching of branches and no change of annotations or of `dante_corpus/coref/` while a model runs, since questions
  are built as it goes.
- `experiments/coref/key/` is for scoring. No question, rule or prompt may be written from it.
- What an answer or a draft gets wrong is corrected in the table, not in the answer file.
- A mistake of the grammar is corrected through `EditSession`, with a preview, and recorded in
  `docs/history/*/CORRECTIONS.md`. The other layers are not changed for any other reason before [step 4](#4-integration).
- `../dante-la-el` is only read. The maintainer decides about the outside of this repository.

### Commentaries

In `../dante-la-el/texts/`, one file per canto (`ls ... | grep canto-10`):

| Folder | Work | Covers |
|---|---|---|
| `la/` | Serravalle, Latin translation and commentary; names people outright | all |
| `en/`, `en-oelsner/` | Carlyle; the same revised by Oelsner, with notes | *Inferno* |
| `en-purgatorio/` | Okey and Oelsner | *Purgatorio* |
| `en-paradiso/` | Wicksteed and Oelsner | *Paradiso* |
| `grc/` | Musurus, Greek verse; shows gender and number of a pronoun | *Inferno* |

## Branch

```text
b124e59  main, published
└ 80d9680  first commit of coref
  └ ...    all work on the layer
```

- One pull request, made when the [conditions](#finished-when) are met. The branch is pushed only then.
- Commits are divided by purpose. A correction of the grammar found on the way goes into one commit with the rows of the
  tables that change because of it, apart from other work on the tables. If `main` needs one earlier, only its part
  outside `coref/` is taken over.
- If `main` moves on, it is merged into `coref`. After a change of `annotations/`, `dante-corpus check` shows the rows
  that no longer fit.
- `../dante-analyze` (branch `rearchitecture`) imported the questions from `dante_corpus.coref`, so its assembly no longer
  runs. Its redesign waits for this layer and is adapted to it.

## State (2026-12-29)

| Part | State |
|---|---|
| Rules, questions, format, checks | done |
| *Inferno* | filled, read in full and corrected by hand; 98% right in the sample |
| *Purgatorio* | filled, read in full and corrected by hand; 99% right in the sample |
| *Paradiso* | filled, read in full and corrected by hand; 97% right in the sample |
| Check across cantos | done: 395 names compared, five rows corrected |
| Answers of *Inf.* 1, 5, 10, 13 | in `tmp/coref/answers/inferno/`; only needed for `python -m experiments.coref.scoring`, which compares 1 and 5 with the key |

Known so far:

- Scored against the key, *Inf.* 1 has 152 of 152 figures right and *Inf.* 5 164 of 166, but the rules were developed
  on them. *Inf.* 13, not seen before, had 80% of 205 right (88% up to line 108, 63% after it). Options, questions and
  annotations were corrected since, and the effect is not measured.
- The 29 cantos of *Inferno* generated together had 85.2% of 5,189 positions right before correction, see
  [below](#inferno). The 31 of *Purgatorio* had 80.2% of 5,601, see [below](#purgatorio).
- Mistakes cluster: one of two figures taken for the other, *we* and *you* that take in the other traveller, the
  nearest noun instead of the one meant, a name for what has none. One wrong link carries over to all that points to it.
- A confident mistake shows no sign. The list to be read finds only part of them, so new cantos are read in full.
- One question per call is better than a running conversation, and a prose reading as context changed nothing. This
  is settled and need not be tried again.
- Model so far: `google:gemma-4-31b-it`, or the same locally as `ollama:gemma4:31b-it-qat`.

## 1. Pilot: one canto of each canticle

*Inf.* 10, *Purg.* 14, *Par.* 11, in this order. They were not used to develop the rules, and each is hard in its
own way.

| Canto | Questions, at most about | What it tries | Right before correction |
|---|--:|---|---|
| *Inf.* 10 | 145 | two souls that take turns, Farinata and Cavalcante; *cui Guido vostro* | 80% of 241 |
| *Purg.* 14 | 144 | two souls who talk about the travellers before they talk to them; people told of in long speeches | 65% of 188, then 74% |
| *Par.* 11 | 118 | Thomas tells the life of Francis, mostly without his name; Poverty as a person | 68% of 120, then 69% |
| *Inf.* 18 | 99 | added for its 13 questions about places, and to see the corrections made after *Inf.* 10 | 86% of 160 |

*Inf.* 10: 194 of 241 positions right, so *Inferno* is generated and corrected. Of the 47 wrong, 15 lead to the right
word, *un'ombra* (53), which had no name; with them it is 87%. Seven causes make up most of the rest, see
[`CORRECTIONS.md`](CORRECTIONS.md). Corrected in the code since: *O Tosco* took the name of his people, the subject of a
passive was carried on without a question, a party counted as a name, *del duca* was not asked about, and the prompt
allowed *il padre di Guido Cavalcanti* for a name. `draft` now lists such descriptions.

*Inf.* 18: 138 of 160 right. A name in another form (*Taïde*) counts as right in all counts.

*Purg.* 14 and *Par.* 11 are under 80%, 122 of 188 and 81 of 120, and the cause is clear. A few answers to the question who a
figure is were wrong, and each spread over all positions of the figure:

| Cause | Positions wrong | Corrected in |
|---|--:|---|
| Guido da Montefeltro for the speaker who says *ch'io fui Guido del Duca* (*Purg.* 14:81): after *che* the name was not linked to *io*, so the model was asked. Six cantos have the like | 14 | `links.py` |
| San Pietro for Thomas, whom only canto 10 names: the question now lists the persons of the canto before | 10 | `questions.py` |
| Both names for one of two: such an answer is sent back | 11 | `questions.py` |
| The Arno for a grandson: a place for a person is sent back | 7 | `questions.py` |
| A call to someone else than the listener: such verbs are asked about, 9 in the whole poem | 2 | `frame.py` |
| Wrong grammar: [pattern 61](../docs/history/morph/CORRECTIONS.md) | 4 | `annotations/` |

The other 57 are misread, or lack a name that only the commentaries give. Both cantos were then asked
again where a question or a check had changed:

| | Before | After | What changed |
|---|--:|--:|---|
| *Purg.* 14 | 65% (122 of 188) | 74% (136 of 185) | the speaker of 14:77 is Guido del Duca. The speaker of 14:29 is now taken for Rinieri, and the grandson for a descendant of Dante |
| *Par.* 11 | 68% (81 of 120) | 69% (83 of 120) | the speaker is now taken for Beatrice: the persons of the canto before did not help. *L'un* (37) is taken for Domenico |

So both stay under 80%, and what is left is mostly misread by the model. The questions are not fitted further to these two
cantos. After *Inferno* one unseen canto of each of the two canticles is run, before they are generated. A speaker who goes
on from the canto before is corrected by hand.

Asking again showed two faults of `ask.py`, both corrected: an answer that a newer check refuses was used again, and stored
answers after the last question asked were lost from the file. Also *del Duca* in *Guido del Duca* was asked about as somebody else.

For each canto:

1. The maintainer runs `make -C coref ask CANTICLE=inferno CANTO=10 MODEL=google:gemma-4-31b-it` (one to two hours).
   The same command goes on after an interruption.
2. `make -C coref draft CANTICLE=inferno CANTO=10`. Copy the drafted table to `tmp/`, so that the corrections can be
   counted against it.
3. `make -C coref check`, `uv run python coref/layer.py check inferno -c 10 --notes`, and
   `make -C coref show CANTO=10` for the verse with the figures beside it.
4. Read **every** position against the verse and the commentaries, and correct the table.
5. Count the positions right before correction. A position counts as wrong if it leads to the wrong figure, also
   when the mistake lies in a row it points to. Write the share into the table above.
6. Sort the mistakes by cause: option missing, no question asked, wrong rule, wrong annotation, misread by the
   model. All but the last are corrected in code or corpus, with a test. A question is not tuned to a single verse.
7. Record the patterns in [`CORRECTIONS.md`](CORRECTIONS.md), report, and ask before the commit.

A clear fault of a question or a rule is corrected for the cantos to come. The canto at hand is corrected by hand and
not run again.

**Decision after the pilot**, for each canticle by its own canto and not by the average of the three. Drafts are
corrected by hand in any case, so correcting is preferred to running again.

| Right before correction | Then |
|---|---|
| 80% or more | generate the canticle and correct it |
| under 80%, cause clear | correct the cause, then generate the canticle and correct it |
| under 80%, cause not clear | run another unseen canto of that canticle |

### Places: *qui*, *quivi*, *là* and the like

Decided on 2026-12-25 and done on 2026-12-26: the adverbs of place have rows for the place they mean, which helps
`dante-analyze` to follow the journey. There are 779: *là* 279, *qui* 192, *quivi* 94, *qua* 91, *lì* 72, *ivi* 28,
*colà* 13, *costà* 4, *costì* 3, *quici* 3. Generation grows by about 7% at most. Not among them are the adverbs of the
way from a place (*quinci*, *quindi*, *indi*) and *ci*, *vi* as adverbs.

- *Là*, *colà* or *quivi* before *dove*, *ove* or *onde* (about 110) introduces its own place, `(self)`, and is not asked about.
- The others get one question each, of the kind `Place`. It offers things and places, not persons, and takes a name
  where no phrase fits (*là sù*, 10:12: *mondo dei vivi*).
- The model had 9 of 16 right: 7 of 13 in *Inf.* 18, one of two in *Purg.* 14, one of one in *Par.* 11. Two of the seven
  mistakes were *di qua, di là*, which is no longer asked about and is `(anywhere)`. Places are read with special care.

## 2. Generation

- 93 cantos. A trial with made-up answers counted 10,900 questions for all 100; at 52 seconds each, as in *Inf.* 13,
  that is up to 160 hours one after the other.
- Cantos do not depend on each other, so different cantos can run at once as far as the model service allows, each with
  its own `make ask` command. Never run the same canto twice at once: both would write the same answer file.
- Each canto has its own logs, `tmp/coref/answers/logs/<canticle>/NN.*.jsonl`. They are only for debugging.
- `tmp/` is not in Git. Answers should be backed up until the layer is merged.
- The rules are frozen while a canticle is generated. A change of the rules changes questions, and those are asked again.
- Order: *Inferno*, *Purgatorio*, *Paradiso*. Each canticle is drafted, checked and committed before the next, so that
  what is learned from it can still be used.

### Inferno

The 29 cantos besides 1, 5, 10, 13 and 18, read in full beside the translation and notes of Carlyle and Oelsner; Serravalle
only where these leave a doubt. A name in another form counts as right. Share right before correction:

| Right | Cantos |
|---|---|
| 90% or more | 2, 6, 8, 14, 15, 16, 24, 31, 33, 34 |
| 80 to 89% | 3, 4, 7, 9, 11, 12, 17, 19, 20, 21, 22, 23, 26, 27 |
| 75 to 79% | 28, 29, 30, 32 |
| under 75% | 25 (57%): five thieves who change shape, taken for each other |

All together 85.2%, 768 of 5,189 positions wrong. What went wrong is listed by pattern in
[`CORRECTIONS.md`](CORRECTIONS.md#inferno-234). Two things concern the cantos to come:

- About 60 positions, mostly nouns that point to a figure, were not asked about (*fiera*, *scorta*, *anima*). They have
  to be looked for while reading.
- *Tale* and *cotale* that stand for a person, and *quale* that stands alone, were adjectives in the grammar and had no
  row. They are pronouns now ([pattern 63](../docs/history/morph/CORRECTIONS.md)), so the cantos to come are asked about them.

Sample of all 34 cantos after correction: 196 of 200 positions right, 98%; the true share is between about 95 and 99%.
Wrong were 3 of 66 answered by a question and 1 of 113 settled by a rule, none of 21 that introduce or name a figure. The
sample was read by the same reader as the tables, who saw the figure given, so it finds slips rather than shared misreadings.
The commentaries were opened again only for the doubtful ones. The four, now corrected, with the like looked for in all cantos:

| Place | Was | Is |
|---|---|---|
| 7:60 *ci* | the travellers | "on it", the *zuffa*; a locative in the grammar now, so it has no row |
| 21:102 *gliel'* | the *raffi* | the *groppone* |
| 23:26 *imagine* | Dante | no figure, no row |
| 23:76 *un*, and *me* in 79 | Catalano | one of the two; no source says which |

### Trial of Purgatorio and Paradiso

One canto of each that had not been seen, after what the pilot corrected, read in full beside Oelsner; Serravalle where he
leaves a doubt. Both are over 80%, so both canticles are generated and corrected.

| Canto | Rows | Right before correction | What went wrong |
|---|--:|--:|---|
| *Purg.* 8 | 183 | 84% | one speaker, Nino, taken for Currado, whom he calls; what follows from it |
| *Par.* 17 | 120 | 85% | Cacciaguida taken for Beatrice where he is a *piota* or a *luce* |

### Purgatorio

The 31 cantos besides 8 and 14, read in full beside the translation and notes of Okey and Oelsner. Serravalle was
read afterwards, for the sample and for about 200 lines with a name, a doubt or a corrected grammar. Counted as for *Inferno*. Share right before correction:

| Right | Cantos |
|---|---|
| 90% or more | 11, 21 |
| 80 to 89% | 1, 2, 4, 6, 9, 10, 12, 13, 16, 17, 19, 22, 23, 25, 27, 31, 33 |
| 75 to 79% | 3, 15, 20, 26, 29, 32 |
| under 75% | 5, 18, 24, 30 (71 to 72%), 28 (62%), 7 (55%) |

All together 80.2%, 1,106 of 5,601 positions wrong, by pattern in [`CORRECTIONS.md`](CORRECTIONS.md#purgatorio-133). The
lowest have one cause each, a wrong answer about a speaker or a figure that is described before it is named: Sordello and
Virgilio exchanged in 7, *una donna soletta* without a name in 28. 30 places of the grammar and 6 rows of `entity` were wrong, see
[pattern 64](../docs/history/morph/CORRECTIONS.md) and the [entity corrections](../docs/history/entity/CORRECTIONS.md#3-post-adoption-review-december-2026).

Sample of all 33 cantos after correction: 198 of 200 positions right, 99%; the true share is between about 96 and 100%. The same reader
drew and read it, first from the verse alone, which found the two below, then beside Oelsner and Serravalle, which found no more. The two, now corrected:

| Place | Was | Is |
|---|---|---|
| 7:123 *si chiami* | Dio, who gives it | the *probitate*, which is to be called his |
| 20:136 *tutti* | anyone | the souls of the mountain |

### Paradiso

The 31 cantos besides 11 and 17, read in full beside the translation of Wicksteed, the notes of Oelsner and Serravalle. Counted
as for *Inferno*. Share right before correction:

| Right | Cantos |
|---|---|
| 80 to 89% | 1, 3, 4, 7, 10, 18, 21, 24, 26, 27, 28, 31, 32 |
| 75 to 79% | 2, 5, 19, 22, 25, 30 |
| 70 to 74% | 9, 15, 16, 20, 23, 29, 33 |
| under 70% | 6, 14 (67%), 13 (62%), 8 (60%), 12 (56%) |

All together 77.5%, 906 of 4,027 positions wrong, by pattern in [`CORRECTIONS.md`](CORRECTIONS.md#paradiso-133). The souls are
lights here, named late or only by the commentaries, so one wrong answer about a light reaches everything it says: Carlo Martello
as Giustiniano in 8. In 12 and 13 much is only the form of the name or a light left without one. 38 places of the grammar and
3 rows of `entity` were wrong, see [pattern 65](../docs/history/morph/CORRECTIONS.md) and the
[entity corrections](../docs/history/entity/CORRECTIONS.md#3-post-adoption-review-december-2026).

Sample of all 33 cantos after correction: 194 of 200 positions right, 97%; the true share is between about 94 and 99%. The same
reader drew and read it from the verse, with the target in view, and opened the commentaries for the doubtful ones. The six, now corrected:

| Place | Was | Is |
|---|---|---|
| 9:94 *mi*, 9:96 *io* | "his words", as speaker of 9:84 | Folco |
| 14:10 *vi* | Tommaso d'Aquino | the spirits, to whom Beatrice speaks |
| 19:40, the speaker | a soul in heaven | the eagle |
| 20:35 *mi* | the murmur of the eagle | the eagle |
| 27:75 *li* | the *sembianti* | Dante's sight; a dative in the grammar now |

Four of them come from who speaks, so the speaker and listener of every quote of *Paradiso* were read once more. This found five
more wrong: 8:44, 20:31 (the listener), 20:82, 21:113 (the listener) and 23:46.

## 3. Check and correction

1. **Errors** of `check`: none may remain.
2. **To be read**: every item, by pattern across cantos. What is right stays as it is.
3. **Reading in full**: every position of every canto against the verse and the commentaries, as in the pilot, since a
   confident mistake shows in no check.
4. **Across cantos** (done 2026-12-29): one person under two names; a name that neither `entity` nor the verse
   supports in that canto; a soul that speaks but has no name although the commentaries give one. All names were listed and
   compared with each other, with `entity`, and with the `entity` mention at the same word. Corrected: *Inf.* 2:94 *Maria* →
   Maria Vergine, *Par.* 16:34 *Gabriele* → Arcangelo Gabriele, *Inf.* 17:21 Germania (Lamagna) and 20:61 Lago di Garda
   (Benaco) as in `entity`, *Par.* 1:55 *qui* the world of the living and not Terra. Where table and `entity` still differ at one word, the
   word means a people and the table the person (*Tosco* Dante, *Greco* Sinone), or `entity` has Dante where the table has
   `narrator`; *Inf.* 5:23 *colà dove si puote* stays without a name. The speakers without a name were read as a list, without opening the
   commentaries again; none was given a name.
5. **Sample**, after the reading: 200 positions drawn at random over each canticle and read against the commentaries, counted apart for
   questions, rules and names. With 95% right in the sample, the true share is between about 91 and 97%.
6. Corrections are recorded by pattern in [`CORRECTIONS.md`](CORRECTIONS.md).

The aim is about 95% after correction, not every position. Passages that commentators dispute follow the majority,
and are listed.

## 4. Integration

The layer becomes part of the corpus like the others: `annotations/` is the only copy, and `experiments/generate.py` makes a
draft of that form from the text alone. Such a draft is not the corrected layer; 65 to 86% of its positions were right.
The needs of this repository decide. `dante-analyze` is adapted to it afterwards.

Settled:

- **Rows sit on tokens**: an unexpressed subject on its verb, speaker and addressee on the first word of the quote. No two
  quotes share that word.
- **Named nouns stay in `coref`**, and `entity` gets no type `role`: a second copy would have to be kept in step.
- **The eight older hashes do not move.** `coref` is added at the end.
- **A draft may lack coreference**, since the grammar is made first. The accepted tree may not.
- **The package keeps what checks and reads.** Questions, answers, drafting and scoring go to `experiments/`.
- **Choices that disagree in gender, number or person stay on offer**, with a remark. Of 4,175 questions with such a choice, 382
  had the right answer only among them (*gente* with a plural verb, *ciascun* for one of four). Where the model took one, 259 of
  321 were right. Choices that would be an *error* are not offered: random answers to all questions, twice over,
  gave 200 drafts without an error.

Steps, one commit each:

1. **Storage** (done): the view `coref`, its hash, editing, `dante-corpus check`. Moved by
   [`tools/migration/coref.py`](../tools/migration/coref.py), which also compares the view with the tables here.
2. **Generation** (done): [`generate.py`](../experiments/generate.py) goes on from grammar and entities to the questions, with
   `plan`, `run` and `replay` ([how it works](../docs/WORKFLOW.md#coreference)). The code is in `experiments/coref/`.
   - What a reply is sent back for is now said in the question. About 145 of 9,800 were asked again: 115 for a line
     outside the verses shown, 27 for several names where one person is meant, 2 for the form, 1 for a place instead of a person.
     The effect is not measured, and neither is a run with a model since the move.
   - `make -C coref ask` and `draft`, named further up in this plan, are gone. The answers in `tmp/coref/answers/` belong to them:
     `python -m experiments.coref.scoring` still reads them, a replay does not.
3. **API and CLI** (done): `Canto.figures()`, `figure()`, `referent()`, `parties()` and `arguments()`, and the commands `text coref`,
   `figures`, `speech` and `skel --figures` ([reference](../dante_corpus/README.md#who-is-meant-corefreadingpy)). Tested on *Inf.* 1, 5 and 13.
   Found on the way: nouns that mean a known figure but have no row, such as *quell' anime offense* (*Inf.* 5:109), stand for themselves.
   How many there are is not counted.
4. **Documents and clearing up**: format and rules move from here to `docs/`, history to `docs/history/coref/`; the
   [boundary](../PLAN.md#architectural-boundaries) in `PLAN.md`, and the sentences in `docs/history/` that call coreference a
   non-goal, are changed with a note of the date; the tables here are compared once more and removed.

## Finished when

- [x] pilot read, its numbers written down, decision taken
- [x] 100 tables, 0 errors, every canto read in full
- [x] sample of each canticle at about 95% (*Inferno* 98%, *Purgatorio* 99%, *Paradiso* 97%)
- [ ] integration done, `dante-corpus check` and all tests pass
- [x] tests here show that the figures, speakers and addressees of *Inf.* 1, 5 and 13 can be read through the API
- [ ] branch pushed, pull request reviewed and merged

After that the redesign of `dante-analyze` is reviewed (`../dante-analyze/REARCHITECTURE.md`). Nothing there is needed to
finish this layer.
