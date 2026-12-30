# Dante corpus architecture

The corpus records each accepted linguistic decision once. Each of the
100 cantos of Dante's *Divina Commedia* has one versioned file at
`annotations/<canticle>/NN.jsonl`. A token owns a decision, a dependency
unit supplies its grammatical context, and a canto is the boundary for
reading, saving and recovery.

Use the [project guide](README.md) to get started, the [maintenance plan](PLAN.md)
for pending work, and the [annotation conventions](docs/rules/ANNOTATION.md)
for specific linguistic decisions.

## Why a single analysis

In [Paradiso 20](annotations/paradiso/20.jsonl), *quel d'i passuri e
quel d'i passi piedi* (105) names two believers. Both are subjects of
*uscir* two verses earlier. The first phrase omits *piedi*. Reading the
two occurrences of *quel* as pronouns affects their case, the coordination,
the analysis of both participles, the nominal spans and the verb's subject.

| Address | Accepted decision | Consequence |
| --- | --- | --- |
| 103.6 *uscir* | The stored subject points to 105.1 | The predicate and its argument can occupy different verses. |
| 105.1 *quel* | Nominative, `nsubj` of 103.6, head of three spans | The same token heads the first phrase and the entire coordination. |
| 105.6 *quel* | Nominative, `conj` of 105.1 | The second believer participates through coordination. |

The earlier analysis passed a check that permitted equivalent coordination
members. The [regression test](tests/test_skel_canonical.py) now checks
the exact addresses. Under the original layout, the correction batch at
`5d243c4` touched 82 annotation files across five views. The integrated
editor lets a reviewer see the effects of a reading together before saving.

## Data flow

```text
Project Gutenberg ebook 1000
    └── src/split.py → src/<canticle>/NN.txt
                          ├── quotes/quotes.py → quotes/<canticle>.xml
                          └── source lines and token coordinates
                                          │
annotations/<canticle>/NN.jsonl ──────────┤
                                          ▼
                                    AnnotationStore
                                          │
                                    CantoAnalysis
                                 ┌────────┼───────────┐
                                 ▼        ▼           ▼
                            API and CLI  EditSession  TSV exports
                                          │
                                  reviewed save
                                          │
                                   one JSONL file
```

What the API and CLI serve is of two kinds. Each derived view uses those above it, and none is stored:

```text
stored    morphology, case, dependencies, spans, predicate arguments, entities, coreference
             ▼
derived   phrases, links, proposition attributes, figures and parties of quotes
             ▼
          events with their contexts
             ▼
          graph of figures, presence
```

The source text supplies spelling, verse boundaries and offsets.
The [tokenizer](dante_corpus/tokenizer.py) distinguishes apostrophes from
speech delimiters. Coordinates count alphabetic tokens from one within
each verse. Quote trees describe nested speech and remain independent
of grammatical analysis. The build regenerates source and quote assets.
A fresh checkout already contains all accepted annotations.

## From evidence to an accepted reading

| Operation | Responsibility | Example |
| --- | --- | --- |
| Preprocessing | Establish the source and its addressable units | Normalize apostrophes and assign token positions |
| Pre-annotation | Propose analyses from available evidence | Look up a form or suggest a dependency head |
| Disambiguation | Distinguish competing readings in context | Determine whether *quel* stands alone or modifies a noun |
| Adjudication | Accept, revise, or reject a reading and record its basis | Confirm the two coordinated subjects |
| Derivation | Compute consequences of accepted inputs under a specified rule | Expand a fused pronoun into an NP mention |
| Validation | Check constraints, compare evidence, and identify conflicts | Detect an argument pointing to an obsolete head, or a verb form its lemma cannot have |
| Export | Render the accepted analysis for consumers | Expose API views and optional exchange files |

**Pre-annotation** is the project term for proposing annotations before a
decision. A deterministic dictionary lookup can still produce a tentative
answer. **Derivation** requires both sufficient accepted inputs and a rule
that determines the output. The same rule can support both operations when
its inputs have different levels of certainty.

