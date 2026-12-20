# Corpus Redesign: Pre-annotation, Derivation, and Reusable Workflows

The redesign is implemented. Each canto has one accepted token JSONL
file. Ordinary reads, edits and checks use this snapshot. The six
annotation names identify views. The former directories and forwarding
Makefiles have been removed. See the [maintenance plan](PLAN.md) for
current work and [retirement record](redesign/RETIREMENT.md) for
interchange and migration.

This document records the design rationale and experiments. The original baseline is
`5d243c4`. [ARCHITECTURE.md](ARCHITECTURE.md) describes the current system,
[PLAN.md](PLAN.md) defines the corpus scope, and [HARNESS.md](HARNESS.md)
documents the existing LLM execution infrastructure.

## Design goal

Record each independent linguistic decision once. Use it to propose further
analyses, derive reproducible outputs, and explain which decisions need review
when an input changes. Use the same process for the first analysis of a new
work and the thousandth correction to an existing one.

Reconstruction measurements informed the editable model. Round-trip
tests on all 100 cantos preceded the storage decision.

## Why change the workflow?

Independent annotation helped expose disagreements during construction.
The original workflow required an editor to reconcile several representations of
one reading. Commit `5d243c4` touched 82 annotation TSVs across five layers.
A single verse illustrates the coordination problem.

In *Paradiso* 20:105, *quel d'i passuri e quel d'i passi piedi*, the two
occurrences of *quel* refer to the believers who are the subjects of *uscir*
at 103.6. The first phrase omits *piedi*. A correction involved pronoun
classification, case, two participle lemmas, coordination, NP heads and spans,
and the stored subject of *uscir*. The previous subject passed a check that
allowed equivalent coordination members. The [regression test](tests/test_skel_canonical.py)
now checks the exact coordinates.

An editor should be able to inspect the whole passage, decide the reading,
and see all consequences before saving. A future work should benefit from
the general rules learned here without inheriting a special case for verse 105.

## Vocabulary and responsibilities

| Operation | Responsibility | Example |
| --- | --- | --- |
| Preprocessing | Establish the source and its addressable units | Normalize apostrophes and assign token positions |
| Pre-annotation | Propose analyses from available evidence | Look up a form or suggest a dependency head |
| Disambiguation | Distinguish competing readings in context | Determine whether *quel* stands alone or modifies a noun |
| Adjudication | Accept, revise, or reject a reading and record its basis | Confirm the two coordinated subjects |
| Derivation | Compute consequences of accepted inputs under a specified rule | Expand a fused pronoun into an NP mention |
| Validation | Check constraints, compare evidence, and identify conflicts | Detect an argument pointing to an obsolete head |
| Export | Render the accepted analysis for consumers | Expose API views and optional exchange files |

**Pre-annotation** is the project term for proposing annotations before a
decision. A deterministic dictionary lookup can still produce a tentative
answer. **Derivation** requires both sufficient accepted inputs and a rule
that determines the output. The same rule can support both operations when
its inputs have different levels of certainty.

Track source facts, proposals, adjudicated decisions, and derived values
separately. A missing decision, an explicitly absent argument, and an
unexpressed subject are different states. Preserve these distinctions even
when a legacy export uses sentinel coordinates.

## Evidence from Dante

These experiments measure agreement with the stored corpus. Agreement alone
cannot establish linguistic correctness. The figures below include the
comparison procedures so that the experiments can be repeated without
session-specific scripts.

### Morphological pre-annotation

Build a case-sensitive dictionary from the 34,139 tokens of *Inferno*.
For each exact surface form, collect distinct tuples of lemma, POS, gender,
number, person, tense, and mood. Exclude the note field. Propose a tuple only
when the dictionary contains exactly one distinct analysis for that form.
Keep the dictionary fixed while processing both other canticles.

