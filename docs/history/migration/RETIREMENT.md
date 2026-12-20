# Stage 7.6 — Retirement of per-layer annotation files

Commit `541aca1` contains both the final six TSVs per canto and the first
authoritative JSONL tree. It is the reference for the historical drivers,
their adapter tests and their prompts. The working tree now has one
accepted annotation file per canto. Source text and quote XML keep their
existing locations and build commands.

## Consumer audit

| Former use | Current path |
| --- | --- |
| Six build targets and their per-layer checkpoints | [Integrated generation](../../WORKFLOW.md#validation-and-generation) in a separate draft directory |
| Layer checks | `make check` or `uv run dante-corpus check`. Run from the repository root. The forwarding Makefiles have been removed. |
| Inventory, reconstruction, pre-annotation training, pilot dictionary and storage measurements | JSONL snapshots. The pilot dictionary still excludes Inferno 1. |
| Rule census, case pilot, skeleton review and corpus tests | `Canto.np_rows()` and `Canto.skel_rows()` expose the accepted rows before nesting or grouping. The other views use the same canto. |
| Skeleton generation and repair | The [review module](../../../tools/skel/review.py) retains prompt construction, reply parsing and candidate evaluation in memory. Persist reviewed decisions through [EditSession](../../EDITING.md). |
| Entity comparison and merge | External sets remain explicit inputs. Morphology comes from the integrated corpus. |
| Catalog generation | `uv run tools/entity/index.py tmp/index.tsv` followed by `cmp tmp/index.tsv resources/entity/index.tsv` |
| Compatibility and migration | `uv run python -m tools.migration.migrate export tmp/exports` writes a fresh tree. Build, verify and reader comparisons take an explicit TSV baseline. |

The [history index](../README.md) locates the preserved prompts
and correction records. Current specifications live in [docs/rules](../../rules). The rule registry, derivation code and validators
remain in the package. The independent proper-noun seed, gazetteer,
entity review decisions and catalog serve distinct purposes. The catalog
is derived and can be checked against all 100 cantos. The case pilot's
saved population and results describe its original experiment.

The six per-canto TSV sets and eight driver files were retired together.
The skeleton driver had separate build and correction modules in addition
to its command script. The CLI and TSV writer were removed from that
workflow. Driver-specific harness tests were retired with those adapters.
The independent seed driver test, generic harness tests, linguistic tests,
proposal tests and integrated generation tests remain.

## Current boundary

The root directories named after the six annotation views have been
removed. Their validators and row types remain available through the
package. The CLI and Python API use a single snapshot. No view has an
implicit TSV directory.

Use `uv run python -m tools.migration.migrate export tmp/current-tsv` for
exchange. The low-level TSV helpers require an explicit `base_dir` for
one view. The [importer](../../../tools/migration/tsv.py) takes a complete baseline tree with
six view directories. Only migration and comparison tools import that
tree. They pass the selected paths directly, without modifying package
globals. The [reader comparison](../../../tools/migration/read_parity.py) now compares views
of the imported model against those of a JSONL snapshot.

## Independent comparison

From the repository root, choose unused paths under `tmp/`. The archive
contains only the original 600 files. The comparison below measures
changes since cutover. Reviewed edits now produce differences. For a
current round trip use the [migration commands](MIGRATION.md#reproduce-the-staged-conversion)
with a fresh export of the same revision.

```bash
mkdir tmp/legacy-baseline
git archive 541aca1 -- 'morph/*/??.tsv' 'case/*/??.tsv' 'dep/*/??.tsv' 'np/*/??.tsv' 'skel/*/??.tsv' 'entity/*/??.tsv' | tar -x -C tmp/legacy-baseline
uv run python -m tools.migration.migrate export tmp/current-tsv
diff -qr tmp/legacy-baseline tmp/current-tsv
```

At retirement the 600 exports totaled 7,885,778 bytes and matched the
originals exactly. The regenerated catalog matched all 1,239 entries.
Later reviewed edits can legitimately change these comparisons.
