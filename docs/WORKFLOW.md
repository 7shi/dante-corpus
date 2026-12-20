# Building and correcting Dante annotations

Use the same integrated token model for initial analysis,
correction and review. Save accepted linguistic decisions, including
reviewed spans and predicate arguments. Recompute proposals when their
inputs change. An ordinary read must never regenerate a judgment or
contact a model.

For a new canto, follow the [generation commands](#validation-and-generation).
For a correction, [evaluate the proposed reading](#evaluate-a-proposed-reading)
against the accepted [token records](TOKEN_STORAGE.md). Keep source and quotation files
fixed. The [migration record](history/migration/MIGRATION.md) covers importing an external
TSV baseline.

## Units and ownership

- **Token** — one editable owner at a one-based line and token coordinate.
  Keep the spelling fixed. The owner carries its morphology, case slots,
  dependency, NP spans headed there, predicate rows and mentions starting
  there. Follow the [record contract](TOKEN_STORAGE.md#record-contract).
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
   Never train on unreviewed model output. For a genuine cold start, establish an initial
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
   with this baseline. On a correction use the [update policy](EDITING.md#update-policy). Review
   unresolved subjects, ellipsis, nonlocal arguments and conflicting
   readings together with their supporting edges. Keep dependency
   `xcomp` and skeleton `attr` distinct.
6. **Identify entities separately.** Apply the existing
   [entity conventions](rules/ANNOTATION.md). Proper names and demonyms
   cover the name alone. A periphrasis covers the full identifying NP
   without a leading preposition and must identify the referent without
   relying on the scene. Check neighboring lines, canonical name,
   category, mention type and dependency head. Escalate an apparent
   boundary conflict to syntax review. Preserve cross-unit mentions
   during editing. Check cross-unit mentions manually after generation.
7. **Reconcile, validate and preview.** Run the shared cycle below.
   Only a reviewed candidate can be promoted. Keep identifiers and
   corpus-wide entity indexes consistent with accepted mentions.

## Evaluate a proposed reading

1. Locate the canto, line and token. Read the complete dependency unit
   and check mentions that cross its boundaries. Record the current
   reading and the proposed alternative.
2. Check the [annotation conventions](rules/ANNOTATION.md) and
   predicate rules in [English](rules/RULES.md) or
   [Japanese](rules/RULES-ja.md). Use the [skeleton audit](SKELETON_AUDIT.md)
   to distinguish mechanical predictions from reviewed exceptions.
3. Compare [worked examples](pitfalls/README.md) and consult the
   [inventory](INVENTORY.md) and [decision history](history/README.md)
   for context. Check historical claims against the current token records.
4. Inspect the [affected fields](#shared-correction-cycle)
   together. Preview accepted corrections in an [editing session](EDITING.md).
   Keep unresolved findings separate. Follow the [verification guide](VERIFICATION.md)
   when updating rules, examples or tests.

### Select review context

Supply only guidance relevant to the construction. For an independent
evaluation, exclude examples and historical notes that reveal the answer.
Keep the passage, model and settings fixed when comparing guides. Record
missed errors, false positives, review time and usage.

For model-assisted review, follow the [passage review instructions](../tools/review/README.md).
Check each finding against the source before applying the correction cycle below.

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

Follow the [update policy](EDITING.md#update-policy) for derived
predicate groups and clitics. Review ordinary NPs and entities explicitly.

For example, changing the head of the coordination on Paradiso 20.105
must expose the subject of *uscir* on 103.6 in the same preview.
The [historical replay](../experiments/TOKEN_BENCHMARK.md#64-editing-and-correction-evidence)
shows this propagation. Conversely, the failed 58.3 predicate patch in
Inferno 1 illustrates when to reopen the underlying syntax. Repeatedly
editing an argument while its governing analysis stays fixed can leave
the same conflict unresolved.

Stop when a repeat preview produces no further changes. On exhausted
retries, conflicting evidence or repeated oscillation, retain the last
accepted state, record the unresolved proposal and queue it for review.
A deferred patch remains visible in the review record. Passing validators
does not resolve the linguistic question.

Before publishing, compare incremental and full previews, review protected
choices and resolve violations. Reopen the saved canto and verify an empty
preview. Run `make check` and `uv run pytest -q`. Report automatic completion,
deferred items and post-review results separately.

## Validation and generation

Use a fresh working directory for generation, separate from the accepted
corpus. Each run handles one canto. The source-only prompt uses
the pilot's mode A because the mode B dictionary depends on accepted
Inferno annotations. Only the operator's explicit `run` command contacts a model.

The [generation runner](../experiments/generate.py) shares the original
Inferno pilot request loop to preserve checkpoint behavior. Use the
[harness](../HARNESS.md) for new model tasks.

```bash
uv run python -m experiments.generate plan paradiso 20 --out tmp/drafts
uv run python -m experiments.generate run paradiso 20 --out tmp/drafts --model "$MODEL" --max-calls 3
uv run python -m experiments.generate replay paradiso 20 --out tmp/drafts
uv run dante-corpus --annotation-root tmp/drafts/annotations check paradiso -c 20
```

Repeat `run` with the same model to continue. The default lifetime limit
is three attempts per unit. Raise it with `--attempts` if appropriate.
Use `--units N` to select the first N units. Run and replay exit nonzero
if any selected unit remains unresolved. Inspect the validated count
and the draft path separately when selecting only part of a canto.

Keep one writer per checkpoint directory. Each numbered history under
`checkpoints/paradiso/20/` retains replies and feedback. The configuration
binds them to the canto, model and prompt digest. Replay revalidates the
latest replies offline. For manual corrections before draft creation,
put a mapping such as `{"1.1":{"note":"contraction"}}` in
`review-edits.json` beside the histories. Replay the entire canto.
This keeps original replies available and prevents further calls from
changing the inputs to reviewed decisions.

Only a complete validated canto can create `tmp/drafts/annotations/paradiso/20.jsonl`.
Repeated identical output is safe. Different output cannot overwrite an
existing draft. Open the [draft for editing](EDITING.md#editing-a-jsonl-copy)
with `annotation_root=Path("tmp/drafts/annotations")`. Skip the copy step
when the draft already exists. Review its readings before acceptance.

See the [Inferno experiments](../experiments/BOOTSTRAP.md) and [refinement results](../experiments/REFINE.md)
for evidence on dictionary hints and model review.