| Evaluation text | Tokens | Proposed | Coverage | Lemma and POS agree | All seven fields agree |
| --- | ---: | ---: | ---: | ---: | ---: |
| *Purgatorio* | 34,053 | 16,374 | 48.1% | 15,834 (96.7%) | 15,628 (95.4%) |
| *Paradiso* | 33,409 | 15,604 | 46.7% | 15,054 (96.5%) | 14,876 (95.3%) |

Agreement rates use proposed tokens as the denominator. Even this restricted
lookup disagrees on 1,474 complete analyses. Retain the alternatives and
allow review of apparently unambiguous forms. The [Petrarch pilot](redesign/petrarch/README.md) separately evaluates
transfer to another author.

### Case and noun phrases

Across all 100 cantos, [case.targets](dante_corpus/case.py) reproduced the
ordered token positions of all 13,461 stored case rows, line by line.
This establishes where to ask for case information. The grammatical case
values, including multiple slots in a fused form, require separate evaluation.

Compare [np.clitic_mentions](dante_corpus/np.py) with stored NP rows whose
text begins with `+`. Compare multisets of start, end, head, and text within
each line so duplicate mentions remain visible. All 846 generated mentions
were present. *Inferno* contained 160 additional mentions across 112 lines.
For example, *Inferno* 18:55 includes both *colui* and *+colui*.

The existing coverage check detects missing mentions. Audit the additional
rows before changing the rule or removing data. Future checks should report
both directions of disagreement. Ordinary nested NPs need their own experiment.

### Predicate–argument skeleton

For each of the 3,477 units returned by [dep.sentence_groups](dante_corpus/dep.py),
run [derive_unit](dante_corpus/skel/derive.py) on the unit's dependency,
morphology, and case rows. Group both results by predicate coordinate.
Exclude predicate-less line sentinels, retain zero-argument predicates, and
compare the word, role, and argument coordinates with multiplicity.

| Comparison | Predicates |
| --- | ---: |
| Identical, including row order | 15,240 |
| Same content, different order | 15 |
| Present in both, different content | 2,371 |
| Stored only | 0 |
| Derived only | 139 |
| Total stored | 17,626 |
| Total derived | 17,765 |

Of the 2,371 shared predicates with content differences, 1,289 have an
additional stored subject, 593 have a different subject, and 473 have a
stored subject where derivation yields a zero-argument row. Together these
account for 2,355 cases (99.3%). Investigate the other 16 differences and the
139 additional predicates separately.

Subject selection is the first candidate for a focused decision model.
Distinguish explicit subjects, coordination, control, inherited subjects,
and implicit subjects before deciding what must be stored. A successful
validation run permits some equivalent analyses. Exact reconstruction is a
separate test.

## Design decisions

### One editing context per analysis unit

Load the source, token attributes, dependency edges, spans, predicate
decisions, and entity references into a shared `AnalysisUnit`. Use the
existing 1-based line and token coordinates for Dante. Keep source positions
distinct from unit boundaries so regrouping sentences does not renumber
tokens. Include the work and passage identity when addressing another unit.

An analysis unit can span verse lines. Preserve line boundaries for the
current NP export, and make cross-unit references visible when editing.
A change in tokenization requires explicit alignment of old and new
positions before reusing decisions.

| Information | Initial treatment | Question to resolve |
| --- | --- | --- |
| Source and tokens | Preserve source and version preprocessing rules | Can every exported position be traced to the source? |
| Morphology | Propose from lexicons and paradigms, retain accepted readings | Which fields follow uniquely from the selected reading? |
| Dependencies | Store accepted heads and relations | Which constructions can be resolved by rules alone? |
| Case | Generate target slots, adjudicate uncertain values | Which values can be inferred without circular evidence? |
| NPs | Generate clitic mentions and candidate spans | Which boundaries and heads need independent decisions? |
| Skeleton | Derive a baseline and retain reviewed differences | Which subject choices and predicate decisions remain independent? |
| Entities | Seed literal mentions and retain identity decisions | Which aliases and periphrases require knowledge of the work? |
| Phrases and proposition attributes | Continue on-demand derivation | Which rules depend on the language or annotation convention? |

