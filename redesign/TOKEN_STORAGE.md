# Stage 6 — Token JSONL for Dante

**Decision for Stage 7.** Adopt one UTF-8 JSON Lines file per canto under
`annotations/<canticle>/NN.jsonl`, with one accepted analysis per token.
The six TSVs per canto remain authoritative during this experiment.
Do not maintain two editable copies. Leave `src/`, `quotes/` and the
corpus-wide entity catalog outside the token files.

The [verse experiment](STORAGE.md) tested grouping by verse. Its conclusion
about large diffs still applies to that format. Our additional criterion
is whether one address can carry all the judgments owned by a token,
including reviewed exceptions, without replacing its neighbors.

## 6.2 Record contract

[Codec](../dante_corpus/token_storage.py) · [Tests](../tests/test_token_storage.py)

The following records are from Paradiso 20. The first is the verb on line
103. The second owns the subject and three nested NPs on line 105. The
intervening records are omitted here.

```jsonl
{"line":103,"token":6,"word":"uscir","lemma":"uscire","pos":"verb","number":"pl.","person":"3","tense":"remote past","mood":"indicative","note":"apocope","dep":{"rel":"root","head":[0,0]},"predicate":[{"role":"subj","target":[105,1]},{"role":"obl:di","target":[103,3]},{"role":"obl","target":[104,1]},{"role":"obl:in","target":[104,6]}]}
{"line":105,"token":1,"word":"quel","lemma":"quello","pos":"pronoun","gender":"m.","number":"sg.","case":["nominative"],"dep":{"rel":"nsubj","head":[103,6]},"np":[{"start":1,"end":10,"order":0},{"start":1,"end":4,"order":1},{"start":1,"end":1,"order":2}]}
```

| Field | Meaning and ownership |
| --- | --- |
| `line`, `token`, `word` | One-based source coordinates in reading order and exact spelling. |
| `source` | On 1.1 only, schema version, canticle, canto and SHA-256 of ordered source lines joined by LF. No header record. |
| Morphology | Nonempty lemma, POS, gender, number, person, tense, mood and note at the top level. Missing values export as empty cells. |
| `case` | Ordered list of case slots for a pronoun or fused form. Absence means no case row. |
| `dep` | Relation and head coordinate on the dependent. Root uses `[0,0]`. |
| `np` | List owned by the head. Inclusive token bounds on this verse. Reconstruct the surface from source offsets unless an explicit text value preserves a clitic or exceptional spelling. |
| `predicate` | Ordered list on the predicate. Keep repeated roles, cross-line targets, implicit arguments and empty roles. Preserve `attr` independently of dependency `xcomp`. |
| `entities` | List on the first token. End coordinate is inclusive and may cross verses. Keep type, category and canonical name. Recover surface text from source. |
| `order` | Zero-based position within the verse's NP or entity rows, separately. Keeps export order independent of the order of owners. |
| `width`, `checkpoint` | Preserve short morphology rows and entity resume markers. The latter belongs on the first token of the verse. |

Arrays and fields use a deterministic serialization with LF endings.
Absence of a predicate is distinct from an explicit empty role targeting
`[0,0]`. Inferno 27.118.2 has both an empty role and a subject. An empty
array would lose a row. The codec preserves both without adjudicating
that reading. Predicate rows must follow owner order. Empty NP and
skeleton lines regain their TSV sentinels through the existing exporter.

Store accepted NP spans and arguments even if a rule can predict them.
Recomputing all of them on load could discard corrections. Keep suggestions
and accepted data separate. Apply the [incremental merge](INCREMENTAL_UPDATES.md)
when evidence changes and submit protected disagreements for review.

## 6.3 Reversibility

Run these read-only comparisons from the repository root.

```sh
uv run python -m dante_corpus.storage > tmp/verse.json
cmp tmp/verse.json redesign/storage-5d243c4.json
uv run python -m redesign.token_benchmark > tmp/token.json
cmp tmp/token.json redesign/token-storage-5d243c4.json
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

Before switching readers or removing TSVs, Stage 7 must verify public
queries, byte-compatible exports and hashes, six validators, concurrent
edits, recovery, generation checkpoints and protected decisions. Only
then switch the annotation source of truth and retire redundant writers.
The project remains specific to the Divine Comedy.
