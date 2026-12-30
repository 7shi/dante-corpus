# dante_corpus

The Python API and CLI read the views of one accepted canto: the annotations, and what is derived from them.
Queries run offline. Complete the [first checkout](../README.md#first-checkout)
before using the examples. Prefix CLI commands with `uv run` outside
the activated environment.

## CLI

```bash
dante-corpus check [<canticle> [-c <selection>]]
dante-corpus list canticles
dante-corpus list cantos <canticle>

dante-corpus text lines|tokens|morph|case|np|dep|phrase|skel|links|candidates|entity <canticle> <reference> [--format text|json]
dante-corpus text morph <canticle> <reference> --gloss [--format text|json]
dante-corpus text coref|speech <canticle> <reference> [--format text|json]
dante-corpus text figures <canticle> <reference> [--name N] [--format text|json]
dante-corpus text events|graph|presence <canticle> <reference> [--figure F] [--format text|json]     # graph also: --things
dante-corpus text scenes <canticle> <reference> [--all] [--format text|json]     # the scenes that hold these verses
dante-corpus text journey <canticle> <canto> [--raw] [--format text|json]
dante-corpus graph [--figure F] [--things] [--format text|json]     # the whole poem
dante-corpus text skel <canticle> <reference> --figures [--format text|json]
dante-corpus text proper-noun <canticle> <reference> [--format text|json|tsv]
dante-corpus text glossary <canticle> <reference> [--flag F] [--format text|json]
dante-corpus glossary lookup <word>... [--places] [--format text|json]
dante-corpus glossary search [<text>] [--pos P] [--flag F] [--category C] [--lang L] [--places] [--format text|json]
dante-corpus quote show <canticle> <canto> [--format xml|json]
dante-corpus canto show <canticle> <canto> [--format text|json]
dante-corpus hash <canticle> <canto> [--format text|json]

dante-corpus verb forms <infinitive> [--mood M] [--tense T] [--person 1|2|3] [--number sg|pl] [--gender m|f] [--all] [--format text|json]
dante-corpus verb analyze <word>... [--infinitive <infinitive> | --any] [--format text|json]
```

`<reference>` accepts a canto number or line range (`1`, `1:1-12`).
`text glossary`, `text morph --gloss` and `glossary` need the [glossary tables](#glossary-glossarypy).

```bash
dante-corpus text morph  inferno 1:1-2
dante-corpus text morph  inferno 1:79 --gloss
dante-corpus text phrase inferno 1:1-3
dante-corpus text skel   inferno 1:67-78
dante-corpus text links  inferno 1:100-106
dante-corpus text candidates inferno 1:51
dante-corpus text entity inferno 1:70-78 --format json
dante-corpus text coref  inferno 5:100-107
dante-corpus text speech inferno 13
dante-corpus text figures inferno 5 --name "Francesca da Rimini"
dante-corpus text skel   inferno 5:104-107 --figures
dante-corpus text events inferno 13:103-108
dante-corpus text graph  inferno 5 --figure Francesca
dante-corpus text scenes inferno 8:41
dante-corpus text proper-noun inferno 1:67-74 --format tsv
dante-corpus hash        inferno 1

dante-corpus text glossary inferno 1 --flag false_friend
dante-corpus glossary lookup fu Virgil --places
dante-corpus glossary search ship
dante-corpus glossary search --pos verb --flag archaic
```

---

## Directory Layout

```text
src/       <canticle>/NN.txt    Italian source lines (one line per file line)
quotes/    <canticle>.xml       Speech-quote tree (see quotes/README.md)
annotations/ <canticle>/NN.jsonl  All annotation views, one record per token
resources/events/verbs.tsv        Relation labels of verbs
resources/glossary/ {entities,lexicon,foreign}.tsv  Glosses of names, words and foreign passages
```

---

## Public API

### Corpus Access & Canto Selection (`api.py`)

```python
canticles() -> tuple[str, ...]
cantos(canticle: str) -> tuple[int, ...]
canto(canticle: str, number: int, *, annotation_root=None, glossary_root=None) -> Canto
ref(spec: str) -> tuple[Line, ...]        # e.g. "inferno 1:1-12"
entity_glossary(*, root=None) -> dict[tuple[str, str], EntityGloss]       # (canonical, category)
lexicon(*, root=None) -> dict[tuple[str, str], tuple[LemmaSense, ...]]    # (lemma, pos)
foreign_glosses(*, root=None) -> tuple[ForeignGloss, ...]
Glossary(*, root=None, annotation_root=None)                              # lookup without a canto
```

The check command accepts `-c` or `--cantos` after a canticle name. Selection helpers include `CANTO_SPEC_HELP`, `parse_canto_spec(spec)`, `select_cantos(canticle, spec)`, and `check_canto_spec(canticles, spec)`.

### `Canto` Methods

```python
c = canto("inferno", 1)
c.line(number) -> Line
c.lines(start=1, end=None) -> tuple[Line, ...]
c.unit_ranges() -> tuple[tuple[int, int], ...]   # inclusive verses of each parse unit
c.enclosing_unit_range(start_line, end_line) -> tuple[int, int]
c.quotes()   -> tuple[QuoteSpan, ...]
c.quote_tokens(span, *, own=False) -> tuple[tuple[int, int], ...]
c.enclosing_quote(pos) -> QuoteSpan | None
c.quote_frame(span) -> QuoteFrame
c.morph()    -> dict[int, tuple[MorphRow, ...]]
c.case()     -> dict[int, tuple[CaseRow, ...]]
c.case_slots() -> tuple[CaseSlot, ...]    # one per pronoun component
c.np()       -> tuple[NPSpan, ...]        # nested forest
c.np_rows()  -> dict[int, tuple[NPSpan, ...]]  # flat spans
c.dep()      -> dict[int, tuple[DepRow, ...]]
c.phrases(start=1, end=None)  -> tuple[Phrase, ...]  # serve-time, from dependencies and morphology
c.bracketed(start=1, end=None) -> dict[int, str]     # line -> text with nested brackets
c.skel()     -> tuple[SkelTuple, ...]
c.skel_rows() -> dict[int, tuple[SkelRow, ...]]  # before grouping
c.links()    -> tuple[Link, ...]          # positions that syntax makes co-refer
c.open_mentions(start=1, end=None) -> tuple[Mention, ...]  # pronouns and unexpressed subjects
c.candidates(mention, lines=9) -> tuple[Candidate, ...]    # phrases it could refer to
c.entities() -> tuple[EntityMention, ...]
c.coref() -> tuple[CorefRow, ...]                             # the stored rows
c.figures() -> tuple[Figure, ...]                             # who and what is meant, with every mention
c.figure(name) -> Figure                                      # by name or id; KeyError if not there
c.referent(position) -> Referent | None                       # who is meant at a position
c.parties(quote) -> Parties                                   # speaker and addressee of a quote
c.arguments(predicate) -> tuple[tuple[SkelArg, Referent | None], ...]    # of a tuple of c.skel()
c.events() -> Events                                          # predicates with figures and contexts
c.graph(*, things=False) -> tuple[Edge, ...]                  # who does something that concerns whom
c.presence() -> tuple[Presence, ...]                          # who is on stage, who is only spoken of
c.journey(*, raw=False) -> Journey                            # places, comings and goings
c.scenes(*, everything=False) -> tuple[SceneView, ...]        # place, figures and what happens, by scene
c.proper_nouns() -> tuple[EntityMention, ...]
c.glossary() -> CantoGlossary             # glosses attested in this canto
c.tokens(start=None, end=None) -> tuple[Token, ...]  # morphology and glosses of each token
c.hashes()   -> dict[str, str]            # view -> sha256
```

`c.proper_nouns()` filters `c.entities()` to `proper` and `demonym`, preserving
source order, repeated occurrences and entity IDs. Use `m.text` for the
surface form and `m.canonical` for the normalized name. A name inside a
periphrasis is included when it has its own mention.

`text proper-noun` supports the same text and JSON output as `text entity`.
With `--format tsv`, each verse gets one headerless row containing its
number and the surface forms that start there, separated by tabs. Verses
without names get just the number. The data comes from the current
annotations, so values can differ from the retired `proper_noun/` files in Git history.

### Core Data Types

All of them, and `SkelArg`, are importable from the package root (`from dante_corpus import DepRow, SkelTuple`).

| Type | Module | Fields / Notes |
| :--- | :--- | :--- |
| `Line` | `api.py` | `no`, `text`, cached `tokens` (alphabetic tokens) and `token_spans` (`(token, start_col, end_col)`, 0-based columns) |
| `QuoteSpan` | `quotes.py` | `quote_id`, `start_line`, `end_line`, `start_col`, `end_col`, `marker`, `head`, nested `children` (columns are 0-based and `end_col` is excluded) |
| `QuoteFrame` | `quotes.py` | `quote_id`, `verbal_inquits`, `elliptical_speakers`, `vocatives`, `first_person`, `second_person` (see Quotes in Token Coordinates below) |
| `MorphRow` | `morph.py` | `word`, `lemma`, `pos`, `gender`, `number`, `person`, `tense`, `mood`, `note` (closed vocabularies: `CLOSED_ATOMIC_POS`, `MOOD_TENSES`; helpers: `feature_violations`, `pronoun_lemma_violations`, `is_verbal`, `clitic_features` — an enclitic's person/number/gender from its lemma component) |
| `CaseRow` | `case.py` | `line`, `token`, `word`, `case` (helpers: `scope_slots`, `case_index`) |
| `CaseSlot` | `case.py` | `line`, `token`, `slot_idx`, `word`, `lemma`, `pos`, `case`, `person`, `number`, `gender`, `is_relative`, `antecedent`, `is_pleonastic`, `is_adverbial` (see Pronoun Slots below) |
| `NPSpan` | `np.py` | `line`, `start`, `end`, `head`, `text`, serve-time `np_id`, nested `children` |
| `DepRow` | `dep.py` | `line`, `token`, `word`, `deprel`, `head_line`, `head_token` (helpers: `index`, `np_role`) |
| `Phrase` | `phrase.py` | `kind` (`verbal`/`dependent`), `deprel`, `head`, `tokens`, `pieces` (contiguous runs; several when discontinuous); `bracket()` renders them (see Phrase Bracketing below) |
| `SkelTuple` / `SkelArg` | `skel/` | `line`, `token`, `word`, `skel_id`, `args` (helpers: `antecedent`, `pro_drop_features`, `implicit_subject_kind`, `arg_conjuncts`, `proposition`, `arg_np`, `arg_entity`, `derive_unit`, `canonicalize_unit`) |
| `Mention` | `links.py` | `line`, `token`, `part` (`""` the word, `subj` the unexpressed subject, `0`, `1`... a fused pronoun) |
| `Link` / `Candidate` | `links.py` | see Links and Candidates below |
| `Token` | `glossary.py` | `line`, `token`, `word`, `morph` (`MorphRow`), `senses` (`LemmaSense`), `names` (`EntityGloss`), `foreign` (`ForeignGloss`) |
| `EntityMention` | `entity.py` | `start_line`, `start_token`, `end_line`, `end_token`, `text`, `mention_type`, `category`, `canonical` |

### Quotes in Token Coordinates (`quotes.py`)

A `QuoteSpan` has character columns, while the annotation views address `(line, token)`. These
functions connect the two. They are also `Canto` methods, except `walk_quotes`.

```python
walk_quotes(spans)                    # (span, depth) pairs, parents first
quote_tokens(c, span, own=False)      # positions inside; own=True leaves out nested quotes
enclosing_quote(c, (65, 1))           # innermost quote around a token, or None
quote_frame(c, span)                  # syntactic cues for the span
```

| `QuoteFrame` field | Content |
| :--- | :--- |
| `verbal_inquits` | Reporting verbs outside the quote, as `predicate`, `subjects` and `addressees` (roles `iobj` and `obl:a` in `skel`). `(0, 0)` is an implicit subject. An addressee at the predicate's own address is a fused clitic (*Rispuosemi*). |
| `elliptical_speakers` | A nominal that introduces speech without a verb (*E io a lui:*), as `speaker` and `addressees`. |
| `vocatives` | Tokens with the `vocative` relation or case. |
| `first_person`, `second_person` | Pronouns of that person and finite verbs with an implicit subject of that person. |

The last three leave out nested quotes. A frame reads dependencies only between the quote and the
text right around it. When a reporting clause interrupts a speech, the resumed part attaches to
the first part and its own frame has no inquit. An `obl:a` argument is not always a person
(*ad una voce*). Resolving who speaks is left to downstream projects.

### Pronoun Slots (`case.py`)

`c.case_slots()` splits fused forms, so *sen* gives a reflexive `si` and an ablative `ne`. `lemma`
belongs to the component and `pos` to the whole token. Standalone pronouns keep the features of
their morphology row. Fused components take the lexical features of the clitic.

| Field | Meaning |
| :--- | :--- |
| `is_relative`, `antecedent` | A relative pronoun, and the head of its `acl:relcl` clause. The antecedent is `None` for a free relative or one inside a finite adverbial clause. |
| `is_pleonastic` | Passive or impersonal `si`, or a reflexive that `skel` does not cite as an object or oblique. |
| `is_adverbial` | `ci`, `vi` or `ne` in the locative, ablative or genitive. |

### Implicit Subjects (`skel/io.py`)

`skel.implicit_subject_kind(pred, dep_idx, kids_idx, morph_idx, case_idx)` tells apart the
predicates whose `subj` is `(0, 0)`. It returns `""` for any other predicate.

| Kind | Example |
| :--- | :--- |
| `finite_pro_drop` | *mi ritrovai* (*Inf.* 1:2) |
| `impersonal` | *Per me si va* (3:1) |
| `nonfinite` | *a trattar* (1:8) |
| `verbless_head` | *E io a lui:* (1:130) |

`skel.pro_drop_features` gives the person and number. A conjunct without a finite verb takes them
from the clause it is coordinated with, as in *semo perduti, e sol di tanto offesi* (4:41).

### Links and Candidates (`links.py`)

`c.links()` lists pairs of positions that refer to the same thing because of the syntax. `source`
takes up `target`. A `fixed` link follows from the construction. A `default` link is the usual
reading and may be overridden.

| `rule` | Status | Example | Left out |
| :--- | :--- | :--- | :--- |
| `relative` | fixed | *veltro* ... *che* (*Inf.* 1:101) | |
| `apposition` | fixed | *Cerbero, fiera crudele* (6:13) | *corpi ... ciascuno*, *quasi rubin* |
| `predicate noun` | fixed | *io sarò tua guida* (1:113) | negation, condition, question, simile, other moods, a clause with *che* unless someone says their name (*sappi ch'io fui Guido del Duca*, *Purg.* 14:81) |
| `reflexive` | fixed on the verb, default deeper in the clause | *ciascuna s'abbica* (9:78); *discorde a sé* (*Par.* 8:140) | nonfinite clauses |
| `shared subject` | default | *ha ... graffia* (*Inf.* 6:16-18) | impersonal verbs, clauses other than `conj` and `advcl`, disagreement in person or number |

A predicate noun may be a metaphor (*io son dolce serena*, *Purg.* 19:19) or a class (*omo già fui*). The link says
that the words describe one referent, not that both are names of it.

`c.open_mentions()` gives the pronouns (not relatives, nor clitics that fill no argument slot)
and the unexpressed subjects of finite verbs. `c.candidates(mention)` gives the noun phrases and
pronouns of the same sentence and the nine verses before, in verse order. Each has its `kind`,
`text`, `distance` in verses (negative after the mention), `roles` as (role, predicate) and
`agreement` in gender, number and person: `True`, `False`, or `None` where a form does not show it.
Phrases that disagree are kept, and no phrase is judged to be a person or not.
A plural agrees with the head of a coordination.

### Who is meant (`coref/reading.py`)

```python
c = canto("inferno", 5)
str(c.referent("106.3"))                 # 'Francesca da Rimini + Paolo Malatesta': noi
str(c.referent((105, 3, "subj")))        # 'Dante': the unexpressed subject of vedi
speaker, addressee = c.parties("5:88")   # Francesca da Rimini, Dante
c.figure("Francesca da Rimini").mentions # every place that means her, alone or with others
for predicate in c.skel():
    for arg, who in c.arguments(predicate):
        print(predicate.word, arg.role, who)
```

- **Positions** are written `13.7` (a word), `7.2:subj` (the subject a verb leaves out), `59.2:0` (a pronoun fused into a word), and
  `speaker:5:88` or `addressee:5:88` for a quote. A `Mention` or a tuple works too.
- **`Figure`** has `id`, `name`, `label`, `mentions`, `speaks` and `addressed`. The `id` is the canonical name, which is the same in every
  canto. The poet is `narrator` with the name *Dante*, and he and whoever goes with him are `travellers`. A figure without a name has a position for its
  `id` (`131.4`), which means nothing outside the canto.
- **`Referent`** has `figures`, one or several: *noi* lists those it takes in, so whether the listener is among them can be seen from
  `c.parties()`. `others` is true if more are meant who are not named. Without figures, `status` says why: `clause` (what a clause says, or
  nothing), `anyone`, `anywhere` or `unknown`.
- **`None`** is given for words that stand for nothing.
- **Infinitives and gerunds**: `c.referent("117.2:subj")` says who does what *lagrimar* says. `arguments()` lists only what `skel()` has, where
  these subjects are missing.
- **A noun without a row** is taken to stand for itself. One that means someone known from elsewhere in the canto has a row: *quell' anime offense*
  (5:109) is Francesca and Paolo. These rows come from reading, not from a check, so one may still be missing.

All this is derived from `c.coref()` and the other views when it is first asked for, in about a quarter of a second for a canto. A draft without
coreference raises `ValueError`. The rows themselves are described under [token storage](../docs/TOKEN_STORAGE.md#coreference).

### Events, graph and presence (`events/`)

```python
c = canto("inferno", 5)
for event in c.events():                    # one per predicate
    print(event.at, event.lemma, event.args, event.contexts, event.told, event.claimed)
c.events().sayings, c.events().ties, c.events().calls    # quotes, *lo mio maestro*, *O muse*
for edge in c.graph():
    print(edge.doer.label, edge.lemma, edge.label, edge.other.label, edge.speaker)
for p in c.presence():
    print(p.figure.label, p.shown, p.mentioned)          # verse numbers

from dante_corpus.events import poem_graph
poem_graph()                                # all cantos, in about a quarter of a minute
```

- **`contexts`** are listed from the outermost in: `speech`, `negated`, `condition`, `hypothetical`, `command`, `wish`, `aim`, `content`,
  `compared`. An event without any is `told` by the poet. With speech alone it is `claimed`.
- **`Edge.label`** is `None` where the verb table has none. `role` is that of `skel()`, or `addressee`, `vocative`, `imperative`, `prohibition`, `of`.
- **`to_dict()`** of events, edges and presences is what `--format json` prints.

The rules, what was measured and what they miss are in [events](../docs/EVENTS.md) and the [graph of figures](../docs/GRAPH.md). They need coreference, as above.

### Journey and scenes (`scenes/`)

```python
j = c.journey()
j.place(41), j.moves, j.stays               # where the travellers are, how they got there, who is on stage from where to where
for scene in c.scenes():
    print(scene.first, scene.last, scene.place, scene.cast, scene.reasons)
    for row in scene.happens:               # events and quotes as dicts, as in `--format json`
        print(row["line"], row["kind"])

from dante_corpus.scenes import exceptions, region_at
region_at("inferno", 11, 50).cohort         # 'eretici'
```

Rules with a reader's exceptions laid over them; `raw=True` leaves out those of this canto. `to_dict()` and `str()` give what the commands print. The fields
and the kinds of exception are described under [journey and scenes](../docs/SCENES.md).

### Phrase Bracketing (`phrase.py`)

`Canto.phrases()` / `Canto.bracketed()` / `dante-corpus text phrase` read nested constituents off the dependency tree at query time, using morphology to identify verbal heads. Under a clause head every dependent is bracketed, even a single word, and the head with its `aux`/`aux:pass`/`cop` forms one verbal constituent; under a nominal head `case`/`det` and single-word modifiers stay bare; `mark`/`cc` stay bare everywhere; the sentence unit itself is not bracketed.

```text
1: (Nel mezzo (del cammin (di nostra vita)))
2: (mi) (ritrovai) (per una selva oscura),
3: (ché (la diritta via) (era smarrita)).
```

A constituent interrupted by another (hyperbaton) is split into pieces joined by local labels, as in an assembler: a piece that continues ends with `{n}` before its `)`, and the continuation starts with the same `{n}` after its `(`, so `(foo {0}) (bar) ({0} baz)` reads `(foo baz) (bar)`. A label is the smallest number not held by another pending continuation, so it grows past 0 only while gaps overlap:

```text
13: Ma (poi) (ch'(i') (fui {0}) (al piè (d'un colle)) ({0} giunto),
19: (Allor) (fu {0}) (la paura {1}) (un poco) ({0} queta),
```

`c.phrases(start, end)` and `c.bracketed(start, end)` widen the range to its enclosing parse units and return all their lines, so every bracket closes and labels start at `{0}`. `text phrase` prints exactly the requested lines, which may show brackets opened or closed outside them. The source's own parentheses (*Purg.* 14:108, 16:144, 32:14–15) are shown as `[` `]`. `--format json` gives `{"lines": [{"no", "bracketed"}], "phrases": [Phrase.to_dict()]}`. See the [phrase bracketing guide](../docs/PHRASE_BRACKETING.md) for the full derivation rules, concentric gap behavior and dependency auditing workflow.

### Glossary (`glossary.py`)

Three TSV tables under `resources/glossary/` say what names, content lemmas and non-Italian spans
mean. They are made in [dante-la-el](https://github.com/7shi/dante-la-el) (`glossary/`) from drafts
of open models and the printed public-domain English, and copied here; correct them there, not here.
`check` covers the format and that every entry is present, not whether a gloss is right. With a
`glossary_root` without tables the readers raise `FileNotFoundError`, `hashes()` has no `glossary`
key and `check` says it skipped them.

| File | Columns | Must cover |
| :--- | :--- | :--- |
| `entities.tsv` | `canonical`, `category`, `en`, `gloss` | Every `(canonical, category)` pair |
| `lexicon.tsv` | `lemma`, `pos`, `sense_id`, `gloss_en`, `flags` | Every noun, verb, adjective and adverb lemma |
| `foreign.tsv` | `canticle`, `canto`, `line`, `start_token`, `end_token`, `text`, `lang`, `gloss_en`, `use` | Exactly the tokens with the `FOREIGN` note, once each |

- Files are UTF-8 in NFC with a header, LF line ends and a final newline. Cells have no
  surrounding space.
- A fused token counts by component, so *Rispuosemi* needs the verb `rispondere`. Lemmas of
  `FOREIGN` tokens are included.
- Senses of a `(lemma, pos)` pair are numbered 1, 2, … in file order.
- `flags` is a comma-separated list of `archaic`, `latinism`, `poetic`, `gallicism`, `realm_term`,
  `false_friend:<modern sense>` and, on verbs, `verb:<class>` with a lowercase class name.
- `text` quotes the source from the first to the last token, punctuation included.
- `use` says whose words a passage is: `own` (the speaker's or the narrator's, as Arnaut's at *Purg.*
  26:140), `quote` (a text, a rite or words of another occasion) or `nonsense` (*Inf.* 7:1, 31:67).
  Only in `own` is the first person the one who speaks.
- A Latin phrase in an Italian sentence is listed (*per verba*). A single Latin word used as an
  Italian noun or adverb (*al quia*, *ogne ubi*) is not: it is a `latinism` of `lexicon.tsv`.

```python
g = canto("inferno", 1).glossary()
g.entities(1, 12)                # each query takes an optional inclusive line range
g.lexicon(1, 12)                 # {(lemma, pos): (LemmaSense, ...)}
g.foreign()
g.false_friends(); g.archaic(); g.realm_terms(); g.flagged("verb:speech")
g.token_senses(67, 1)            # senses of each content component of one token
g.token_names(79, 5)             # entities named by a name that starts at this token
g.token_foreign(1, 1)            # foreign passages that start at this token
```

`c.tokens()` joins these three with the morphology:

```python
for t in canto("inferno", 1).tokens(79):      # one verse; tokens(1, 12) a range; tokens() the canto
    print(t.word, t.morph.lemma, t.morph.pos, [s.gloss_en for s in t.senses], t.names, t.foreign)
```

`tokens(79)` is that verse alone, while `lines(79)` runs to the end of the canto. The senses of a
fused token are in one tuple, and their `lemma` tells the components apart. Without glossary tables
it raises `FileNotFoundError`; `morph()` does not need them.

`text morph --gloss` prints the same under each token, and in JSON adds it to its row as `senses`,
`names` and `foreign`. Prepositions, pronouns, articles, conjunctions, numerals and
interjections have no gloss. All senses of a word are listed, not the one meant in the verse.

`Glossary` (`lookup.py`) covers the whole poem:

```python
g = Glossary()
g.words("fu")                    # by lemma or by form: {("essere", "verb"): (LemmaSense, ...)}
g.names("Virgil")                # by Italian or English name, or as named in the poem
g.passages("abellis")            # foreign passages with these words
g.search("ship")                 # whole words of the English, in all three tables
g.search(pos="verb", flag="archaic"); g.search(category="PLACE"); g.search(lang="pro")
g.places(entry)                  # (Place(canticle, canto, line, token), ...) of a row above
```

- Case is ignored, and so are accents unless the query has one: *di* also finds *dì*.
- `names` does not match small words such as *di* or *of*, nor a periphrasis (*duca mio*).
- The places of a sense are those of its word. The corpus does not say which sense a token has.
- `Glossary` keeps what it has read. Make a new one after an edit. It reads the annotations without
  validating them; `check` does that.
- On the command line `lookup` does all three of `words`, `names` and `passages`, and `x18` is the
  number of occurrences. Both commands exit with 1 when nothing is found.

`c.hashes()["glossary"]` covers only the rows attested in that canto and ignores row order.
Editing a gloss leaves the other eight hashes, and the glossary hash of every canto without that
entry, unchanged.

`dante-corpus check` validates installed tables and requires full coverage. To check a draft, put
`--glossary-root` before the command. Missing files, rows and descriptions are then listed as
pending, while malformed or unknown rows still fail. With a selection of cantos, coverage is
limited to them and rows for other cantos are not reported as unknown.

```bash
uv run dante-corpus --glossary-root path/to/draft check
uv run dante-corpus --glossary-root path/to/draft text glossary inferno 1:1-3
```

### Verb Inflection (`conjugation.py`)

- `conjugation.generate(infinitive, mood, tense, person, number, gender)`: forms for these features, modern first. `select()` leaves features free and `paradigm()` returns every form.
- `conjugation.analyze(word, infinitives=None)`: possible readings of a form, with clitics split off. Pass `attested_infinitives()` to consider only the verbs of the corpus.

Old and shortened forms are included and marked. See the [guide](../docs/CONJUGATION.md).

### Nominal Inflection (`declension.py`)

- `declension.select(lemma, pos, gender, number, person, degree)`: forms of a noun, adjective, pronoun, article or numeral, modern first. `paradigm()` returns every form.
- `declension.analyze(word)`: possible readings of a form, contractions such as *nel* and *meco* included.
- `declension.noun_genders(lemma)` and `word_class(tag)`: the genders a noun can have, and the class a stored tag belongs to.

See the [guide](../docs/NOMINALS.md).

### Hashes & Tokenizer (`hashes.py`, `tokenizer.py`)

- `hashes.py`: `LAYERS = ("text", "morph", "np", "dep", "skel", "case", "entity", "quotes")`, `artifact_path()`, `artifact_bytes()`, `artifact_hash()`, `canto_hashes()`. `canto_hashes()` and `c.hashes()` add a `glossary` key when the tables exist; it is not one of `LAYERS`. A `quotes` hash covers only the canto's `<canto n="N">` element of the canticle XML.
- `tokenizer.py`: `tokenize(text)` (keeps trailing apostrophes with preceding token, leading apostrophes with following token), `token_spans(text)` (alphabetic tokens with their columns) and `has_alpha(text)`.

---

## Editing and review

Use [EditSession](../docs/EDITING.md) to propose corrections.
A preview includes changes across all six logical views. Only a reviewed
save writes the selected JSONL file. Open a new canto object after a save
to see the accepted changes.

The [generation runner](../experiments/generate.py) produces separate drafts.
The [review driver](../tools/review/driver.py) uses the
[harness](../docs/HARNESS.md) to inspect a complete unit and save findings
separately.

Use `Canto` for all six accepted views. Low-level TSV helpers such as
`load_morph` require an explicit `base_dir` pointing to a single exported
view. Use the [migration CLI](../docs/history/migration/MIGRATION.md) to exchange a
complete tree. No package constant points to a per-view directory.

## Reading staged JSONL

The default annotation root is `annotations/`. To read a [staged tree](../docs/history/migration/MIGRATION.md), point at the
directory containing `inferno/`, `purgatorio/` and `paradiso/`. Place the
global CLI option before the command.

```bash
uv run dante-corpus --annotation-root tmp/migration-first/annotations text skel paradiso 20:103-105
uv run dante-corpus --annotation-root tmp/migration-first/annotations hash paradiso 20 --format json
```

```python
from pathlib import Path
from dante_corpus import canto, hashes

root = Path("tmp/migration-first/annotations")
c = canto("paradiso", 20, annotation_root=root)
assert c.hashes() == hashes.canto_hashes("paradiso", 20, annotation_root=root)
print(c.dep()[105][0])
```

A JSONL-backed canto pins its six annotation views to the version read
when opened. Open another canto object to see later file changes. Missing
or invalid snapshots raise an error. Text and quote data still come from
the normal source directories.

The optional `annotation_root` keyword also applies to `artifact_bytes`,
`artifact_hash` and `canto_hashes`. Each annotation hash covers the same
TSV byte stream as before, including ordering and layout. For physical
paths, `hashes.artifact_path` addresses the default JSONL file for all six views and
`AnnotationStore(root).path(canticle, number)` addresses the JSONL file.

## Checking staged JSONL

A full check requires all 100 source cantos. A canticle check requires every canto in that canticle. Use `-c` to check a selection. The command checks the source alignment
and all six annotation views without falling back to TSV files. Missing,
unreadable or invalid cantos produce diagnostics and a nonzero exit status.

```bash
uv run dante-corpus check
uv run dante-corpus --annotation-root tmp/migration-first/annotations check inferno -c 1-3
```