For each proposal or computed value, retain enough information to identify
its input positions, rule or dictionary version, and origin. Preserve the
basis for an adjudicated choice when alternatives matter. A local correction
should identify the input reading it assumes. If that reading changes, flag
the correction for review before reapplying it.

### One update cycle for construction and repair

1. Establish source coordinates and load any previously accepted decisions.
2. Run applicable rules. Populate determined values and collect candidates
   for unresolved decisions.
3. Present relevant context, candidates, and open questions to a reviewer
   or model. Accept targeted changes that identify the affected positions.
   Allow a reviewer to reject every candidate.
4. Recompute affected results. Repeat while new evidence resolves questions.
   Stop when no decisions change. Surface unresolved conflicts and cycles.
5. Validate the complete affected units and show a combined diff, including
   changes outside the initiating unit. Preserve unrelated accepted choices.
6. Save the reviewed changes together. A failed validation or write must
   leave the previous accepted state recoverable.

For *Par.* 20:105, selecting pronominal *quel* opens two case slots.
Confirming coordination and the attachment to *uscir* supplies evidence for
nominative case. The ellipsis decision determines which participle heads
the first modifier. Recompute NP and skeleton candidates, then show the
subject change from 105.10 to 105.1 alongside the span changes. A second
run with unchanged inputs should produce an empty diff.

### Preserve independent evidence

A case assigned from a dependency edge cannot independently confirm that
edge. Record shared inputs and distinguish structural consistency checks
from independent readings. Preserve the option to ask for a case or subject
from the passage alone, withholding the proposed dependency analysis.
Use blind review for ambiguous or unfamiliar constructions and for a sample
of apparently easy cases. Investigate disagreement at the earliest decision
that explains it.

Keep the current independence constraints in [ARCHITECTURE.md](ARCHITECTURE.md)
during migration. In particular, preserve the blind case build and the
separation of skeleton and entity construction. Evaluate any proposed change
to those boundaries against the errors the independent path currently finds.

### Reuse across works

| Scope | Responsibilities |
| --- | --- |
| Shared engine | Coordinates, decisions, rule scheduling, validation, review, persistence, export, and the existing [harness](dante_corpus/harness/) |
| Language and period | Tokenization conventions, morphology, lexicons, syntax, and language-specific derivation |
| Work and edition | Source hierarchy, spelling variants, local vocabulary, entity identities, editorial choices, and reviewed exceptions |

Keep Italian clitics, Dante's verse boundaries, the three canticles, and the
100-canto inventory out of the shared engine. A new work should be able to
reuse the execution and review process while replacing its linguistic rules.

## Starting a new work

1. **Register the source.** Record edition, language, period, structural
   divisions, normalization choices, and the mapping back to the source.
2. **Set aside evaluation passages.** Sample different styles and difficult
   constructions before expanding the dictionary or tuning rules. Reserve
   whole passages to reduce leakage from adjacent context.
3. **Pilot a representative sample.** Start with roughly 100–300 sentences
   if the work permits. Include dialogue, unusual spelling, ellipsis, and
   constructions specific to the text. Run the update cycle and record why
   proposals were rejected.
4. **Expand in batches.** Feed approved readings into the next dictionary
   version. Promote a recurring correction to a rule only after checking
   counterexamples and adding tests. Keep edition-specific decisions local.
5. **Audit the full work.** Compare relation distributions by lemma and
   construction, inspect rare patterns, independently review a sample, and
   rerun derivation with frozen rules. Evaluate reserved passages separately.
6. **Publish reproducible outputs.** Record source, rule, lexicon, and
   decision versions. Verify that the accepted corpus can be exported
   offline without repeating model calls.

Track coverage and agreement separately for each field, plus unresolved
decisions, corrections per thousand tokens, review time, and model cost.
For spans and predicates, count both missing and extra results. Report
cross-work performance separately from within-work reconstruction.

