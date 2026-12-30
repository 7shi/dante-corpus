# Journey and scenes

Where the travellers are, who comes and goes, and the scenes this makes, each with its place, its figures and what happens. All of it is
computed from the [events](EVENTS.md) when it is asked for, by rules and two small tables written by hand. No model is involved.

```bash
uv run dante-corpus text scenes inferno 8                    # all scenes of a canto
uv run dante-corpus text scenes inferno 8:41                 # the scene of a verse
uv run dante-corpus text scenes inferno 8 --all              # also events without a figure, such as the scenery
uv run dante-corpus text journey inferno 8                   # places, figures and boundaries with their reasons
uv run dante-corpus text journey inferno 8 --raw             # what the rules give without the exceptions of this canto
```

```text
31-63  Stige  [quinto cerchio, Stige · iracondi e accidiosi]
  cast       Dante, Virgilio, Flegias, Filippo Argenti
  others     «le fangose genti» (59)
  mentioned  Bella degli Abati, mondo dei vivi, «gran regi» (49), Dio
    41 Virgilio: sospingere → Filippo Argenti
    42 «» Virgilio to Filippo Argenti, 42-42
```

**This is one reading of the poem.** Where a scene ends is a judgement about the work, unlike the annotations and what rules take from them. A
reader went through every canto and wrote down where the rules went wrong. No commentary was consulted for the boundaries.

## The journey

| Item | Rule | Exceptions are needed for |
|---|---|---|
| Where the travellers are | they go, are brought or are somewhere, told by the poet or said by one of them about what has happened; it holds until the next change, also into the next canto | places that the verse only describes, names a few verses later, or does not name |
| Who comes and goes | on stage from the first verse that shows a figure; it goes where the verse says so | groups that come without a word; those who leave without a verb of going; dreams and carvings |

The guide, and Stazio from *Purg.* 21 to 33, are with Dante by convention, since the verse seldom says so. A place without a name is given by its words
and their verse, which may be one of the canto before.

[`presence()`](EVENTS.md) also counts figures of a story that the narration tells, such as the Trojans of *Inf.* 13:11, since nothing in the grammar tells
them apart. They do not speak with the travellers, so they cut no scene and are listed as `others`.

### Exceptions

[`exceptions.tsv`](../resources/scenes/exceptions.tsv) has 200 rows: 62 for the *Inferno*, 90 for the *Purgatorio*, 48 for the *Paradiso*. Each names a
verse or a range (`lines`), how its first verse begins (`words`), what holds there and why (`reason`).

| `kind` | What holds |
|---|---|
| `place` | the travellers are here from the first verse on, and what the rules find in the range does not hold; `-` for no move |
| `aside` | not on the stage of the journey: figures and moves in it do not count |
| `vision` | the same, and it is a scene of its own, such as a dream |
| `apart` | the figure is away from the others in these verses |
| `enter` | the figure is on stage from here, and a main one; `-Name` for one who is not there at all |
| `among` | these figures, separated by `; `, are some of those who are on stage already, so no scene begins with them |
| `leave` | the figure goes here |
| `turn` | a place where a long scene could be divided |

`dante-corpus check` reports an exception whose verse reads otherwise. The tests also report one that changes nothing, as may happen
when an annotation is corrected. If the same exception comes again and again, mend the rule instead.

## Scenes

A scene begins where the travellers come to another place, where a main figure comes or goes, and where a vision begins or ends.

- It begins with a sentence and records its reasons.
- **A main figure** is one who speaks with the travellers or does something to them, or who has a name and speaks near them. One of a
  group that is there already does not begin a scene.
- Length plays no part. A scene may be a whole canto (*Par.* 6) or three verses (*Inf.* 8:76–78).

There are 172 in the *Inferno*, 140 in the *Purgatorio* and 86 in the *Paradiso*. In those of 36 verses or more, `turns` lists where another speaks,
as places where it could be divided. They are not divided.

| Field of a scene | Content |
|---|---|
| `first`, `last` | its verses (`lines` in JSON) |
| `region`, `cohort` | the circle, terrace or heaven, and the souls there; from [`regions.tsv`](../resources/scenes/regions.tsv), written by hand with the verses it rests on |
| `place`, `reasons` | where it is and why it begins |
| `company` | Dante, and his guide until they part |
| `cast`, `others` | main figures, and who else the poet shows |
| `aside` | who is seen in a dream, a vision or a carving |
| `mentioned` | who is only spoken of |
| `happens` | what the poet tells, in the order of the verse. A quote is an act of speech; what it says of figures stands under it as `claims` of its speaker |
| `similes` | verses told as a likeness |
| `turns` | see above |

```python
from dante_corpus import canto

c = canto("inferno", 8)
for scene in c.scenes():
    print(scene.first, scene.last, scene.place, scene.cast)
print(c.journey().place(41))                # where the travellers are at a verse
```

The place and the figures that a canto takes over from the one before it are read from the accepted annotations, also for a draft.

[Two examples](../examples/README.md) have a model write titles and a retelling from this.

## How far the rules go

Each canto from *Inf.* 9 on was read after the rules had been run on it, and rules were mended before exceptions were written. The table sets
what the rules alone gave, on cantos not used before, against the boundaries adopted in the end, without the beginning of the canto.
*Purg.* 9 and *Par.* 22 are not in it.

| Cantos | Adopted | Given by the rules | Not given | Given but dropped |
|---|---|---|---|---|
| *Inf.* 9–13 | 16 | 6 | 10 | 3 |
| *Inf.* 14–17 | 15 | 9 | 6 | 3 |
| *Inf.* 18–21 | 18 | 9 | 9 | 3 |
| *Inf.* 22–25 | 16 | 13 | 3 | 9 |
| *Inf.* 26–29 | 12 | 10 | 2 | 2 |
| *Inf.* 30–34 | 24 | 17 | 7 | 2 |
| *Purg.* 1–4 | 19 | 16 | 3 | 2 |
| *Purg.* 5–8 | 11 | 5 | 6 | 6 |
| *Purg.* 10–13 | 11 | 8 | 3 | 8 |
| *Purg.* 14–17 | 13 | 7 | 6 | 5 |
| *Purg.* 18–21 | 10 | 7 | 3 | 4 |
| *Purg.* 22–25 | 11 | 6 | 5 | 7 |
| *Purg.* 26–29 | 13 | 7 | 6 | 7 |
| *Purg.* 30–33 | 14 | 5 | 9 | 6 |
| *Par.* 1–6 | 8 | 5 | 3 | 3 |
| *Par.* 7–12 | 10 | 4 | 6 | 2 |
| *Par.* 13–18 | 10 | 3 | 7 | 2 |
| *Par.* 19–24, without 22 | 6 | 3 | 3 | 3 |
| *Par.* 25–29 | 6 | 2 | 4 | 5 |
| *Par.* 30–33 | 10 | 7 | 3 | 4 |

The rules left to a reader 37 of 101 boundaries in the *Inferno*, 41 of 102 in the *Purgatorio* and 26 of 50 in the *Paradiso*.

- In the *Purgatorio* they miss what has no verb of coming to a place: stairs between the terraces, dreams and visions. They add
  figures that are carved, voices that fly past and members of a crowd.
- In the *Paradiso* Dante does not notice his own rising, so only Mercurio, the Gemelli and the Empireo are found. The souls who come as lights and
  do not speak are exceptions too.

The table shows how far the rules agree with the reading, not how good the reading is. A [comparison](history/pipeline/README.md#the-scenes-against-the-first-ones)
with the scenes a model made is in the history.
