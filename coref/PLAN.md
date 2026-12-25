# Plan of the coreference layer

Read this first in a new session. [`README.md`](README.md) says what the layer is and how its files look; this file says
how the work goes, what is still to be done, and when it is finished.

**Now**: the generator, the checks and four tables are done. In [step 1](#1-pilot-one-canto-of-each-canticle) *Inferno* 10
is corrected. Next are the rows for [places](#places-qui-quivi-là-and-the-like), then the maintainer runs *Purgatorio* 14.

## Starting

```bash
git switch coref                 # never work on this layer in main
uv sync
make -C coref check              # Inf. 1, 5, 10, 13: 0 errors; 1, 8, 7 and 3 rows to read
uv run pytest -q tests/test_coref_*.py
ls tmp/coref/answers/*/          # what the maintainer has run so far (not in Git)
```

Read, in this order: [`README.md`](README.md) (format, checks, modules), [`CORRECTIONS.md`](CORRECTIONS.md) (what drafts
get wrong), [`QUESTIONS.md`](QUESTIONS.md) (what the model is asked). For changes of the grammar:
[`docs/EDITING.md`](../docs/EDITING.md).

### Working rules

- **Model runs are started by the maintainer.** Give the full command and wait. Checks without a model are free.
- **Commit only when told**, naming the files. No `Co-Authored-By` line.
- **`coref` is not pushed until the pull request is made.** `main` is published up to `b124e59`.
- No switching of branches and no change of annotations or of `dante_corpus/coref/` while a model runs, since questions
  are built as it goes.
- `coref/key/` is for scoring. No question, rule or prompt may be written from it.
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
- Mistakes of the grammar found on the way are corrected in the branch, in commits apart from the tables. If
  `main` needs one earlier, that commit is taken over.
- If `main` moves on, it is merged into `coref`. After a change of `annotations/`, `make -C coref check` shows the rows
  that no longer fit.
- `../dante-analyze` (branch `rearchitecture`) imports `dante_corpus.coref`. Its assembly runs only while this
  repository is on `coref`. Its redesign waits for this layer.

## State (2026-12-26)

| Part | State |
|---|---|
| Rules, questions, format, checks | done |
| *Inf.* 1, 5, 10, 13 | filled; 5, 10 and 13 corrected by hand |
| The other 96 cantos | open |
| Answers of *Inf.* 1, 5, 10, 13 | in `tmp/coref/answers/inferno/`; only needed for `ask.py --score`, which compares 1 and 5 with the key |

Known so far:

- Scored against the key, *Inf.* 1 has 152 of 152 figures right and *Inf.* 5 164 of 166, but the rules were developed
  on them. *Inf.* 13, not seen before, had 80% of 205 right (88% up to line 108, 63% after it). Options, questions and
  annotations were corrected since, and the effect is not measured.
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
| *Purg.* 14 | 144 | two souls who talk about the travellers before they talk to them; people told of in long speeches | |
| *Par.* 11 | 118 | Thomas tells the life of Francis, mostly without his name; Poverty as a person | |

*Inf.* 10: 194 of 241 positions right, so *Inferno* is generated and corrected. Of the 47 wrong, 15 lead to the right
word, *un'ombra* (53), which had no name; with them it is 87%. Seven causes make up most of the rest, see
[`CORRECTIONS.md`](CORRECTIONS.md). Corrected in the code since: *O Tosco* took the name of his people, the subject of a
passive was carried on without a question, a party counted as a name, *del duca* was not asked about, and the prompt
allowed *il padre di Guido Cavalcanti* for a name. `draft` now lists such descriptions.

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

Decided on 2026-12-25: the adverbs of place get rows for the place they mean, which helps `dante-analyze` to follow the
journey. There are 779: *là* 279, *qui* 192, *quivi* 94, *qua* 91, *lì* 72, *ivi* 28, *colà* 13, *costà* 4, *costì* 3,
*quici* 3. Generation grows by about 7% at most. Not among them are the adverbs of the way from a place (*quinci*,
*quindi*, *indi*) and *ci*, *vi* as adverbs. To be done once *Inf.* 10 has run and before *Purg.* 14, since questions are
built from this code:

1. `index.py` lists them as positions. They are adverbs and have no case, so they are not among the pronouns now. The
   Latin pronoun *qui* (3) stays out.
2. *Là*, *colà* or *quivi* before *dove*, *ove* or *onde* (about 110) introduces its own place, `(self)`, and is not asked about.
3. The others get a question of their own kind, with places as options and not persons. The answer is a noun phrase, an
   earlier adverb, or a name where the verse has no word for it (*là sù*, 10:12: the world above).
4. A value for no place in particular (*di qua, di là*, 5:43), beside `(anyone)`.
5. Tests, the format in [`README.md`](README.md), the prompt in [`QUESTIONS.md`](QUESTIONS.md).
6. The rows of *Inf.* 1, 5, 10 and 13 (9, 6, 12 and 5) are filled by hand. No canto is run again for them.

## 2. Generation

- 94 cantos. A trial with made-up answers counted 10,900 questions for all 100; at 52 seconds each, as in *Inf.* 13,
  that is up to 160 hours one after the other.
- Cantos do not depend on each other, so different cantos can run at once as far as the model service allows, each with
  its own `make ask` command. Never run the same canto twice at once: both would write the same answer file.
- Each canto has its own logs, `tmp/coref/answers/logs/<canticle>/NN.*.jsonl`. They are only for debugging.
- `tmp/` is not in Git. Answers should be backed up until the layer is merged.
- The rules are frozen while a canticle is generated. A change of the rules changes questions, and those are asked again.
- Order: *Inferno*, *Purgatorio*, *Paradiso*. Each canticle is drafted, checked and committed before the next, so that
  what is learned from it can still be used.

## 3. Check and correction

1. **Errors** of `check`: none may remain.
2. **To be read**: every item, by pattern across cantos. What is right stays as it is.
3. **Reading in full**: every position of every canto against the verse and the commentaries, as in the pilot, since a
   confident mistake shows in no check.
4. **Across cantos** (check to be written): one person under two names; a name that neither `entity` nor the verse
   supports in that canto; a soul that speaks but has no name although the commentaries give one.
5. **Sample**, after the reading: 200 positions drawn at random over each canticle and read against the commentaries, counted apart for
   questions, rules and names. With 95% right in the sample, the true share is between about 91 and 97%.
6. Corrections are recorded by pattern in [`CORRECTIONS.md`](CORRECTIONS.md).

The aim is about 95% after correction, not every position. Passages that commentators dispute follow the majority,
and are listed.

## 4. Integration

Once all 100 tables are in, the layer becomes part of the corpus like the others. This happens in the branch too.

- **Storage**: `annotations/` as a view `coref`, with its hash, editing and `dante-corpus check`. Whether the tables
  in `coref/` stay as a readable form or go is decided then.
- **`entity`**: the type `role` for *'l maestro*, *mio segnor*. The check that reports role nouns as misplaced asks for it.
- **API and CLI**: who is meant at a position, every mention of a figure in a canto, the parties of a quote; `skel`
  arguments with their figures filled in.
- **Scope**: the [boundary](../PLAN.md#architectural-boundaries) in `PLAN.md`, and the sentences in `docs/history/` that call
  coreference a non-goal, with a note of the date.
- **Documents**: format and rules move from here to `docs/`, history to `docs/history/coref/`.
- **Generator**: what is only needed to draft leaves the package (`dante_corpus/coref/`) for `tools/`, unless
  `dante-analyze` still uses it. The package itself may not import `dante_corpus.harness`
  (`tests/test_harness_boundary.py`).

## Finished when

- [ ] pilot read, its numbers written down, decision taken
- [ ] 100 tables, 0 errors, every canto read in full
- [ ] sample of each canticle at about 95%
- [ ] integration done, `dante-corpus check` and all tests pass
- [ ] tests here show that the figures, speakers and addressees of *Inf.* 1, 5 and 13 can be read through the API
- [ ] branch pushed, pull request reviewed and merged

After that the redesign of `dante-analyze` is reviewed (`../dante-analyze/REARCHITECTURE.md`). Nothing there is needed to
finish this layer.