The main lesson of this project concerns how to divide this work. We first
relied on a language model's knowledge and built nothing specific to Italian,
hoping to support any language that way. Mechanical verification
turned out to need explicit morphology, and we built it only after all
layers were finished. It should have come first: collect the verbs of the
work itself, build the rules inductively from them, let the rules go as far
as they can, and have the model settle what stays ambiguous before other
layers depend on it. See [Rules first, model for the
rest](docs/RULES_BEFORE_MODELS.md) for the evidence and its limits.

The [construction workflow](docs/WORKFLOW.md) applies these operations
to new drafts and corrections. A missing reply means work is pending.
An empty review result can mean the review finished without findings.
In an accepted predicate, an empty role records a predicate without
arguments, while `subj` with target `[0, 0]` records an implicit subject.

### Creating a draft

1. Freeze source coordinates and reserve evaluation passages before
   training a [lexicon](dante_corpus/preannotation.py). With no reviewed
   examples the [generation runner](experiments/generate.py) can start
   from the source alone.
2. Review morphology, case and dependency edges in context. Check token
   coverage and graph structure before using the edges to propose spans
   and predicate arguments. Keep the reviewer free to reject all candidates.
3. Review nested spans, ellipsis, subject resolution and entity identity.
   A case inferred from a dependency cannot independently confirm that
   dependency. For a blind check, withhold the proposed edge and request a
   reading from the passage. Evaluate entity boundaries separately from
   predicate selection.
