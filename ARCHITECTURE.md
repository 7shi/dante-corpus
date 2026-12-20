# Dante corpus architecture

The repository stores one accepted analysis for each of the 100 cantos of
the *Divina Commedia*. A token owns the decisions made about it. A sentence
unit supplies the context for grammar checks. A canto is the boundary for
reading, saving and recovery.

## Data flow

```text
Project Gutenberg ebook 1000
    └── src/split.py → src/<canticle>/NN.txt
                          ├── quotes/quotes.py → quotes/<canticle>.xml
                          └── source lines and token coordinates
                                          │
annotations/<canticle>/NN.jsonl ──────────┤
                                          ▼
                                    AnnotationStore
                                          │
                                    CantoAnalysis
                                 ┌────────┼───────────┐
                                 ▼        ▼           ▼
                            API and CLI  EditSession  TSV exports
                                          │
                                  reviewed save
                                          │
                                   one JSONL file
```

The source text supplies spelling, verse boundaries and offsets.
The [tokenizer](dante_corpus/tokenizer.py) distinguishes apostrophes from
speech delimiters. Coordinates count alphabetic tokens from one within
each verse. Quote trees describe nested speech and remain independent
of grammatical analysis. The build regenerates source and quote assets.
A fresh checkout already contains all accepted annotations.

## What a token owns

The [token-v1 contract](redesign/TOKEN_STORAGE.md) defines field names,
ordering and exceptions. Each line in a JSONL file represents one token.
The first record also identifies the canto, schema and normalized source
digest. [Decoding](dante_corpus/token_storage.py) checks the token sequence
against the source and verifies canonical serialization.

| Decision | Owner | How it is read |
| --- | --- | --- |
| Lemma, part of speech and features | Surface token | `morph()` |
| Ordered case slots, including fused forms | Pronoun-bearing token | `case()` |
| Relation and head address | Dependent token | `dep()` |
| Inclusive spans within a verse | Nominal head | `np_rows()` or nested `np()` |
| Ordered roles and argument addresses | Predicate | `skel_rows()` or grouped `skel()` |
| Mention end, category, type and canonical name | First token of the mention | `entities()` |

For example, in [Paradiso 20](annotations/paradiso/20.jsonl) the record
at 105.1 carries the pronoun case, the dependency on 103.6 and three
nominal spans. The subject role belongs to the predicate at 103.6.
An edit at 105.1 can therefore change a different verse. A mention can
also extend beyond a unit. Its start determines where it is stored.

## Reads and derived views

[api.canto](dante_corpus/api.py) pins the six views to one decoded
snapshot. Opening a new object reflects subsequent saves. An explicit
`annotation_root` selects an isolated tree for that call. Missing or
invalid snapshots fail without consulting old exports. All six views
share the same lifetime. The [TSV importer](redesign/tsv.py) accepts
an explicit comparison tree for offline migration only. Text-only
operations use `source_canto` or `ref` and can run before annotations exist.

[analysis.py](dante_corpus/analysis.py) groups aligned tokens into lines
and dependency units. The [phrase reader](dante_corpus/phrase.py)
builds constituents from accepted dependencies and morphology on demand.
Skeleton queries group stored roles. Running the [derivation rules](dante_corpus/skel/derive.py)
is a separate step used for comparison and correction. A reviewed
predicate can legitimately differ from the mechanical proposal.

[Hashes](dante_corpus/hashes.py) identify the logical content of each
view. The six annotation digests use the deterministic TSV serialization
of that snapshot, preserving compatibility with downstream consumers.
Text uses the source file bytes. Speech uses the canto element of the
canticle XML. A single file replacement can therefore leave several
view hashes unchanged.

## Corrections and validation

1. Open an [EditSession](dante_corpus/editing.py). The accepted snapshot
   stays available while the working model accumulates changes.
2. Preview the combined edit. The session compares old and new mechanical
   proposals for predicate groups and clitic mentions. It refreshes groups
   that previously matched the rules and flags conflicting reviewed choices.
3. Inspect the JSONL diff and the list of affected views, protected groups and violations. Validation
   checks token features, pronoun slots, dependency graphs, spans and heads,
   predicate arguments and entity mentions. A clean check still requires
   linguistic review.
4. Save the reviewed preview. The session recomputes the plan, verifies
   the six exports after encoding, and checks the original source and
   annotation bytes under a directory lock.

The [transaction](dante_corpus/_transaction.py) uses atomic replacement
and a synchronized journal on a local POSIX filesystem. An unfinished
save blocks access to that canto until recovery. Recovery refuses to
overwrite an unrelated third version. See [editing and recovery](redesign/INCREMENTAL_UPDATES.md)
for a worked example and the limits of advisory locking.

## Proposals and publication

[Pre-annotation](dante_corpus/preannotation.py) supplies candidates from
reviewed examples. The [generation runner](redesign/generate.py) can
also start with the source alone. It stores prompts, replies and feedback
per unit in a separate work directory. Offline replay validates saved
answers and can apply explicit review edits. Only a complete validated
canto can create a draft snapshot. A draft still needs review before
acceptance. The [workflow](redesign/WORKFLOW.md) explains which judgments
require context.

The [entity catalog](resources/entity/index.tsv) is a derived index. Rebuild and
compare it after changing mentions. The [retirement record](redesign/RETIREMENT.md)
lists the remaining resources and compatibility tools. The former
per-layer design is available with `git show 541aca1:ARCHITECTURE.md`.
