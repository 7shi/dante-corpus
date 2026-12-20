# Stage 6.1 — Verse JSONL experiment

**Provisional decision for the verse format.** Keep TSVs in use pending the
[token-level comparison and final decision](../docs/TOKEN_STORAGE.md). Continue to
edit related decisions together through [EditSession](../docs/EDITING.md).
Use its preview to review dependent changes and its recoverable save to
publish them. No data migration, dual writes or new runtime dependency
are needed.

The original maintenance problem was the effort of finding and updating
related decisions across files. Stages 3 and 4 put those decisions in one
editable model. This experiment asks what benefit remains from also
putting them in one file. The candidate reduces file count and gives a
single replacement boundary per canto. It also makes a small edit replace
more data and exposes more unrelated text in line-based review.

## Candidate and compatibility

[The experiment](../dante_corpus/storage.py) builds one UTF-8 JSON Lines
document per canto in memory. A versioned header identifies the canticle,
canto and digest of the ordered source lines joined with LF. Each verse
has one record. Tokens group morphology, short-row width, optional case,
dependency label and head coordinates. Position supplies the token index.
Ordered arrays retain spans, skeleton arguments and mentions at their
starting line. Checkpoints survive even when there are no mentions.
Keeping one verse per record bounds most diffs to the edited verses.

The decoder receives only the document and the existing source. It checks
the header, line and token alignment, spelling and canonical encoding.
It rebuilds dependency units using the current grouping rules. The
candidate depends on the current column order, tokenizer and grouping
rules. It is an experimental codec for trusted snapshots. Publication
would still require the linguistic checks and concurrency safeguards.

Across all 100 cantos, the reconstructed model exported all 600 TSVs
byte-for-byte, preserving their layer hashes. We also compared the
candidate round trip after each hypothetical change with the edited
model's TSV export. Source text, quotes and application code stay outside
both storage totals. The experiment never saves an edit.

## Measurements

[Recorded results](storage-5d243c4.json) use the same annotation baseline
as the [inventory](INVENTORY.md). Run from the repository root.

```sh
uv run python -m dante_corpus.storage > tmp/storage.json
cmp tmp/storage.json experiments/storage-5d243c4.json
uv run pytest -q tests/test_storage.py
```

| Six-layer corpus | TSV | JSON Lines |
| --- | ---: | ---: |
| Files | 600 | 100 |
| Uncompressed bytes | 7,885,778 | 10,874,109 |

| Edit scenario | Format | Files replaced | Replacement bytes | Diff lines | Diff bytes |
| --- | --- | ---: | ---: | ---: | ---: |
| One note per canto | TSV | 100 | 3,705,072 | 200 | 7,564 |
| One note per canto | JSON Lines | 100 | 10,875,009 | 200 | 147,090 |
| Two subjects in Par. 20 | TSV | 2 | 30,467 | 6 | 136 |
| Two subjects in Par. 20 | JSON Lines | 1 | 111,915 | 4 | 3,924 |

The first scenario independently appends ` [review]` to the first token's
note in each canto. The second starts from the untouched model and replays
the [Stage 4 subject swap](../docs/EDITING.md) at line 105. Incremental
refresh also changes the predicate on line 103. This hypothetical change
tests propagation without revising the accepted reading.

Replacement bytes count the full new contents of changed files. Diff
bytes count removed and inserted lines including LF, excluding context,
headers and markers. The comparison uses Python's line-based
`SequenceMatcher` with its popularity heuristic disabled. These counts
measure review granularity and replacement payload. They do not measure
Git pack size, filesystem writes, latency or human review time.

The candidate occupies 38% more space. Note edits expose about 19 times
as many bytes in the diff. The subject swap cuts the number of replaced
files from two to one, but the diff includes about 29 times as many
bytes. Unrelated decisions on the same verse would also share a merge
boundary. The file count reduction alone does not justify migrating
readers, hash consumers and the recovery protocol.

## When to reconsider

Revisit storage if real editing sessions reveal persistent multi-file
recovery problems or measured query bottlenecks. For cross-corpus queries,
first benchmark a rebuildable index keyed by layer hashes. This comparison
covers the verse-oriented format only. A database would need its own
query, transaction, concurrent editing and reproducible export tests.

The [Petrarch evaluation](petrarch/BENCHMARK.md) still lacks independent
human timing and cost measurements. Those concern the annotation workflow
and cannot be inferred from these storage measurements.
