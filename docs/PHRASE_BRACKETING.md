# Phrase bracketing and discontinuity auditing

[Architecture](../ARCHITECTURE.md#phrase-bracketing) ·
[Implementation](../dante_corpus/phrase.py) ·
[CLI and Python reference](../dante_corpus/README.md#phrase-bracketing-phrasepy) ·
[Bracket census](../tools/dep/bracket_census.py) ·
[Tests](../tests/test_phrase.py)

## Overview

Phrase bracketing renders nested syntactic constituents directly from the
accepted dependency graph (`dep`) and morphology (`morph`) at query time.
No bracketed files are stored in `annotations/` and no language model is
called.

The view has two roles:

1. **Readable constituent structure** — group multi-word phrases, verbal
   complexes and subordinate clauses in verse order without flattening
   cross-line syntax or altering spelling and punctuation.
2. **Dependency tree auditing** — because every bracket comes mechanically
   from dependency subtrees, an unexplained split or deeply nested gap
   exposes misattached coordinators, prepositions or modifiers that edge-by-edge
   inspection can miss.

## Constituent rules

`phrases(dep, morph)` walks each dependency tree (`head_line == 0`) in a
canto. Every constituent owns a non-empty token set (`tokens`) and one or
more contiguous runs (`pieces`) in verse and token order.

Whether a dependent receives its own brackets depends on its relation
(`deprel`) and on whether its governor acts as a **clause head**:

- **Clause heads** — any token whose morphology POS starts with `verb`,
  any token in a clausal relation (`root`, `advcl`, `ccomp`, `xcomp`,
  `csubj`, `acl`, `acl:relcl`, `parataxis`), or any non-auxiliary head
  governing a clause-marking dependent (`nsubj`, `nsubj:pass`, `csubj`,
  `obj`, `iobj`, `expl`, `obl`, `obl:agent`, `xcomp`, `ccomp`, `advcl`,
  `aux`, `aux:pass`, `cop`, `expl:pass`).
  - The clause head together with its direct `aux`, `aux:pass`, `cop` and
    `expl:pass` dependents forms one **`verbal`** constituent, such as
    `(era smarrita)`.
  - Every other dependent of a clause head forms a **`dependent`**
    constituent covering its entire subtree, even when it is a single
    token such as `(mi)` or `(ritrovai)`, except bare function words.
- **Nominal and other non-clause heads** — single-word leaf modifiers
  (`amod`, `nummod`, `advmod` with no dependents of their own) stay
  unbracketed inside the enclosing phrase, as in `(per una selva oscura)`.
  Complex modifiers (such as coordinated adjectives `(le bianche (e le vermiglie))`),
  prepositional modifiers (`nmod`), relative clauses (`acl:relcl`),
  conjuncts (`conj`) and appositives (`appos`) receive nested brackets.
- **Function words** — tokens in `case`, `det`, `det:poss`, `mark`, `cc`,
  `fixed`, `flat` and `compound` never open a bracket of their own; they
  belong to the constituent of their syntactic head (and recursively pass
  any children into the enclosing walk).
- **Sentence root and source punctuation** — the root's full subtree (the
  entire dependency unit) is left unbracketed so verses are not wrapped
  in an outer pair of unit-wide parentheses. When a single-word clause's
  subtree and `verbal` group coincide, only one constituent is emitted.
  Original parentheses in the edition (*Purgatorio* 14:108, 16:144 and
  32:14–15) are rendered as `[` and `]` so `(` and `)` always denote
  syntactic brackets.

For *Inferno* 1:1–3, these rules yield:

```text
1: (Nel mezzo (del cammin (di nostra vita)))
2: (mi) (ritrovai) (per una selva oscura),
3: (ché (la diritta via) (era smarrita)).
```

## Discontinuous constituents and local labels

Poetic word order (hyperbaton), postposed subjects, parentheticals and
mid-speech reporting clauses frequently interleave two dependency
subtrees. Whenever another token interrupts a constituent's ordered
tokens, `Phrase.pieces` records multiple `(start, end)` runs and
`Phrase.discontinuous` becomes `True`.

In `bracket()`, a piece that will continue later closes with ` {n})` and
its next piece opens with `({n} `, functioning like an assembler local
label:

```text
13: Ma (poi) (ch'(i') (fui {0}) (al piè (d'un colle)) ({0} giunto),
```

Here `(fui ... giunto)` is one `verbal` constituent interrupted by the
oblique phrase `(al piè (d'un colle))`.

### Label allocation and bracket ordering

- **Smallest free label** — labels are allocated sequentially across the
  whole canto. Closing a non-final piece claims the smallest non-negative
  integer `0, 1, 2, ...` not currently held by another open gap. Opening
  the continuation immediately releases that integer for reuse.
- **Boundary tie-breaking** — when several pieces open at the same token,
  outer brackets open first (ordered by farthest piece end, then largest
  constituent token count, then piece index). At a shared closing token,
  inner brackets close first (ordered by nearest piece start, then
  smallest constituent token count, then piece index). Every matched
  `(...)` pair and `{n}` chain therefore reconstructs the exact token set
  of its `Phrase` without crossing brackets.
- **Sequential reuse vs. overlapping gaps** — a single constituent split
  into several pieces reuses `{0}` whenever no other gap is open at the
  same time, as in *Purgatorio* 21:46–47 where each repeated `(non)`
  modifies `cade` across the five-member coordinated subject:

```text
46: Per che (non) (pioggia {0}), (non) ({0} (grando) {0}), (non) ({0} (neve) {0}),
47: (non) ({0} (rugiada) {0}), (non) ({0} (brina)) (più) (sù) (cade)
```

- **Concentric splits around an outer interruption** — labels rise past
  `{0}` only while distinct gaps overlap. When a token inside a deeply
  nested phrase attaches to a much higher head (such as a sentence-level
  vocative, an appositive to an earlier noun, or a narrator's reporting
  verb inside quoted speech), none of the enclosing subtrees owns that
  interruption. All of them must close before it and reopen immediately
  after it, as in *Paradiso* 6:49–51 where the vocative `(Po)` attaches
  to the root `atterrò` on line 49 across four nested constituents:

```text
49: (Esso) (atterrò) (l'orgoglio (de li Aràbi
50: ((che) (di retro (ad Anibale)) (passaro)
51: (l'alpestre rocce {0}) {1}) {2}) {3}), (Po), ({3} ({2} ({1} ({0} ((di che) (tu) (labi)))))).
```

Across all 100 cantos (14,233 verses, 74,259 constituents, 2,302
discontinuous constituents), `{0}` accounts for over 90% of continuation
boundaries (`{0}`: 2,119; `{1}`: 202; `{2}`: 24; `{3}`: 2; `{4}`: 1; no
line reaches `{5}`).

## CLI and Python API

Query a canto or verse range from the command line:

```bash
uv run dante-corpus text phrase inferno 1:1-3
uv run dante-corpus text phrase inferno 1:13-20 --format json
```

- `--format text` (default) prints `<line>: <bracketed>` for each
  requested verse. Because brackets and `{n}` labels are computed across
  the full canto, slicing a narrow verse range can show brackets or
  continuation labels that open on an earlier verse or close on a later
  one; expand the range to the full dependency unit (in Python,
  `c.bracketed(start, end)` does this) to see every
  matching delimiter.
- `--format json` returns `{"lines": [{"no": ..., "bracketed": ...}], "phrases": [...]}`
  containing serialized `Phrase` records (`kind`, `deprel`, `head`,
  `tokens`, `pieces`) for every constituent touching the requested lines.

From Python, access both views on an open `Canto` snapshot:

```python
from dante_corpus import canto

c = canto("inferno", 1)
print(c.bracketed()[1])
for ph in c.phrases():
    if ph.discontinuous and ph.head[0] == 13:
        print(ph.kind, ph.deprel, ph.head, ph.pieces)
```

## Auditing dependencies with phrase brackets

Because `phrase.py` adds no heuristics to hide awkward trees, suspicious
brackets point directly to dependency attachment errors. Run the corpus
census from the repository root:

```bash
uv run tools/dep/bracket_census.py
uv run tools/dep/bracket_census.py --examples 20
```

`bracket_census.py` classifies splits into four diagnostic buckets (see
[dependency correction history](history/dep/CORRECTIONS.md) patterns
15–21 and [skeleton correction history](history/skel/CORRECTIONS.md)
§4.6):

| Class | Meaning | Typical cause |
| --- | --- | --- |
| `cut-cc` | Coordinator separated from its head by material outside the head's subtree | Coordinator left on the first conjunct or wrong clause |
| `cut-case` | Preposition separated from its head by external material | Preposition attached to the governing verb or wrong nominal |
| `quote-cross` | One constituent spans different quotation contexts | Direct speech governed as `ccomp` of an outside reporting verb |
| `overlapping-gaps` | Verse where two independent gaps are open at once (after discounting outer displacements inherited by an inner constituent) | Genuine hyperbaton or a misattached modifier/argument |

When reviewing a passage with unexpected `{n}` labels:

1. Inspect `dante-corpus text phrase` alongside `dante-corpus text dep`
   for the full dependency unit.
2. Check whether a bare function word (`cc`, `case`, `det`, `mark`) sits
   outside the constituent it introduces. For example, attaching the
   second `né` in *Purgatorio* 30:2 (*che né occaso mai seppe né orto*)
   to the outer verb *affisse* forced three concentric splits around `né`;
   attaching `né` to its conjunct *orto* leaves only the genuine verbal
   interruption `((che) (né occaso {0}) (mai) (seppe) ({0} (né orto)`.
   Likewise, in coordinated pre-nominal modifiers with repeated articles
   or prepositions (*le bianche e le vermiglie guance*, *Purgatorio* 2:7),
   attaching `e` and the repeated determiner to the second modifier keeps
   `((le bianche (e le vermiglie)) guance {0})` continuous.
3. Apply verified dependency fixes through [EditSession](EDITING.md) so
   derived predicate arguments and canto-wide invariants are checked
   before saving, and run `uv run pytest -q tests/test_phrase.py` to
   confirm bracket balance and coordinator invariants across all 100
   cantos.
