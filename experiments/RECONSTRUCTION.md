# Stage 2 — Reconstruction experiments

[Design evidence](../ARCHITECTURE.md#evidence-behind-the-design) · [Stage 1 inventory](INVENTORY.md) ·
[Reference results](reconstruction-5d243c4.json) · [Implementation](../dante_corpus/reconstruction.py)

**Decision.** Keep accepted subjects, NP boundaries and heads, pronoun cases
and morphological readings editable. Use the experiments below to propose
readings and route differences for review. The data comes from the same
100 cantos as the inventory at `5d243c4`. No annotations have been rewritten.

## Reproducing the comparison

Run from the repository root with the same prerequisites as Stage 1.

```sh
mkdir -p tmp
uv run python -m dante_corpus.reconstruction > tmp/reconstruction.json
diff -u experiments/reconstruction-5d243c4.json tmp/reconstruction.json
uv run python -m dante_corpus.reconstruction --details > tmp/review.json
```

The summary groups counts by experiment. The optional review file includes
each discrepancy with its experiment, classification, source coordinates
and supporting evidence. Coordinates follow the [inventory](INVENTORY.md).
A span has inclusive start and end token numbers. The same observation can
participate in two experiments, so never add the totals across experiments.

Each difference receives a provisional disposition. These labels describe
how to investigate the difference and do not authorize an edit.

| Disposition | Reason for retaining the evidence |
| --- | --- |
| `source_review` | Inspect the existing representation, including duplicates and ordering, before changing export behavior. |
| `rule_gap` | A validator permits an alternative that strict reconstruction does not select. Determine whether a rule can choose it reliably. |
| `independent_decision` | Preserve the accepted interpretation because current evidence allows competing outcomes. |
| `unresolved` | The experiment cannot distinguish a missing rule, an ambiguous passage, or an annotation error. |

## Subjects and predicate eligibility

The retrospective comparison reuses the existing [control and coordination
walks](../dante_corpus/skel/derive.py) within their original parse units.
The stored target is consulted to explain differences. The separate
singleton trial tests what can be proposed without seeing that target.

| Stage 1 difference | Breakdown | Count |
| --- | --- | ---: |
| Subject replaced | Derived implicit subject resolved to a token in storage | 360 |
| Subject replaced | Inherited subject on a coordinated predicate | 233 |
| Subject added or replacing an empty role | Stored implicit subject | 1,035 |
| Same | Walk reaches an unresolved matrix subject | 137 |
| Same | Stored target matches the sole concrete candidate | 129 |
| Same | Stored target among multiple candidates | 448 |
| Same | Match through coordination or shared NP head | 10 + 3 |

These categories account for all 2,355 subject differences. Check for an
implicit stored subject before testing concrete candidates. A walk reaching
an unresolved controller cannot establish a complete candidate set.
Coordination and shared NP heads explain validator acceptance while leaving
the exact exported coordinate to the editor.

**Singleton trial.** For every derived predicate without a subject, run
the controller walk. Propose the sole concrete candidate only if the walk
has no unresolved matrix subject. Of 585 proposals, 129 exactly reproduce
the stored subject list, 192 conflict with that list and 264 have no stored
subject to compare, including possible absent predicates. Restricting the
trial to cases with a known successful match would hide both failure modes.
This deliberately broad trial measures the risk of treating a validator's
candidate set as a generator. A missing subject does not prove that a
proposal is linguistically wrong.

The other 170 skeleton differences comprise 15 order changes, 139 omitted
empty predicates and 16 other content differences. The [validator](../dante_corpus/skel/rules.py)
allows omission of an argumentless derived predicate. Keep that choice
visible until a rule can also explain which empty predicates are retained.
Ten of the 16 have an extra empty-role row alongside populated rows.
Preserve those rows for byte-level comparison. The other six remain open.

| Predicate | Evidence requiring review |
| --- | --- |
| *Inf.* 24:125.8 | Subject selection and a second stored attribute differ together. |
| *Purg.* 10:60.1 and 60.2 | The additional derived object of *faceva* is one of two stored subjects of *dir*. Review the two predicates together. |
| *Purg.* 28:118.2 and *Par.* 19:62.4 | Only derivation adds an implicit subject. |
| *Par.* 7:88.2 | An empty row accompanies an implicit stored subject where derivation selects a token. |

## Nominal mentions and spans

All 160 surplus `+lemma` mentions occur on simple pronouns (126) or relative
pronouns (34) in *Inferno* 18 and 23. Their text matches the entire lemma.
The [NP reader and validator](../dante_corpus/np.py) allow historical
single-component mentions. Of these 160 rows, 92 coexist with an ordinary
span at the same start, end and head. The other 68 lack that exact ordinary
counterpart. Do not drop these rows in bulk. Review whether the latter need
an ordinary mention and whether any consumer relies on the extra entry.

For ordinary NPs, propose each bare noun, proper noun, pronoun and relative
pronoun. Also propose its contiguous line-local expansion through `amod`,
`det`, `det:poss`, `nummod`, `flat`, `compound` and `nmod`. Omit an expansion
with gaps to avoid silently including unrelated material. Deduplicate
generated spans while preserving stored multiplicity.

| Multiset comparison | Matched | Stored only | Proposed only |
| --- | ---: | ---: | ---: |
| Boundaries | 25,544 | 9,937 | 16,857 |
| Boundaries and head | 25,509 | 9,972 | 16,892 |

Dropping the head requirement recovers just 35 more matches. Prioritize
boundary selection, intermediate nested spans and the treatment of bare
pronouns over head selection. This baseline does not attempt all nominalized
forms or discontinuous dependencies. It cannot replace independent NP data.

## Case and morphology

Freeze both dictionaries on *Inferno* and evaluate *Purgatorio* and
*Paradiso* together. Keep the case experiment blind to dependencies to
preserve an independent check.

- **Case.** For each stored evaluation target, look up the exact surface,
  accepted lemma and POS. Compare the complete case string, including fused
  components. A single training value matches 2,749 times and conflicts 58
  times. Another 5,527 targets have multiple training values and 469 have
  no entry. The lookup can propose a value for 2,807 of 8,803 targets.
  The score assumes accepted morphology and says nothing about recovering
  target locations, which Stage 1 tests separately.
- **Morphology.** Of 31,978 unambiguous surface-form proposals, 30,504 agree.
  Classify the first disagreement in priority order to avoid counting one
  token multiple times. POS differs on 818 tokens, lemma with matching POS
  on 272, and inflection alone on 384. Test contextual POS disambiguation
  before expanding paradigm rules. The trial does not evaluate unseen forms.

## Implications for editing

The next prototype should preview changes to one unit while retaining
accepted values that differ from defaults. Include omitted predicates,
empty rows, exact subject coordinates, ordinary spans and historical mentions
in round-trip tests. Treat the review file as a diagnostic output. Using it
as a permanent override table would copy the answers into the experiment
and conceal whether a rule generalizes. No new storage format is selected.
