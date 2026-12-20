# Token storage benchmark

The [verse experiment](STORAGE.md) tested grouping by verse. Its conclusion
about large diffs still applies to that format. Our additional criterion
is whether one address can carry all the judgments owned by a token,
including reviewed exceptions, without replacing its neighbors.

## 6.3 Reversibility

Run these read-only comparisons from the repository root.

```sh
uv run python -m dante_corpus.storage > tmp/verse.json
cmp tmp/verse.json experiments/storage-5d243c4.json
uv run python -m experiments.token_benchmark > tmp/token.json
cmp tmp/token.json experiments/token-storage-5d243c4.json
uv run pytest -q tests/test_storage.py tests/test_token_storage.py
```

The [benchmark](token_benchmark.py) loads 100 cantos. Each decoder receives
only the source and serialized bytes. Re-encoding must reproduce the same
bytes. All 600 reconstructed layer exports match the original TSV bytes
and therefore their content hashes. The same checks run on simulated
edits. The codec is a trusted-snapshot experiment. Canonical byte checks
alone cannot establish linguistic correctness.

## 6.4 Editing and correction evidence

[Verse results](storage-5d243c4.json) · [Token results](token-storage-5d243c4.json)

| Measure | TSV | Verse JSONL | Token JSONL |
| --- | ---: | ---: | ---: |
| Files | 600 | 100 | 100 |
| Total bytes | 7,885,778 | 10,874,109 | 17,048,667 |
| Note changes, diff bytes | 7,564 | 147,090 | 53,506 |
| Subject swap, diff bytes | 136 | 3,924 | 1,638 |
| Historical correction, files touched | 5 | 1 | 1 |
| Historical correction, old + new lines | 37 | 4 | 18 |
| Historical correction, diff bytes | 1,047 | 3,853 | 3,429 |
| Historical correction, replacement bytes | 79,676 | 111,915 | 173,672 |
| Verses 103–105 before correction, records | 69 | 3 | 24 |
| Verses 103–105 before correction, bytes | 1,898 | 2,570 | 4,018 |

Note and subject scenarios repeat the [Stage 6.1 measurements](STORAGE.md).
The first-token note test includes the source metadata in changed records.
Context counts include stored records beginning on these verses, excluding
headers, prompt instructions and source text outside the records. Diff
bytes include removed and added lines, excluding context and headers.

For the historical correction we reconstructed the six pre-edit files
for Paradiso 20 and checked their SHA-256 values against commit `513d087`.
The replay substitutes the accepted verse 105 records from `5d243c4`,
leaving the old subject of *uscir* on 103.6 in place. The Stage 4 merge
updates its target from 105.10 to 105.1 and passes validation. All six
exports reproduce the accepted correction. Eight changed tokens plus
the updated predicate account for the nine changed records.

This simulates a reviewed response using known answers. It tests whether
a correction can be supplied locally and propagated safely. It does not
measure LLM accuracy, human time, tokenizer cost or model latency. The
same integrated editor can propagate the correction with TSV storage.
For an LLM, present the relevant unit and request changed fields keyed by
coordinates. The application should preserve unrelated fields, recompute
layout metadata, check the source revision and validate the full candidate.
Never ask a model to reproduce hashes or rewrite a whole canto.

## 6.5 Decision and migration boundary

The decisive benefit is locality in the stored representation. All
judgments owned by *quel* can be inspected and changed together. Corrections
to different tokens on a verse can occupy independent Git lines. The
historical correction affects one file, while verse JSONL requires
replacing unrelated neighboring tokens in each changed verse. Token JSONL
reduces diff bytes relative to verse JSONL in all three scenarios.

The trade-off is 2.16 times the TSV storage, larger replacements and more
bytes for raw prompt context. A change to one field still touches its
whole token. Two edits on the same token can conflict. These costs are
acceptable for a 17 MB corpus given the priority on integrated editing.
Retain compact TSV export for consumers and use field-level previews for
review. No prompt savings are assumed.

The [migration](../docs/history/migration/MIGRATION.md) verified the public queries, exports, hashes,
validators, recovery and generation checkpoints. [Stage 7.6](../docs/history/migration/RETIREMENT.md)
retired the redundant per-layer files. The project remains specific to
the Divine Comedy.
