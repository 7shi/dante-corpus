# Stage 7.7 — Fresh checkout verification

The starting revision was `4aa2178`. The checks used a separate Git clone
and a new virtual environment on Linux with CPython 3.13.0 and uv 0.13.7.
The development dependency group installs pytest through the lockfile.
No cloud model or API key is involved.

## Reproduce the check

Run in a new checkout with Python, uv, Make and wget available. A first
installation needs access to GitHub and PyPI. The build retrieves the
[Italian text](https://www.gutenberg.org/ebooks/1000) from Project Gutenberg
unless `src/pg1000.txt` already exists.

```bash
uv sync --locked
make
make check
uv run pytest -q
mkdir -p tmp
uv run tools/entity/index.py tmp/catalog.tsv
cmp resources/entity/index.tsv tmp/catalog.tsv
git status --short
```

The full check requires Inferno 1–34, Purgatorio 1–33 and Paradiso 1–33.
A missing or partial source tree must fail the check. For work on a
specific passage use `uv run dante-corpus check paradiso -c 20`.

## Independent comparison at cutover

Extract `tmp/legacy-baseline` using the [retirement procedure](RETIREMENT.md#independent-comparison).
The original TSVs must come from revision `541aca1` for this comparison.
Use a fresh export directory.

```bash
uv run python -m tools.migration.migrate export tmp/verification-export
diff -qr tmp/legacy-baseline tmp/verification-export
uv run python -m tools.migration.read_parity annotations --baseline tmp/legacy-baseline
```

These comparisons document migration fidelity. After an accepted edit,
review the affected differences against the historical baseline.

## Results on 2026-12-20

The freshly downloaded ebook and the cached copy differed in raw bytes,
including the introductory material. Both builds produced identical
normalized text for all 100 cantos and identical quote XML for all three
canticles. Source alignment and integrated validation passed. All 600
exported TSVs matched the independent baseline byte for byte.
The comparison also matched 900 API views and 1,600 CLI outputs.
The catalog matched the tracked 1,239 entries.

The initial checkout exposed two gaps. The lockfile lacked a test runner,
and an unbuilt checkout could report a successful check of zero cantos.
The development group and the completeness check address these gaps.

The link check also excludes the repository's ignored `tmp/` directory.
A dependency cache there contains third-party Markdown whose links can
point outside the installed package. A regression test keeps nested
documentation directories named `tmp` in scope.

The rebuilt checkout passed 647 tests. After adding the scratch-directory
regression test, the working tree passed all 648 tests. The 29 API and
documentation tests also passed in the checkout built from the fresh
download.