## Migration history

Stage 1 is documented in the [field inventory](redesign/INVENTORY.md), with a
[reproducible baseline](redesign/baseline-5d243c4.json) for the reference corpus.
Stage 2 records [reconstruction experiments and review decisions](redesign/RECONSTRUCTION.md).
Stage 3 introduces [integrated editing in memory](redesign/INTEGRATED_EDITING.md) and lossless TSV adapters.
Stage 4 adds [incremental updates and recoverable saves](redesign/INCREMENTAL_UPDATES.md).
Stage 5 covers [pre-annotation and reviewed reconstruction on Dante](redesign/TRANSFER.md). See also the [Petrarch pilot](redesign/petrarch/README.md).
Stage 6 compares [verse JSONL](redesign/STORAGE.md) and [token JSONL](redesign/TOKEN_STORAGE.md) with TSVs. Token JSONL was selected.
Stage 7.1 starts with the [Inferno 1 cold-start pilot](redesign/BOOTSTRAP.md) before changing any authoritative files.
Stage 7.2 [reviews generated structures and entities](redesign/REFINE.md) with the token analyses held fixed.
Stage 7.3 defines the [construction and correction workflow](redesign/WORKFLOW.md) and migration gates.
Stage 7.4 [stages all 100 cantos and verifies their exports](redesign/MIGRATION.md). The TSVs were still authoritative at that stage.
Stage 7.5.1 introduces the [JSONL file store](redesign/MIGRATION.md#stage-751--jsonl-file-access) used by the migration runner.
Stage 7.5.2 adds [opt-in JSONL queries](dante_corpus/README.md#reading-staged-jsonl) and a [reader comparison](redesign/read_parity.py).
Stage 7.5.3 supports [editing and recovery on isolated JSONL snapshots](redesign/INCREMENTAL_UPDATES.md#editing-a-jsonl-copy).
Stage 7.5.4 adds [integrated validation and resumable draft generation](redesign/MIGRATION.md#stage-754--validation-and-generation).

Stage 7.5.5 makes [one JSONL file per canto](redesign/MIGRATION.md#stage-755--cutover) authoritative for reads and edits.

| Stage | Deliverable | Evidence needed to proceed |
| --- | --- | --- |
| 1. Inventory | Field-by-field map of inputs, independent choices, and consumers | Reproducible baselines for the measurements above |
| 2. Reconstruction | Read-only experiments for skeleton subjects, NP spans, case values, and morphology | Every difference classified as a rule gap, independent decision, source issue, or unresolved case |
| 3. Integrated editing | An in-memory unit with adapters for the original TSVs | Unedited round trips preserve file bytes, public API results, and [per-layer hashes](dante_corpus/hashes.py) |
| 4. Incremental updates | Recompute dependencies, preview changes, and save related edits together | Replay representative corrections, verify idempotence and recovery, and compare incremental results with a full rebuild |
| 5. Transfer | A pilot on another work using the same engine | Held-out quality, review effort, and costs measured against a baseline |
| 6. Storage decision | Select a representation for accepted decisions | Reversible exports and a measured editing benefit |
| 7. Migration | Adopt one token JSONL file per canto and retire legacy annotation storage | Equivalent public views, checks, recovery, hashes and reviewed edits before cutover |

Run the integrated check and the full test suite for each change. Preserve the distinction between dependency
`xcomp` and the skeleton's `attr` role. Review intentional differences against the accepted analysis.

The integrated JSONL files are authoritative. Stage 7.6 [retires per-layer generation and data](redesign/RETIREMENT.md).
Stage 7.7 documents the [current architecture](ARCHITECTURE.md) and [fresh checkout checks](redesign/VERIFICATION.md).
Keep `src/` and `quotes/` unchanged. Scope the migration to Dante. The
remaining transfer work is an independent, timed review on fresh passages
as described in the [RVF 2 benchmark](redesign/petrarch/BENCHMARK.md).
