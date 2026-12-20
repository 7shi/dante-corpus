# Dante corpus scope and maintenance plan

This repository serves all 100 cantos of Dante's *Divina Commedia* for
translation and literary analysis. It keeps the Italian source and speech
trees in their existing locations. Each canto has one accepted annotation
file at `annotations/<canticle>/NN.jsonl`. The [architecture](ARCHITECTURE.md)
describes the data flow and the [record contract](redesign/TOKEN_STORAGE.md)
defines token ownership.

## What the corpus provides

- The normalized [text](src/README.md), [speech trees](quotes/README.md)
  and deterministic token positions establish a shared reference system.
- A token records its lemma, part of speech, inflection, ordered pronoun
  cases and dependency edge. Features on a fused verb describe the host.
  Dependencies can cross verse boundaries.
- Nominal heads own spans within a verse. A predicate owns its arguments,
  including reviewed subject choices. A mention starts on the token that
  stores its end address, type, category and canonical name. Mentions can
  span multiple verses.
- The [API and CLI](dante_corpus/README.md) read these decisions together.
  They derive phrase brackets, span nesting and proposition attributes
  such as voice, polarity and clause links on demand. Queries run offline.

The six view names remain useful for queries, validation, differences and
hashes. All edits belong to the same canto. See the
[annotation conventions](docs/rules/ANNOTATION.md) and the predicate
rules in [English](docs/rules/RULES.md) and [Japanese](docs/rules/RULES-ja.md).

## Maintaining a reading

1. Locate the passage by canticle, canto, verse and token. Read the whole
   dependency unit and check any mentions crossing its boundaries.
2. Compare the reading with [worked examples](docs/pitfalls/README.md).
   Open an [EditSession](redesign/INCREMENTAL_UPDATES.md) and change the
   related decisions together. Inspect regenerated proposals, protected
   choices and violations in the preview.
3. Save the reviewed plan. Inspect the JSONL diff and run
   `uv run dante-corpus check inferno -c 1` for an Inferno 1 edit.
   Substitute the affected canto for other changes.
4. Document new conventions and add regression tests for the affected
   views. Keep evidence about individual interpretations in the
   [review history](docs/history/README.md). Refresh both rule catalogs
   after changing rule counts or examples. Rebuild the entity catalog
   after changing mentions.
5. Run `make check` and `uv run pytest -q` from the repository root.
   Follow the [verification guide](docs/VERIFICATION.md) for published
   examples and rule counts. A passing check establishes consistency.
   Correctness still requires reading the passage.

## Construction and review

Use the [construction workflow](redesign/WORKFLOW.md) for fresh drafts.
Pre-annotation supplies candidates. Keep drafts and review findings apart
from accepted annotations until a reviewer resolves the decisions.
Use the [harness](HARNESS.md) for new model calls and the
[review guide](KNOWLEDGE.md) for context selection. Migration experiments
and measured baselines are indexed in the [architecture guide](ARCHITECTURE.md#implementation-history).

## Further work

- Check disagreements reported by readers against the source. A report
  should include an address, the observed reading and the proposed
  interpretation. Compare similar constructions before changing a rule.
- Revisit the finite remnant in Purgatorio 10:60 and check overlapping
  gaps with the [bracket census](tools/dep/bracket_census.py). The
  [dependency history](docs/history/dep/CORRECTIONS.md) records earlier
  decisions about coordination and discontinuous constituents.
- Keep experiments on transfer separate from Dante's accepted text.
  The [Petrarch benchmark](redesign/petrarch/BENCHMARK.md) describes the
  remaining independent timing study.

## Consumer responsibilities

Translation choices, discourse-wide coreference, semantic graphs,
thematic roles, allegorical interpretation and theological commentary
belong to downstream projects. Consumers can use the stable token
coordinates and view hashes to identify the readings they evaluated.
