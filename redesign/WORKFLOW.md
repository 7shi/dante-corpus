# Building and correcting Dante annotations

**Decision.** Use the same integrated token model for initial analysis,
correction and review. Save accepted linguistic decisions, including
reviewed spans and predicate arguments. Recompute proposals when their
inputs change. An ordinary read must never regenerate a judgment or
contact a model.

Use [the generation runner](MIGRATION.md#stage-754--validation-and-generation) for new drafts. The [bootstrap](BOOTSTRAP.md)
and [refinement](REFINE.md) runners implement experiments on Inferno 1.
[EditSession](INCREMENTAL_UPDATES.md) handles current corrections against
the [token JSONL files](TOKEN_STORAGE.md) in `annotations/`. See the
[cutover record](MIGRATION.md#stage-755--cutover) for compatibility exports.

## Three starting points

| Task | Starting state | First operation |
| --- | --- | --- |
| New analysis | Frozen source, no accepted rows | Tokenize and create a draft with one record per coordinate |
| Correction | Accepted canto and its source revision | Open the affected dependency unit and inspect related mentions |
| Migration | Explicit external TSV baseline | Convert and compare offline, preserving all decisions |

Migration runs **no inference**. It never substitutes a pilot draft for
an existing canto. Keep `src/` and `quotes/` unchanged. The scope is the
Divine Comedy, including the existing canticle and canto addressing.

## Units and ownership

- **Token** — one editable owner at a one-based line and token coordinate.
  Keep the spelling fixed. The owner carries its morphology, case slots,
  dependency, NP spans headed there, predicate rows and mentions starting
  there. Follow the [record contract](TOKEN_STORAGE.md#62-record-contract).
- **Dependency unit** — the context for syntactic analysis and derivation.
  Use `dep.sentence_groups`. A single verse can omit the governing verb.
  Present the entire unit when requesting a correction.
- **Canto** — the validation and save boundary. Include entity mentions
  overlapping the changed passage even when their owner is outside it.
- **Corpus** — audit conventions and canonical names across cantos. A
  recurring disagreement can motivate a rule and regression test. Keep
  individual readings local until the rule has been checked elsewhere.

## From source to a reviewed draft

1. **Freeze input.** Record the source digest, tokenization and rule
   revision, prompt version, model identifier and optional lexicon source.
   Reject stale coordinates after a text change. Store intermediate
   responses, validation feedback and retry counts outside the accepted
   corpus. A missing response is pending work. An explicit empty patch
   records a completed review with no changes.
2. **Pre-annotate.** Start without a dictionary when none exists. Otherwise
   collect exact-form alternatives from a frozen set of accepted passages.
   Exclude the evaluation passage and keep tentative choices reversible.
   Never train on unreviewed model output. The first-canto pilot used
   Inferno 2–34 for B. For a genuine cold start, establish an initial
   reviewed batch before making a dictionary available to later batches.
3. **Resolve morphology, case and syntax together.** Ask for contextual
   readings, pronoun case slots and dependency heads across the unit.
   Validate coordinate coverage, closed feature sets, fused-token arity
   and the dependency graph before traversing it. Return the failing
   coordinates and rule to the reviewer. Preserve independent decisions
   when correcting a field. Do not count a case inferred from an edge
   as independent evidence for that edge.
4. **Generate and select NPs.** Generate clitic mentions and candidate
   ranges from reviewed forms and edges. Compare against existing spans,
   including nested phrases. Present additions, possible deletions and
   competing heads together. Permit the reviewer to supply a missing
   span or reject every suggestion. Preserve explicit exceptional text
   and previously reviewed clitics.
5. **Derive predicate arguments.** Use morphology, case and dependencies
   as inputs to `AnalysisUnit.derive()`. On a new passage seed the draft
   with this baseline. On a correction use the merge below. Review
   unresolved subjects, ellipsis, nonlocal arguments and conflicting
   readings together with their supporting edges. Keep dependency
   `xcomp` and skeleton `attr` distinct.
6. **Identify entities separately.** Apply the existing
   [entity conventions](../docs/history/entity/PROMPT.md). Proper names and demonyms
   cover the name alone. A periphrasis covers the full identifying NP
   without a leading preposition and must identify the referent without
   relying on the scene. Check neighboring lines, canonical name,
   category, mention type and dependency head. Escalate an apparent
   boundary conflict to syntax review. Preserve cross-unit mentions
   during editing. The pilot cannot create a new cross-unit mention.
7. **Reconcile, validate and preview.** Run the shared cycle below.
   Only a reviewed candidate can be promoted. Keep identifiers and
   corpus-wide entity indexes consistent with accepted mentions.

## Shared correction cycle

A reviewer or LLM proposes changes against a specific snapshot. For
sparse patches, omission means preserve the current value. An explicit
empty array removes the owned group, subject to validation. A nonempty
array replaces the complete group on that owner. Show the current group
before asking for a replacement. Reject duplicate owners, unknown fields,
out-of-scope coordinates and invalid references. Keep transport and
format corrections separate from linguistic decisions.

| Changed evidence | Recompute or inspect |
| --- | --- |
| Lemma, POS or fused components | Case slots, clitics, dependency legality, affected spans and arguments |
| Case, head or dependency label | Predicate groups in the unit, NP heads and overlapping entity heads |
| NP bounds or head | Span text, nesting, coverage and argument references |
| Predicate or argument override | Agreement with the supporting syntax and any protected reading |
| Entity bounds or identity | Surface, external head, scope and catalog consistency |

For derived predicate groups and clitics, compare the old mechanical
result, previously accepted value, pending value and new mechanical
result. Apply the [Stage 4 merge](INCREMENTAL_UPDATES.md) only where
the old baseline matched the accepted group and no independent edit
intervenes. If the pending value already matches the new result, keep it.
Surface remaining conflicts with both readings and their evidence.
Ordinary NPs and entity decisions require explicit review.

For example, changing the head of the coordination on Paradiso 20.105
must expose the subject of *uscir* on 103.6 in the same preview.
The [historical replay](TOKEN_STORAGE.md#64-editing-and-correction-evidence)
shows this propagation. Conversely, the failed 58.3 predicate patch in
Inferno 1 illustrates when to reopen the underlying syntax. Repeatedly
editing an argument while its governing analysis stays fixed can leave
the same conflict unresolved.

Stop when a repeat preview produces no further changes. On exhausted
retries, conflicting evidence or repeated oscillation, retain the last
accepted state, record the unresolved proposal and queue it for review.
A deferred patch remains visible in the review record. Passing validators
does not resolve the linguistic question.

## Evidence for the decisions

| Observation | Consequence |
| --- | --- |
| On 795 paired tokens, B gained 46 full morphology matches but lost 20 dependency matches. Total input volume was 2.17 times A. | Keep dictionary hints optional. Test compact suggestions before making them the default. |
| NP F1 went from 51.5% to 65.7% with mechanical union and 67.7% after selection. Selection removed 92 false positives at a cost of 34 matches relative to union. | Measure precision and recall separately. Prioritize uncertain spans for review and retain rejected alternatives in the experiment log. |
| Predicate F1 rounded to 77.2% before and after review with fixed syntax. | Derive first and focus model calls on conflicts. Test joint syntax and argument repair separately. |
| Exact entity F1 rose from 39.2% to 47.9%. On automatically accepted tasks, identity improved while span F1 declined. | Replace the pilot's minimal-phrase instruction with the corpus convention in future prompts. Score identity, boundaries and complete mentions independently. |

See the [paired comparison](BOOTSTRAP.md#complete-inferno-1-run) and
[full refinement results](REFINE.md#full-b-run). The latter include seven
deferred patches. One canto cannot establish expected savings or human
review effort. The compact dictionary, targeted review and revised entity
prompt are design choices awaiting evaluation. Keep the original pilot
prompts frozen for replay.

## Publication and migration gates

Today, use the [editing workflow](INCREMENTAL_UPDATES.md#workflow) for
accepted corrections. Compare incremental and full previews, resolve
violations and explicitly review protected differences. Check the source
and annotation snapshot again before committing a save. A failed or
interrupted write must leave a recoverable accepted version. Reopen the
canto and verify an empty preview. Run `make check` for all six views and `uv run pytest -q` for the full suite.
Report automatic completion, deferred items and post-review results
separately.

| Stage | Deliverable and acceptance check |
| --- | --- |
| 7.4 | Generate 100 token files in an isolated location. Decode using source text alone and recover all 600 TSV byte streams and layer hashes. Verify deterministic regeneration. |
| 7.5 | Switch consumers and writers together after testing API and CLI parity, incremental edits, validation, stale writes, recovery and resumable generation. Preserve a compatible TSV exporter. |
| 7.6 | Retire old annotation files and drivers only after checking direct path consumers, prompts, rules, history and entity resources. Keep one writable authority. |
| 7.7 | Update the public workflow and architecture, verify a fresh checkout and rerun all checks. |

The [fresh checkout checks](VERIFICATION.md) complete the migration.
The current pilot scores do not justify regenerating accepted annotations.
