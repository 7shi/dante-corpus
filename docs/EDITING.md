# Editing a canto and recovering a save

[Architecture](../ARCHITECTURE.md) · [Workflow](WORKFLOW.md) ·
[Session](../dante_corpus/editing.py) · [Transaction](../dante_corpus/_transaction.py) ·
[Tests](../tests/test_editing.py)

## Workflow

Open one canto through `EditSession`. Its `model` holds the integrated token analysis.
Make related changes together and inspect a preview. This example reverses
the two subjects in Paradiso 20.105 for inspection only.

```python
from dante_corpus.editing import EditSession

session = EditSession("paradiso", 20)
unit = session.model.unit(105)
unit.token(105, 1).attach("conj", (105, 6))
unit.token(105, 6).attach("nsubj", (103, 6))

plan = session.preview()
assert plan == session.preview(full=True)
assert plan.changed == ("dep", "skel")
print(plan.diff)
print(plan.reviews)
print(plan.violations)
```

The preview shows the pending edges on line 105 and the corresponding
subject of *uscir* on line 103. It leaves the working model, accepted
skeleton and checkout unchanged. The example is a test of propagation.
Do not publish this hypothetical reading.

For an actual reviewed edit, `session.save(plan)` replays the preview,
rejects stale plans, checks for concurrent file changes, then replaces
the selected JSONL file if changed. On success, reacquire unit and token references from
`session.model`. The session reloads the accepted state. A second preview
without further edits yields an empty diff. Saving here concerns the
working tree only. Git operations remain separate.

## Ownership and decisions

- **Canto as the import and export boundary.** Consumers hash entire canto
  files and entity mentions may cross analysis units. Loading the full canto
  preserves those boundaries while keeping routine token edits local.
- **Unit as the editing context.** An `AnalysisUnit` groups consecutive
  `AnalysisLine` objects. Each line owns an ordered tuple of tokens and the
  editable lists `spans`, `predicates` and `mentions`. A mention belongs to its
  start line. `model.mentions_at(line)` finds overlaps across unit boundaries
  without duplicating the stored mention.
- **One entry per token.** Each `TokenAnalysis` holds the existing typed
  `form` and `edge` and an optional `pronoun` case row. Replace immutable
  row values with `dataclasses.replace`, use `attach` for an edge, or use
  `set_case` to set the full case string. Passing `None` removes the case
  row in memory. A fused form still occupies a single coordinate.
- **Coreference rows belong to their token.** `model.set_coref("7.2:subj", "4.2")` sets the row of a
  position, also `speaker:5:88` or `addressee:5:88`. A third argument gives the name. `None` as the target removes the row.
- **Accepted and derived values stay separate.** `unit.derive()` passes
  the current dependency, morphology and case data to the existing
  skeleton rules. Reconstruction tests found valid differences in subject selection,
  empty predicates and argument coordinates. Replacing the accepted
  predicates during import or preview would lose those choices.
- **Source remains read-only.** `model.source` exposes the original
  `api.Canto`. During an editing session, queries on this object show the
  accepted snapshot while the working model carries pending changes.
  Tokenization, text and quotes remain separate from the accepted token file.
  To correct proper names, edit the owning line's `mentions`. Reopen the
  canto after saving to read the updated `proper_nouns()` result.

## Update policy

The unit is the dependency boundary. A change to a form, dependency or case
row may alter a predicate several lines away. Recompute the old and new
mechanical skeletons and fused pronoun mentions for every such unit.
`full=True` runs the same merge for all units, including unchanged ones, so
the two paths can be compared. Both paths validate the entire canto.
This deliberate extra validation covers multi-line entities and detects
pre-existing problems outside the edited unit.

Group skeleton rows by predicate coordinate and clitic mentions by host
token. For each changed group compare four values.

| Evidence | Action |
| --- | --- |
| Mechanical output unchanged | Preserve pending rows. |
| Pending rows already equal the new output | Preserve the explicit edit. |
| Accepted rows equal the old output and remain untouched | Replace the group in the preview. |
| Accepted rows differ from the old output or the editor supplied another reading | Keep the pending choice visible and require review. |

The exact comparison preserves previously adjudicated subjects, omissions
and order differences. It is a conservative proxy for provenance. An
independent judgment that happened to match the old output cannot be
identified from the accepted snapshot. Inspect automatic changes in the diff.

