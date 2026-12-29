# Token JSONL for Dante

The accepted corpus uses one UTF-8 JSON Lines file per canto under
`annotations/<canticle>/NN.jsonl`, with one accepted analysis per token.
The [cutover](history/migration/MIGRATION.md#stage-755--cutover) made these files authoritative.
Do not maintain two editable copies. Leave `src/`, `quotes/` and the
corpus-wide entity catalog outside the token files.

## Record contract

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
| `coref` | Coreference rows, on the token of the position, or on the first token of a quote for its speaker and addressee ([below](#coreference)). |
| `order` | Zero-based position within the verse's NP or entity rows, separately. Keeps export order independent of the order of owners. |
| `width`, `checkpoint` | Preserve short morphology rows and entity resume markers. The latter belongs on the first token of the verse. |

Arrays and fields use a deterministic serialization with LF endings.
Absence of a predicate is distinct from an explicit empty role targeting
`[0,0]`. Inferno 27.118.2 has both an empty role and a subject. An empty
array would lose a row. The codec preserves both without adjudicating
that reading. Predicate rows must follow owner order. Empty NP and
skeleton lines regain their TSV sentinels through the existing exporter.

### Coreference

Who or what a word stands for. *Inferno* 5.19.1 opens a quote and is a verb with a subject of its own:

```jsonl
{"line":19,"token":1,"word":"guarda","coref":[{"role":"speaker","quote":"5:19","target":["17.2"]},{"role":"addressee","quote":"5:19","target":["17.4"]},{"slot":"subj","target":["addressee:5:19"]}]}
```

(The other fields are left out.) A row about the word itself has no `slot`. `subj` is the unexpressed subject of a verb, a digit one
of the pronouns fused into the word. `target` lists what it takes up: the coordinate of a word, the party of a quote, or a
fixed value such as `narrator`, `(self)` or `(clause)`. `name` lists who that is where `entities` does not say it. The
values are explained in the [description of the layer](../coref/README.md#format). The order is the parties of the quote,
then the word, then its slots.

The view has the columns `coord`, `word`, `target` and `name`. The coordinate is put together from the token and the slot
(`19.1:subj`) or the quote (`speaker:5:19`). A canto without any row is a draft whose coreference is still to be made.
`dante-corpus check` accepts that only under an explicit `--annotation-root`.

Store accepted NP spans and arguments even if a rule can predict them.
Recomputing all of them on load could discard corrections. Keep suggestions
and accepted data separate. Apply the [incremental merge](EDITING.md)
when evidence changes and submit protected disagreements for review.

See the [storage benchmark](../experiments/TOKEN_BENCHMARK.md) for round-trip measurements.
