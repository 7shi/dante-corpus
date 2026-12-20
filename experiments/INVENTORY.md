# Stage 1 — Field inventory and reconstruction baseline

[Design evidence](../ARCHITECTURE.md#evidence-behind-the-design) · [Reference counts](baseline-5d243c4.json) · [Report implementation](../dante_corpus/inventory.py)

The reference corpus is commit `5d243c4`. The inventory identifies which
decisions preserved in the integrated model. Stage 1 measured separate
TSVs. Current commands read the accepted JSONL snapshots and report
the corresponding views. Results can differ after reviewed edits.

## Reproduce the measurements

From a repository checkout with the normalized source built for all 100
cantos and the frozen annotations present, run the following commands.

```sh
uv run python -m dante_corpus.inventory
uv run python -m dante_corpus.inventory --details
```

Both commands write JSON to standard output. They make no model calls and
write no corpus artifacts. The first prints counts. The second adds
`differences`, grouped by canto. To compare a checkout with the original
baseline, use an explicit output path outside the annotation directories.

```sh
mkdir -p tmp
uv run python -m dante_corpus.inventory > tmp/inventory.json
diff -u experiments/baseline-5d243c4.json tmp/inventory.json
```

Run the report from code that includes the inventory module. The reference
commit identifies the input data and predates the module. The summary omits
timestamps, machine paths and the current branch so identical measurements
produce identical output. The full inventory requires 34, 33 and 33 cantos
respectively. Missing lines in dense layers would change the denominators,
so they stop the run. Case rows are sparse by design.

### Reading the differences

Each `at` array begins with canticle, canto and line. Morphology and skeleton
entries append a token number. Coordinates are 1-based, with the existing
zero-coordinate conventions preserved inside payloads.

| Layer | Payload and comparison |
| --- | --- |
| `morph` | Surface word, stored and proposed tuples in lemma, POS, gender, number, person, tense, mood order. Only disagreements on proposed tokens appear. |
| `case` | Stored and generated token lists for the line, in order. A fused token appears once even when it has multiple case slots. |
| `np` | Extra stored and missing clitic mentions as start, end, head and text. Repeated occurrences count separately. |
| `skel` | Predicate coordinate, difference kind, stored and derived lists of word, role, argument line and argument token. Empty lists indicate an absent predicate. |

## Field map

The treatment column describes the proposed ownership of a value. **Source**
identifies an anchor in the edition. **Decision** means an accepted reading
must remain available. **Derived** means a rule can reproduce the value from
the stated inputs. **Review** marks a boundary that needs a reconstruction
experiment. A proposal can assist any decision without becoming authoritative.
Consumers below are the principal internal uses, in addition to export.

### Source and coordinates

| Field | Input and treatment | Consumers |
| --- | --- | --- |
| Work, canticle, canto, line and line text | Source. Preserve edition, divisions and normalization choices. | Every loader, alignment and citation |
| Token number and surface word | Derived from normalized text and the versioned [tokenizer](../dante_corpus/tokenizer.py). Keep the original spelling. | All six annotation layers |
| Parse-unit line membership | Derived from punctuation and the line limit in [sentence_groups](../dante_corpus/dep.py). | Case context, dependency checks and skeleton derivation |
| Quote XML `id`, `line`, `col`, `marker`, optional `head` and nesting | Derived by the [quote scanner](../quotes/quotes.py) after speech and elision have been distinguished. Preserve editorial exceptions to normalization. | Quote API and downstream speech analysis |
| Proper-noun seed line and literal names | Source line plus decisions about literal mentions. Keep the [seed](../proper_noun) separate from entity identity. | Entity bootstrap |

### Token decisions

| Layer and fields | Input and treatment | Consumers |
| --- | --- | --- |
| [morph](../dante_corpus/morph.py) · `line`, implicit token index, `word` | Derived from source order. The repeated word checks alignment. | Case targets, NP alignment, dependency and entity checks |
| `lemma`, `pos` | Decision from context and lexical candidates. Keep the ordered components of fused forms aligned. | Case slots, clitics, predicate detection, lexical queries |
| `gender`, `number`, `person` | Review paradigm predictions against agreement and the component carrying the feature. Retain ambiguous readings. | Agreement, subject recovery and pro-drop features |
| `tense`, `mood` | Decision on the individual form. Composite tense and voice are derived separately. | Finite verb checks, predicate selection and proposition attributes |
| `note` | Preserve free text and decisions encoded by flags such as `FOREIGN`, `NO_NP` and `AD_SENSUM`. Audit flag consumers before splitting the field. | Editorial review, NP coverage and grammatical checks |
| [case](../dante_corpus/case.py) · `line`, `token`, `word` | Derived from pronoun-bearing morphology. | Case entry and alignment |
| `case` | Decision per pronoun component in order. POS supplies arity. Keep the blind case judgment available. | Clitic roles, subject recovery, comparison with dependency analysis |
| [dep](../dante_corpus/dep.py) · `line`, `token`, `word` | Derived from source coordinates. | Tree indexing and alignment |
| `head_line`, `head_token`, `deprel` | Joint attachment decision in context. Preserve the root convention and cross-line edges. | Phrase structure, NP roles, skeleton derivation, entity checks |

### Spans and predicates

| Layer and fields | Input and treatment | Consumers |
| --- | --- | --- |
| [np](../dante_corpus/np.py) · `line`, `start`, `end`, `head` | Review ordinary boundaries and head choices against dependency candidates. Fused mentions use the component's host token. | NP nesting, argument expansion and membership checks |
| `text` | Derived from the source span for ordinary phrases and from the component lemma for generated `+` mentions. Investigate surplus mentions separately. | Alignment, display and clitic coverage |
| [skel](../dante_corpus/skel/derive.py) · `line`, `token`, `word` | Review predicate selection against morphology, dependencies and case. Derive the word from the selected token. | Predicate grouping, tuple IDs and propositions |
| `role` | Review the derived relation, including preposition-specific obliques. A dependency `xcomp` can yield a skeleton `attr`. | Argument interpretation and validation |
| `arg_line`, `arg_token` | Review subject selection, coordination, control and omitted arguments. Preserve the accepted target even when a validator accepts an alternative. | NP and entity joins, antecedents and pro-drop features |
| [entity](../dante_corpus/entity.py) · `start_line`, `start_token`, `end_line`, `end_token` | Decision on mention extent, possibly across lines. Seed names and syntax supply evidence. | Mention indexing, overlap checks and argument joins |
| `text` | Derived from the accepted boundaries and normalized source. | Alignment and display |
| `mention_type`, `category`, `canonical` | Decisions on mention form, semantic class and identity. Keep periphrases and ambiguous references reviewable. | Entity lookup, grouping and downstream interpretation |

Processed empty lines in NP, skeleton and entity files carry export sentinels.
Keep them distinct from unprocessed lines. A real predicate with an empty
role has zero arguments. A `subj` row with argument `(0, 0)` represents an
implicit subject. A generated identifier, phrase bracket, or proposition
attribute can be recomputed from its inputs. [Artifact hashes](../dante_corpus/hashes.py)
depend on exact file bytes, so semantic agreement and byte preservation need
separate tests.

## Measurements and decisions

### Morphology

Freeze an exact, case-sensitive dictionary from the 34,139 *Inferno* tokens.
Require one distinct seven-field tuple per surface form. Exclude notes because
editorial flags can be passage-specific. Keep evaluation data out of the
dictionary to measure transfer within the work.

| Evaluation | Tokens | Proposed | Lemma and POS agree | All seven agree |
| --- | ---: | ---: | ---: | ---: |
| *Purgatorio* | 34,053 | 16,374 | 15,834 | 15,628 |
| *Paradiso* | 33,409 | 15,604 | 15,054 | 14,876 |

Keep these readings as pre-annotation. The 1,474 disagreements show why a
unique reading in one canticle cannot authorize automatic acceptance in
another. Measure transfer to a new work separately.

### Case and NP

All 13,461 case positions agree. Generate the target list while retaining
independent evidence for the values. Using dependency labels to predict
case and then using those predictions to confirm the labels would conceal
correlated errors.

All 846 generated clitic mentions occur among 1,006 stored mentions. The
160 extras occur on 112 lines, with 63 mentions in *Inferno* 18 and 97 in
*Inferno* 23. At 18:55 both *colui* and *+colui* appear. Use a multiset
comparison because a set would hide duplicate rows. Inspect both cantos
before deciding whether a generation rule, a historical convention, or the
data needs correction. Ordinary NP boundaries remain outside this count.

### Skeleton

Compare complete predicate payloads within each of 3,477 parse units.
The stored corpus contains 17,626 predicates and derivation produces 17,765.
The following buckets are mutually exclusive. For shared predicates, compare
order first, then cancel identical rows with multiplicity and classify the
remaining roles.

| Report key | Count | Meaning |
| --- | ---: | --- |
| `equal` | 15,240 | Same rows in the same order |
| `order_only` | 15 | Same multiset in a different order |
| `extra_stored_subject` | 1,289 | One additional stored subject |
| `subject_replaced` | 593 | One subject on each side of the difference |
| `subject_vs_empty_role` | 473 | Stored subject versus a derived empty role |
| `other_content` | 16 | Other shared-predicate differences |
| `stored_only` | 0 | Absent from derivation |
| `derived_only` | 139 | Absent from storage |

The three subject categories account for 2,355 of 2,371 shared predicates
with content differences. Of the 473 subjects paired with an empty role,
241 have implicit coordinates and 232 point to a token. All 139 derived-only
predicates have empty roles. Investigate predicate eligibility separately
from subject selection. Replacing all stored tuples with derived rows would
lose accepted readings and introduce additional predicates.

## Handoff to reconstruction

1. Trace the subject groups to explicit, inherited, controlled or implicit
   readings. Inspect the 16 other differences and 139 derived-only predicates
   before defining any persistent correction format.
2. Review the extra mentions in *Inferno* 18 and 23. Then measure ordinary
   NP spans and heads separately, including nested and line-limited spans.
3. Evaluate case values against independent decisions and study morphology
   disagreements by ambiguity and spelling. Keep a held-out sample.
4. Classify discrepancies before introducing a shared editor. Preserve
   the historical JSON as a comparison point. Tests check accounting and
   classification so a reviewed correction can change counts without
   requiring the old corpus to remain frozen.
