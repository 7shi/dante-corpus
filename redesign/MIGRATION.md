# Stage 7.4 — Offline conversion of all 100 cantos

[Runner](migrate.py) · [Tests](../tests/test_migrate.py) ·
[Results](migration-5d243c4.json) · [Token contract](TOKEN_STORAGE.md)

**Current storage** — See the [Stage 7.5.5 cutover](#stage-755--cutover) for current commands. Earlier stages record the migration history.

The conversion preserves the accepted Dante analysis. It reads the six
TSV layers and the source text. It runs no inference, imports no pilot
answers and writes only to a fresh directory. Source text,
quotes and the entity catalog stay in place.

## Reproduce the staged conversion

Run from the repository root with the split source available. Choose
fresh output directories. The build and export commands refuse existing
destinations, including incomplete runs.

```sh
uv run python -m redesign.migrate export tmp/baseline
uv run python -m redesign.migrate build tmp/migration-first --baseline tmp/baseline
uv run python -m redesign.migrate build tmp/migration-second --baseline tmp/baseline
diff -qr tmp/migration-first/annotations tmp/migration-second/annotations
cmp tmp/migration-first/manifest.json tmp/migration-second/manifest.json
uv run python -m redesign.migrate verify tmp/migration-first --baseline tmp/baseline --export tmp/migration-restored > tmp/migration-report.json
cmp tmp/migration-report.json redesign/migration-5d243c4.json
```

The example checks the current export round trip. For independent historical
verification, supply [the original files from Git](RETIREMENT.md) as the
baseline instead. The archived report applies only to the cutover version.

For an existing snapshot, omit `--export` to verify it without writing
any files. A successful exit is required. Disregard partial outputs
from failed commands.

Each build writes `annotations/<canticle>/NN.jsonl` under the staging
directory. Verification checks the exact set of JSONL paths and decodes
the bytes on disk using only source lines. Canonical re-encoding must
match. The verifier compares every reconstructed layer with the original
bytes and the existing hash API. With `--export`, it reads back each
restored TSV before comparing. Reference TSVs enter this verification
only after reconstruction.

The build writes `manifest.json` after all checks pass. Each entry contains
SHA-256 digests of the JSONL, raw source file and six annotation streams.
The report fingerprints the sorted manifest. The raw source digest also
detects changes outside the normalized lines used by the token header.
Run against a stable checkout. There is no corpus-wide lock during the
experiment.

## Results and scope

Two independent builds produced identical annotation trees and manifests.
The 100 files contain 101,601 tokens on 14,233 verse lines in 3,477
dependency units. All 600 restored TSVs matched byte for byte and by hash.
The JSONL files total 17,048,667 bytes and the TSVs total 7,885,778 bytes.

A separate check redirected the six legacy readers to the restored TSV
tree and compared the [Stage 3 views](../tests/test_analysis.py) for all
100 cantos. Morphology, case, dependencies, nominal spans, predicates,
entities, phrases, bracketed output and hashes agreed. This verifies
the export path. Stage 7.5 covers direct JSONL reads, editing,
recovery and generation checkpoints.

The staged files and restored exports are disposable local artifacts.
Before cutover, recheck the manifest against the current checkout and
regenerate from accepted data if it has changed. Do not publish a stale
snapshot or maintain two writable authorities.

## Stage 7.5.1 — JSONL file access

[AnnotationStore](../dante_corpus/annotations.py) owns paths and disk
operations. The [token codec](../dante_corpus/token_storage.py) handles
serialization independently of the verse JSONL experiment. The migration
runner uses both. At this stage public reads and edits still used TSVs.

For example, after building the first snapshot above, read it with

```python
from pathlib import Path
from dante_corpus.annotations import AnnotationStore

store = AnnotationStore(Path("tmp/migration-first/annotations"))
snapshot = store.read("paradiso", 20)
assert snapshot.model.unit(105).token(105, 1).form.word == "quel"
```

The default root comes from `_paths.ANNOTATIONS_DIR`. Explicit roots let
migration and tests work on isolated copies. Addresses are restricted
to the 100 Dante cantos. A missing JSONL raises an error. Silent fallback
to TSV could hide incomplete conversion.

The returned snapshot pairs a mutable analysis with its original bytes.
For a fresh destination, `store.write(model, expected=None)` requires an
absent file. For an existing one, pass `expected=snapshot.data`. The store
checks canonical encoding and lossless export, then locks the canticle
directory, compares the current source lines and expected bytes, and
atomically replaces the file only if the bytes changed. A stale snapshot
raises `Conflict`. After a successful write, use the returned snapshot
for subsequent edits.

The lock coordinates cooperating writers on local POSIX filesystems.
A failure before replacement leaves the old file in place. A directory
sync failure after replacement can leave the new file visible. Reopen
before retrying. Linguistic validation, review, stale preview checks
and recovery belong to the editing layer. This low-level interface
does not authorize publishing a draft or modifying a verified snapshot.

A new build using the store matched both the Stage 7.4 annotation tree
and manifest byte for byte. All 600 TSV exports matched the accepted
files and hashes. Run `uv run pytest -q tests/test_annotations.py
tests/test_migrate.py` for focused tests.

## Stage 7.5.2 — Read parity

Use the [staged query option](../dante_corpus/README.md#reading-staged-jsonl)
to read an isolated annotation tree. [The comparison](read_parity.py)
imports the explicit baseline into an in-memory model and compares its
views with the selected JSONL snapshot against the same source and quotes.
The public reader always uses the integrated model.

```sh
uv run python -m redesign.read_parity tmp/migration-first/annotations --baseline tmp/baseline
uv run pytest -q tests/test_jsonl_readers.py
```

Each canto contributes nine API comparisons (six layers, phrases,
bracketed text and hashes), a separate check of the module-level hash
provider, and sixteen CLI comparisons (seven annotation queries and
the hash command in text and JSON). The runner captures the CLI entry
point's stdout in process. The focused tests also make the TSVs unavailable
to the staged reader, exercise a line range, and change one note in an
isolated JSONL file. Only the morphology hash should change on reopening.

The NP forest and predicate tuple formatters now accept decoded rows
directly. Dependency and morphology indexes, case slots and entity links
used by the CLI all come from the selected canto. Snapshot selection
is local to the call so a comparison cannot accidentally switch other
readers or editing sessions.

The Stage 7.5.1 snapshot matched the TSV checkout on all 100 cantos,
including 900 API view comparisons, 100 independent hash comparisons
and 1,600 CLI output comparisons.

## Stage 7.5.3 — Editing and recovery

The [same session interface](INCREMENTAL_UPDATES.md#editing-a-jsonl-copy)
now accepts an explicit JSONL root. Its preview compares the accepted and proposed
JSONL records and lists the affected views. The only annotation file replaced is the selected canto's JSONL.
The TSV checkout was still authoritative at this stage. Use a separate copy when testing
edits because a changed snapshot will no longer match its migration manifest.

Opening each of the 100 staged cantos in a JSONL session produced the
same hashes as the TSV checkout. With no edits, all 100 full previews
returned no changes, protected conflicts or validation issues.

## Stage 7.5.4 — Validation and generation

The [check command](../dante_corpus/README.md#checking-staged-jsonl) runs
the full editing checks on each decoded canto. All 100 staged cantos passed.
The six legacy checks also reported zero violations.

Use a fresh working directory for generation, separate from the verified
migration tree. Each run handles one canto. The source-only prompt uses
the pilot's mode A because the mode B dictionary depends on accepted
Inferno annotations. Only the operator's explicit run command contacts a model.

```bash
uv run python -m redesign.generate plan paradiso 20 --out tmp/drafts
uv run python -m redesign.generate run paradiso 20 --out tmp/drafts --model "$MODEL" --max-calls 3
uv run python -m redesign.generate replay paradiso 20 --out tmp/drafts
uv run dante-corpus --annotation-root tmp/drafts/annotations check paradiso -c 20
```

Repeat run with the same model to continue. The default lifetime limit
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

Only a complete validated canto can create `annotations/paradiso/20.jsonl`.
Repeated identical output is safe. Different output cannot overwrite an
existing draft. Continue corrections through an editing session once
the draft exists. Linguistic review remains necessary before acceptance.

An offline replay of copied Inferno 1 mode A histories with the canto
identity added to the configuration reproduced 32 valid units out of 34.
With the original review edits, all 34 passed and the 993-token file
matched the pilot's reviewed JSONL byte for byte.

## Stage 7.5.5 — Cutover

The authoritative files now live at `annotations/<canticle>/NN.jsonl`.
A fresh conversion matched the Stage 7.5.1 tree and manifest byte for
byte. The manifest SHA-256 was
`56a5c28120b873cd21b45b34e49412a5d7822c284eca4d7ce9c5b6f6628e43c9`.
All 100 cantos passed the integrated checks. The independent export
reproduced 600 TSV files totaling 7,885,778 bytes exactly.

The public canto API, CLI, analysis loader, hashes, edits and recovery
use the same default store. Missing snapshots fail closed so a stale
TSV cannot hide an incomplete checkout. Source-only operations, including
draft generation, read the text independently. Each logical hash still
covers one exported view so a correction leaves unrelated hashes stable.

```bash
uv run dante-corpus check
uv run python -m redesign.migrate export tmp/current-exports
```

Export requires a fresh destination and uses only the accepted JSONL
and source. The older build and verify commands deliberately use an
explicit TSV baseline for migration checks. After a reviewed edit the
baseline may differ from a current export. Do not regenerate accepted
files from that baseline. See [Stage 7.6](RETIREMENT.md) for the retained TSV utilities.
