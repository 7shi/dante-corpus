# Integrated editing in memory

[Architecture](../ARCHITECTURE.md) · [Stage 2 findings](RECONSTRUCTION.md) ·
[Adapter](../dante_corpus/analysis.py) · [Compatibility tests](../tests/test_analysis.py)

## Working with a passage

Load one complete canto. The sentence groups used by dependency analysis
define the units. A reference to any line of a unit returns the same object.
The following example replays a change of subject in memory.

```python
from dante_corpus import analysis

model = analysis.load("paradiso", 20)
unit = model.unit(105)
assert unit is model.unit(103)
first = unit.token(105, 1)
second = unit.token(105, 6)
assert first.form.lemma == "quello"
assert first.pronoun.case == "nominative"
assert first.edge.head_line == 103

before = model.export()
first.attach("conj", (105, 6))
second.attach("nsubj", (103, 6))
preview = unit.derive()
assert any(r.role == "subj" and r.arg_token == 6 for r in preview[103])
after = model.export()
assert {layer for layer in before if before[layer] != after[layer]} == {"dep"}
```

The example deliberately changes the reading for inspection. It does not
represent a proposed correction. Discard the model to discard pending edits.
The accepted skeleton remains available for comparison. The returned bytes
are a serialization preview and have not passed the grammatical checks.

## Ownership and decisions

- **Canto as the import and export boundary.** Consumers hash entire canto
  files and entity mentions may cross analysis units. Loading the full canto
  preserves those boundaries while keeping routine token edits local.
- **Unit as the editing context.** An `AnalysisUnit` groups consecutive
  `AnalysisLine` objects. Each line owns an ordered tuple of tokens and the
  editable lists `spans`, `predicates` and `mentions`. A mention belongs to its
  start line. `model.mentions_at(line)` finds overlaps across unit boundaries
  without duplicating the stored mention.
- **One entry per token.** Each `TokenAnalysis` holds the existing typed
  `form` and `edge` and an optional `pronoun` case row. Replace immutable
  row values with `dataclasses.replace`, use `attach` for an edge, or use
  `set_case` to set the full case string. Passing `None` removes the case
  row in memory. A fused form still occupies a single coordinate.
- **Accepted and derived values stay separate.** `unit.derive()` passes
  the current dependency, morphology and case data to the existing
  skeleton rules. Stage 2 found valid differences in subject selection,
  empty predicates and argument coordinates. Replacing the accepted
  predicates during import or preview would lose those choices.
- **Source remains read-only.** `model.source` exposes the original
  `api.Canto`. During an editing session, queries on this object show the
  accepted snapshot while the working model carries pending changes.
  Tokenization, text, quotes and the proper-noun seed remain separate
  from the accepted token file.

## Lossless adapters

The [offline TSV importer](tsv.py) supplies typed values for comparison. Import retains the original row
order, entity checkpoint lines and widths of short morphology rows. Of the
101,601 morphology rows at the reference revision, 38 omit trailing empty
columns. A short row keeps its width until an edit supplies a value in an
omitted column. The adapter then writes the complete row.

The export reconstructs each file from the model with the existing column
names and UTF-8 line endings. It emits empty-line sentinels for NP and
skeleton data and preserves entity checkpoints. It never sorts argument
rows or substitutes derived IDs for stored coordinates. This avoids changes
to file hashes from harmless-looking formatting or ordering changes.

Import compares a full serialization with the original bytes before returning
the model. This extra pass catches unsupported layouts and data loss that a
permissive reader might otherwise hide. Unsupported input fails explicitly.
The adapter cannot create a new corpus from partial files.

## Compatibility gate

Run `uv run pytest -q tests/test_analysis.py`. The all-canto test serializes
all six views for 100 cantos (600 files), compares the bytes directly and
writes the results under pytest's temporary directory. It then imports that explicit directory and compares the public morphology,
case, dependency, nested NP, skeleton, entity, phrase and bracket views and
the view hashes with the original checkout. Source and quotes remain
at their original paths.

Focused tests cover shared cross-line edits, case removal and restoration,
the distinction between a derived subject and a stored subject, short
morphology rows, invalid cell separators, overlapping entity mentions and
rejection of lossy input.

## Boundary with Stage 4

[Stage 4](INCREMENTAL_UPDATES.md) supplies the review and save session around this model.

The model permits intermediate states, including incomplete grammatical
edits. Serialization checks structural alignment and TSV cell boundaries.
It does not resolve conflicts, validate every linguistic constraint, update
dependent annotations automatically or write into the working tree.
Stage 4 compares the effects of edits, validates affected units and
provides recoverable saves of one canto JSONL file.