A review records the affected view (`layer`), line, token and proposed replacement rows.
To accept a proposal, edit that group in the model and preview again.
To preserve pending choices after inspecting every outstanding item,
pass `keep=plan.reviews` to `session.save(plan, keep=plan.reviews)`.
This acknowledges only the listed decisions. Hard and soft validation
failures still block saving. An empty proposal means removing the group.

Which positions need a coreference row follows from the other views, so a change of the grammar can leave a row
without a position or a position without a row. Rows are never changed on their own: the preview lists each as a violation
(`coref 68.2:subj: no such position`) and saving is blocked until the rows are edited in the same session. This check
runs once the other views have no violation. It does not notice a row that still fits but now means something else, so
read the rows near a changed clause.

The reconstruction experiments did not establish sufficiently reliable automatic
rules for ordinary NP boundaries, ambiguous case values, independent
subjects or entity identity. Those choices remain editable. Use
`TokenAnalysis.set_case` for case values and the line lists for spans,
predicate decisions and mentions. Derived API views are rebuilt on read.

## Validation and recovery

The session checks token ownership and export cell boundaries, then runs morphology,
case, dependency, NP, NP-head, skeleton, entity and coreference checks. An invalid input
unit skips downstream derivation. Explicit skeleton sentinels and duplicate
copula and nominal predicate pairs are rejected. Resolve all reported
violations and preview again. Structural import or serialization errors can
raise immediately. No validation result establishes linguistic correctness.

Persistence targets a local POSIX filesystem. The session locks the
canticle directory during import and save. Before writing, it compares
the source and complete JSONL file with the imported versions. A mismatch
requires reopening and reconciling the changes. The recovery protocol
below applies to both the default tree and isolated copies. External
writers must cooperate with the lock. Each transaction covers one canto.

## Verification

Run `uv run pytest -q tests/test_editing.py`. The tests redirect the annotation root to a temporary checkout. They cover incremental versus
full previews, a cross-line edit and reload, clitic refresh, invalid cases,
hard and soft violations, protected arguments, stale plans and files,
failure after replacement, failed rollback, refusal to overwrite
a third version, and repeatable recovery.

## Editing a JSONL copy

`EditSession` and `recover` accept an optional `annotation_root`. Both default to `annotations/`. To try the
cross-line example without touching a verified snapshot, copy one canto
to a fresh temporary directory. Run this example once per directory.

```python
from pathlib import Path
from dante_corpus import analysis
from dante_corpus.annotations import AnnotationStore
from dante_corpus.editing import EditSession

root = Path("tmp/edit-example/annotations")
AnnotationStore(root).write(analysis.load("paradiso", 20), expected=None)
session = EditSession("paradiso", 20, annotation_root=root)
```

Continue with the [preview example](#workflow) starting at
`unit = session.model.unit(105)`. Keep the session bound to the copy.
After inspecting the hypothetical change, `session.save(plan)` would
replace only `tmp/edit-example/annotations/paradiso/20.jsonl`. The diff uses the canonical
`annotations/paradiso/20.jsonl` label even for an isolated copy.
`plan.changed` identifies the affected views. The session revalidates the
preview, checks explicit decisions to keep protected groups, serializes
the refreshed candidate and verifies all exports before writing.
Queries on `session.model.source` show the accepted snapshot while the
editor's pending changes live on the model. Reacquire token references
after a successful save.

The transaction locks the canticle directory and checks both the raw
source and the original JSONL bytes, even for a no-op save. A changed
canto uses one atomic replacement. A short-lived journal records the old
and new bytes so that a failure after replacement can still be rolled
back. The journal for this example is `paradiso/.20.jsonl.edit-journal`
under the selected root. An interrupted transaction blocks new sessions,
snapshot reads and low-level writes for that canto pending recovery.
Each canto has a separate journal.

After inspecting an interrupted save, use the same root for recovery.

```python
from dante_corpus.editing import recover

restored = recover("paradiso", 20, annotation_root=root)
```

Recovery restores the previous version and returns true, or returns false
when there is no pending journal. If the file matches neither recorded
version, it preserves both the external file and the journal for manual
reconciliation. Open a new session after recovery. The lock protects
cooperating processes on a local POSIX filesystem. External writers must
coordinate separately.

[JSONL integration tests](../tests/test_jsonl_editing.py) cover cross-line
propagation, view hashes, protected choices, invalid and stale changes,
a concurrent session, rollback after replacement and interrupted rollback.
