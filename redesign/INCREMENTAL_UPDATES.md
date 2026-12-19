# Stage 4 — Incremental updates and recoverable saves

[Migration plan](../REDESIGN.md) · [Editing model](INTEGRATED_EDITING.md) ·
[Session](../dante_corpus/editing.py) · [Transaction](../dante_corpus/_transaction.py) ·
[Tests](../tests/test_editing.py)

## Workflow

Open one canto through `EditSession`. Its `model` is the Stage 3 editing model.
Make related changes together and inspect a preview. This example reverses
the two subjects from the Stage 3 demonstration for inspection only.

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
only changed TSVs. On success, reacquire unit and token references from
`session.model`. The session reloads the accepted state. A second preview
without further edits yields an empty diff. Saving here concerns the
working tree only. Git operations remain separate.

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
identified from the existing TSVs. Inspect automatic changes in the diff.

A review records the layer, line, token and proposed replacement rows.
To accept a proposal, edit that group in the model and preview again.
To preserve pending choices after inspecting every outstanding item,
pass `keep=plan.reviews` to `session.save(plan, keep=plan.reviews)`.
This acknowledges only the listed decisions. Hard and soft validation
failures still block saving. An empty proposal means removing the group.

The Stage 2 experiments did not establish sufficiently reliable automatic
rules for ordinary NP boundaries, ambiguous case values, independent
subjects or entity identity. Those choices remain editable. Use
`TokenAnalysis.set_case` for case values and the line lists for spans,
predicate decisions and mentions. Derived API views are rebuilt on read.

## Validation and recovery

The session checks TSV ownership and cell boundaries, then runs morphology,
case, dependency, NP, NP-head, skeleton and entity checks. An invalid input
unit skips downstream derivation. Explicit skeleton sentinels and duplicate
copula and nominal predicate pairs are rejected. Resolve all reported
violations and preview again. Structural import or serialization errors can
raise immediately. No validation result establishes linguistic correctness.

Persistence targets a local POSIX filesystem with directory locks, atomic
file replacement and directory synchronization. Sessions coordinate through
an advisory lock on the morphology directory of the canticle. An open
session holds no lock while a reviewer is thinking. Before writing, compare
the source and all six TSVs with the imported snapshot, including untouched
layers. A mismatch requires reopening and reconciling the changes.

A save writes a synchronized journal beside the morphology TSV containing
the old and proposed bytes of changed files. Each replacement is staged in
the destination directory. After checking the resulting files, removing
the journal completes the transaction. A write failure triggers rollback.
If a process stops during replacement or rollback, another session refuses
to open that canto until recovery. After inspecting the interrupted save,
call `editing.recover(canticle, number)` from `dante_corpus.editing` to restore
the original versions. The function returns false if no journal exists.
Recovery first checks every recorded file and stops if any contains a third
version. Preserve the journal and reconcile those external edits manually.

Only cooperating sessions take the lock. Other readers can see a mixture
of file versions during replacement, and an external writer can race with
the checks. Avoid simultaneous edits through legacy drivers. Recovery
covers a single canto. Source realignment, multiple cantos in one operation,
and transparent snapshot isolation for external readers remain out of scope.

## Verification

Run `uv run pytest -q tests/test_editing.py`. The tests redirect every
annotation layer to a temporary checkout. They cover incremental versus
full previews, a cross-line edit and reload, clitic refresh, invalid cases,
hard and soft violations, protected arguments, stale plans and files,
failure on the second replacement, failed rollback, refusal to overwrite
a third version, and repeatable recovery.

## Editing a JSONL copy

Stage 7.5.3 adds an optional `annotation_root` to `EditSession` and
`recover`. Without it the original TSV workflow applies. To try the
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
unit = session.model.unit(105)
unit.token(105, 1).attach("conj", (105, 6))
unit.token(105, 6).attach("nsubj", (103, 6))
plan = session.preview()
assert plan == session.preview(full=True)
assert plan.changed == ("dep", "skel")
print(plan.diff)
```

After inspecting the hypothetical change, `session.save(plan)` would
replace only `tmp/edit-example/annotations/paradiso/20.jsonl`. The paths
in the diff label the logical TSV exports. The session revalidates the
preview, checks explicit decisions to keep protected groups, serializes
the refreshed candidate and verifies all six exports before writing.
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
Other cantos and the TSV tree have separate journals.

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
propagation, layer hashes, protected choices, invalid and stale changes,
a concurrent session, rollback after replacement and interrupted rollback.