4. Keep prompts, responses and feedback in a separate work directory.
   [Offline replay](docs/WORKFLOW.md#validation-and-generation)
   validates saved answers and can apply explicit edits. A complete validated
   canto can become a draft snapshot. Acceptance requires linguistic review.
5. Ask [who or what each word stands for](docs/WORKFLOW.md#coreference) only after the grammar of the draft
   is corrected. The positions and the choices offered are derived from it.

New model-assisted tools use the [harness](docs/HARNESS.md). The
[review driver](tools/review/driver.py) reads a complete unit, checks
citations against its snapshot and saves findings separately. The
[review workflow](docs/WORKFLOW.md#select-review-context) describes how to select relevant evidence
without revealing held-out answers.

## What a token owns

The [token-v1 contract](docs/TOKEN_STORAGE.md) defines field names,
ordering and exceptions. Each line in a JSONL file represents one token.
The first record also identifies the canto, schema and normalized source
digest. [Decoding](dante_corpus/token_storage.py) checks the token sequence
against the source and verifies canonical serialization.

| Decision | Owner | How it is read |
| --- | --- | --- |
| Lemma, part of speech and features | Surface token | `morph()` |
| Ordered case slots, including fused forms | Pronoun-bearing token | `case()` |
| Relation and head address | Dependent token | `dep()` |
| Inclusive spans within a verse | Nominal head | `np_rows()` or nested `np()` |
| Ordered roles and argument addresses | Predicate | `skel_rows()` or grouped `skel()` |
| Mention end, category, type and canonical name | First token of the mention | `entities()` or `proper_nouns()` |
| Whom or what a word, an unexpressed subject or a party of a quote stands for | Token of the position, or first token of the quote | `coref()`, or `figures()`, `referent()` and `parties()` |

The [in-memory model](docs/EDITING.md) groups aligned tokens
into lines and analysis units. An address uses canticle, canto, verse and
token. Verse and token numbers start at one. Regrouping units preserves
addresses. Changing tokenization requires realigning decisions. Nominal
spans stay within a verse. Entity mentions can cross a unit boundary,
so the editor also finds overlapping mentions owned by an earlier unit.
Independently meaningful `proper` and `demonym` mentions (including
adjectives of origin or planetary reference) can nest inside a longer
periphrasis, and verbatim `WORK` titles or sung incipits retain
intrinsic leading function words ([conventions](docs/rules/ANNOTATION.md#entity-mentions)).

## Reads and derived views

[api.canto](dante_corpus/api.py) pins the annotation views to one decoded
snapshot. Opening a new object reflects subsequent saves. An explicit
`annotation_root` selects an isolated tree for that call. Missing or
invalid snapshots fail without consulting old exports. All views
share the same lifetime. The [TSV importer](tools/migration/tsv.py) accepts
an explicit comparison tree for offline migration only. Text-only
operations use `source_canto` or `ref` and can run before annotations exist.

`Canto.proper_nouns()` selects `proper` and `demonym` mentions from
`Canto.entities()` after entity IDs have been assigned, replacing the
retired standalone `proper_noun/` seed (preserved at `37936fc`) so surface
name lists cannot drift from reviewed entity identity. Nested names and
demonymic adjectives inside periphrases appear in source order alongside
standalone names, and [span checks](dante_corpus/entity.py) keep leading
prepositions or articles only when they belong to a verbatim `WORK` title
or incipit. The CLI command `text proper-noun --format tsv` groups
surface forms by starting verse, retaining empty verses. Correct the
entity mentions in an `EditSession`. The entity digest covers the inputs
to this derived view.

`Canto.figures()`, `referent()`, `parties()` and `arguments()` follow the stored [coreference](docs/COREFERENCE.md) to
[who is meant](dante_corpus/README.md#who-is-meant-corefreadingpy). The rows name the word a position takes up. The figures
are derived from them at read time, so a corrected row carries over to all that point to it.

### Events, graph of figures and presence

The [events package](dante_corpus/events/) goes one step further. `Canto.events()` says [who does what to whom](docs/EVENTS.md), and whether the
poet tells it, a figure claims it, or it is denied, wished, supposed or likened. `graph()` joins the figures by these events
([graph of figures](docs/GRAPH.md)), and `presence()` says who is on stage. None of them asks a model or is stored, so a corrected token shows in all three.

A view belongs here if rules take it from the annotations alone and each of its statements can be checked in the verse. Reading it also
finds mistakes in the annotations that no check reports: a wrong mood or subject shows as an act that nobody did.

### Journey and scenes

The [scenes package](dante_corpus/scenes/) follows the travellers through the events and cuts each canto where they come to another place or a main figure
comes or goes. `Canto.journey()` and `Canto.scenes()` are computed like the views above, but [rules alone](docs/SCENES.md#how-far-the-rules-go) find only
about 60% of the boundaries. The rest is a reader's judgement about the work, kept apart from the annotations as a list of
[exceptions](docs/SCENES.md#exceptions) in `resources/scenes/`. Each quotes its verse, so that a changed text is noticed. Titles and summaries would be
prose of a model, which no check can verify. They are an [example](examples/README.md) and not part of the corpus.

### Skeleton, hashes and glosses

Skeleton queries group stored roles. Running the [derivation rules](dante_corpus/skel/derive.py)
is a separate step used for comparison and correction. A reviewed
predicate can legitimately differ from the mechanical proposal.

[Hashes](dante_corpus/hashes.py) identify the logical content of each
view. The seven annotation digests use the deterministic TSV serialization
of that snapshot, preserving compatibility with downstream consumers.
Text uses the source file bytes. Speech uses the canto element of the
canticle XML. A single file replacement can therefore leave several
view hashes unchanged.

Glosses of names, lemmas and foreign spans belong in static tables under
`resources/glossary/`, outside the token records. The
[glossary reader](dante_corpus/glossary.py) checks them against the
annotations and hashes only the rows attested in a canto, so rewording a
gloss does not affect the grammatical digests. They are made in `dante-la-el`
and [copied here](dante_corpus/README.md#glossary-glossarypy).

The [proposition reader](dante_corpus/skel/props.py) derives grammatical
attributes and clause links at query time. Dependency `xcomp` and predicate
role `attr` answer different questions. The [predicate rules](docs/rules/RULES.md)
and [Japanese edition](docs/rules/RULES-ja.md) describe the mapping.
The [entity catalog](resources/entity/index.tsv) is a derived index.
Rebuild and compare it after changing mentions.

### Links and candidate phrases

The [reference reader](dante_corpus/links.py) derives two views from the
dependencies, skeleton, case and morphology. `Canto.links()` gives the
positions that syntax makes co-refer, with the rule and whether it is fixed
or a default. `Canto.candidates()` gives the phrases a pronoun or an
unexpressed subject could refer to, with the grammar needed to choose. The
choice itself is interpretation and is not made here.

### Phrase bracketing

The [phrase reader](dante_corpus/phrase.py) builds constituents on demand
from dependency edges and morphology; see the
[phrase bracketing guide](docs/PHRASE_BRACKETING.md) for constituent rules,
local labels and tree auditing. A constituent interrupted by another
phrase can have multiple pieces joined by `{0}`, `{1}`, and so on in the
[CLI and API output](dante_corpus/README.md#phrase-bracketing-phrasepy).
The [bracket census](tools/dep/bracket_census.py) reports unusual splits
for review. An apparent gap can reflect poetic word order or a misplaced
dependency. Check the passage before changing a head.

### Verb inflection

The [conjugation module](dante_corpus/conjugation.py) generates verb forms
from an infinitive and features, and analyzes a form by finding it among the
generated ones. It covers old and shortened forms and calls no model. The
[guide](docs/CONJUGATION.md) describes the API, the CLI and the
[check](tools/morph/check_verbs.py) that compares every annotated verb with
the paradigm of its lemma. The analyzer lists possible readings. The
accepted one is still the annotation.

### Inflection of nominals

The [declension module](dante_corpus/declension.py) does the same for nouns,
adjectives, pronouns, articles, numerals and contractions, and shares its
[spelling rules](dante_corpus/inflection.py) with the verbs. The
[guide](docs/NOMINALS.md) describes the word classes, the degree of adjectives
and the [check](tools/morph/check_nominals.py) of forms, agreement and tags.

## Corrections and validation

Open an [EditSession](dante_corpus/editing.py) for one canto. Edit the
working model while retaining access to the accepted snapshot. A preview
compares the old and new mechanical proposals for each affected predicate
group and each host's clitic mentions.

| Condition | Preview behavior |
| --- | --- |
| The proposal is unchanged, or pending rows already match it | Preserve the pending rows. |
| The accepted group matched the old proposal and the editor left it untouched | Refresh the group automatically. |
| A new proposal conflicts with a reviewed exception or an explicit edit | Keep the pending choice visible and request review. |

An independent judgment can happen to match a rule. The snapshot alone
cannot establish how a reviewer reached that judgment. Inspect automatic
changes in the JSONL diff alongside `changed`, `reviews` and `violations`.
Review ordinary spans and entity boundaries manually. Validation covers
token features, pronoun slots, dependency graphs, spans and heads,
predicate arguments, mentions and [coreference](docs/COREFERENCE.md#checks). Resolve violations and inspect each
protected choice before saving.

The session recomputes the plan, verifies that the encoded candidate
reproduces all exports, and checks the original source and annotation
bytes under a directory lock. A stale plan or concurrent edit blocks the
save. The [transaction](dante_corpus/_transaction.py) uses atomic
replacement and a synchronized journal on a local POSIX filesystem.
An interrupted save blocks access until recovery. Recovery refuses to
overwrite an unrelated third version. After saving, a second preview
with unchanged inputs should be empty. See the [worked example and
recovery procedure](docs/EDITING.md).

## Evidence behind the design

These measurements describe the [reference corpus at `5d243c4`](experiments/baseline-5d243c4.json).
They measure agreement with stored annotations. Later edits can change
the totals. The [field inventory](experiments/INVENTORY.md) gives the
reproduction commands and the [reconstruction study](experiments/RECONSTRUCTION.md)
classifies disagreements.

### Morphological pre-annotation

The experiment froze a case-sensitive dictionary of 34,139 *Inferno*
tokens. It proposed a reading only when an exact spelling had one
distinct combination of lemma, part of speech, gender, number, person,
tense and mood. Notes were excluded.

| Evaluation text | Tokens | Proposed | Coverage | Lemma and POS agree | All seven fields agree |
| --- | ---: | ---: | ---: | ---: | ---: |
| *Purgatorio* | 34,053 | 16,374 | 48.1% | 15,834 (96.7%) | 15,628 (95.4%) |
| *Paradiso* | 33,409 | 15,604 | 46.7% | 15,054 (96.5%) | 14,876 (95.3%) |

Coverage uses all tokens. Agreement uses proposed tokens. Even a unique
dictionary entry disagreed with the complete reading on 1,474 tokens
across the two canticles. Such proposals remain open to review.

### Case and nominal spans

[Pronoun targeting](dante_corpus/case.py) reproduced all 13,461 case
row positions. This determines where to request a case value. The
value itself still depends on the reading.

All 846 [generated clitic mentions](dante_corpus/np.py) matched stored
mentions when compared by start, end, head and text with multiplicity.
The corpus also contained 160 additional mentions on 112 lines of
*Inferno* 18 and 23. Of these, 92 shared the coordinates of an ordinary
span and 68 did not. The [span study](experiments/RECONSTRUCTION.md#nominal-mentions-and-spans)
also found substantial disagreement over ordinary phrase boundaries.
The editor therefore protects exceptions and leaves ordinary spans
under manual control.

### Predicate arguments

For 3,477 units the experiment grouped stored and derived rows by predicate
coordinate. It compared words, roles and argument addresses with multiplicity,
retaining zero-argument predicates and excluding empty-line sentinels.

| Comparison | Predicates |
| --- | ---: |
| Identical, including row order | 15,240 |
| Same content, different order | 15 |
| Present in both, different content | 2,371 |
| Stored only | 0 |
| Derived only | 139 |
| Total stored | 17,626 |
| Total derived | 17,765 |

Of 2,371 shared predicates with different content, 1,289 had an extra
stored subject, 593 had a different subject and 473 had a stored subject
where derivation yielded a zero-argument row. Together these account for
2,355 differences (99.3%). The [subject study](experiments/RECONSTRUCTION.md#subjects-and-predicate-eligibility)
examines the remaining 16 differences and the 139 additional derived
predicates. This is why the editor preserves reviewed subjects and
omissions even where mechanical derivation offers a valid alternative.

## Transfer beyond Dante

This repository remains specific to the *Commedia*, serving both as a
finished reference corpus and as an architectural prototype for
integrated multi-layer annotation. The [transfer experiment](experiments/TRANSFER.md)
separates reusable proposal logic from [Italian conventions](dante_corpus/italian.py)
and edition-specific coordinates, spelling and entity identities. The
[Petrarch pilot](experiments/petrarch/README.md),
[RVF 2 benchmark](experiments/petrarch/BENCHMARK.md) and
[RVF 3–4 timing study](experiments/petrarch/TIMING_STUDY.md) test that
distinction on another author.

Across those *Canzoniere* sonnets, lexicon preferences, deterministic
derivation and LLM drafts handle routine forms and local attachments,
but one-shot generation does not pass unedited: context-dependent
homographs, archaic spellings, implicit subjects and poetic word order
consistently leave tokens requiring adjudication. Scaling this approach
to other works therefore depends on making post-draft revision fast and
reliable rather than expecting a single model pass to be final. The
mechanisms prototyped here—token-owned edits whose
[update policy](docs/EDITING.md#update-policy) refreshes mechanical
consequences while protecting exceptions, sparse unit patches with
immediate validation ([workflow](docs/WORKFLOW.md#shared-correction-cycle)),
[guided review](tools/review/EXPERIMENT.md) and blind disagreement
sheets—establish that foundation.

For another language, build the morphological rules early and
[from the work itself](docs/RULES_BEFORE_MODELS.md#building-the-rules-from-the-work).
For another work, document the edition and normalization first, reserve
whole passages before tuning rules, expand the lexicon in reviewed
batches, and report coverage, agreement, corrections per thousand tokens,
review time and model cost separately for within-work and cross-work
evaluation. In `dante-corpus`, Petrarch remains a bounded feasibility
check; reusable generalization and workflow tooling belong to separate
projects.

## Implementation history

| Decision | Evidence and implementation |
| --- | --- |
| 1–2. Identify reproducible fields and independent judgments | [Inventory](experiments/INVENTORY.md) and [reconstruction](experiments/RECONSTRUCTION.md) |
| 3–4. Edit related decisions together and recover interrupted saves | [Shared model](docs/EDITING.md#ownership-and-decisions), [incremental editing](docs/EDITING.md#update-policy) and [round-trip tests](tests/test_analysis.py) |
| 5. Measure reuse on held-out passages | [Dante transfer](experiments/TRANSFER.md), [Petrarch](experiments/petrarch/README.md) and [timing study](experiments/petrarch/TIMING_STUDY.md) |
| 6. Select one record per token for local edits | [Verse experiment](experiments/STORAGE.md) and [token storage comparison](experiments/TOKEN_BENCHMARK.md) |
| 7.1–7.3. Exercise construction on Inferno 1 | [Cold start](experiments/BOOTSTRAP.md), [refinement](experiments/REFINE.md) and [workflow](docs/WORKFLOW.md) |
| 7.4–7.5. Convert all cantos and switch readers and writers | [Migration record](docs/history/migration/MIGRATION.md), [store](dante_corpus/annotations.py), [reader comparison](tools/migration/read_parity.py) and [isolated editing](docs/EDITING.md#editing-a-jsonl-copy) |
| 7.6–7.7. Retire the former layout and verify a fresh checkout | [Retirement](docs/history/migration/RETIREMENT.md) and [checkout verification](docs/history/migration/VERIFICATION.md) |
| 8. Connect rules, correction history and review | [Review workflow](docs/WORKFLOW.md#evaluate-a-proposed-reading), [verification](docs/VERIFICATION.md) and [review experiment](tools/review/EXPERIMENT.md) |
| 9. Derive proper nouns from reviewed entity mentions and retire the standalone seed | [Entity conventions](docs/rules/ANNOTATION.md#entity-mentions), [mention validator](dante_corpus/entity.py) and [API reference](dante_corpus/README.md) |
| 10. Generate and analyze verb forms by rule, and check the annotations with them | [Verb inflection](docs/CONJUGATION.md), [verb check](tools/morph/check_verbs.py) and [lesson](docs/RULES_BEFORE_MODELS.md) |
| 11. Extend the rules to nouns, adjectives, pronouns and contractions | [Nominal inflection](docs/NOMINALS.md) and [nominal check](tools/morph/check_nominals.py) |
| 12. Store who or what each word stands for | [Coreference](docs/COREFERENCE.md) and [its history](docs/history/coref/README.md) |
| 13. Derive events, the graph of figures and presence | [Events](docs/EVENTS.md), [graph](docs/GRAPH.md) and [the graph before them](docs/history/events/README.md) |
| 14. Follow the journey and cut the scenes by rules with exceptions | [Scenes](docs/SCENES.md) and [the pipeline before them](docs/history/pipeline/README.md) |

Commit `541aca1` preserves the original per-layer directories and
drivers (use `git show 541aca1:ARCHITECTURE.md` for the earlier
architecture). Commit `37936fc` preserves the standalone `proper_noun/`
seed before its retirement into `Canto.proper_nouns()`.
