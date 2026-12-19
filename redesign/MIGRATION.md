# Stage 7.4 — Offline conversion of all 100 cantos

[Runner](migrate.py) · [Tests](../tests/test_migrate.py) ·
[Results](migration-5d243c4.json) · [Token contract](TOKEN_STORAGE.md)

The conversion preserves the accepted Dante analysis. It reads the six
TSV layers and the source text. It runs no inference, imports no pilot
answers and leaves the public readers and writers on TSVs. Source text,
quotes and the entity catalog stay in place.

## Reproduce the staged conversion

Run from the repository root with the split source available. Choose
fresh output directories. The build and export commands refuse existing
destinations, including incomplete runs.

```sh
uv run python -m redesign.migrate build tmp/migration-first
uv run python -m redesign.migrate build tmp/migration-second
diff -qr tmp/migration-first/annotations tmp/migration-second/annotations
cmp tmp/migration-first/manifest.json tmp/migration-second/manifest.json
uv run python -m redesign.migrate verify tmp/migration-first --export tmp/migration-restored > tmp/migration-report.json
cmp tmp/migration-report.json redesign/migration-5d243c4.json
```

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
the export path. Direct JSONL-backed API and CLI reads, concurrent edits,
recovery and generation checkpoints remain Stage 7.5 work.

The staged files and restored exports are disposable local artifacts.
Before cutover, recheck the manifest against the current checkout and
regenerate from accepted data if it has changed. Do not publish a stale
snapshot or maintain two writable authorities.
