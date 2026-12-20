## How to read a predicate

`Canto.skel()` groups accepted arguments by predicate. The integrated
[annotation records](../../annotations) supply the accepted analysis.
[Derivation](../../dante_corpus/skel/derive.py) computes a comparison from
morphology, pronoun case slots and dependencies within one parse unit.
[Validation](../../dante_corpus/skel/validate.py) also consults nominal spans.
Review the whole unit when an argument crosses a verse boundary.

A coordinate `51.7` means verse 51, token 7 in the current canto. Each
argument gives a role and a target coordinate. The roles are `subj`, `obj`,
`iobj`, `attr`, `xcomp`, `ccomp`, `obl` and `obl:<lemma>`. Distinguish three
cases in the row view.

| Representation | Reading |
| --- | --- |
| Predicate token 0 | Line sentinel. No predicate begins on this line. |
| Positive predicate token, empty role | A predicate with no listed arguments. |
| Positive predicate token, `subj` at `(0, 0)` | An implicit subject. No token is cited. |

## From dependencies to predicates

1. Index verbal copulas under nonverbal hosts (D3). Each promoted copula
   takes its host as `attr`. With several copulas, the last in text order
   receives redirected clausal links and shares the host's children.
2. Inspect clause heads (D1). Apply the connective and orphan exclusions
   (D5) and the secondary predicate filter (D4) before admitting a head.
3. Promote eligible conjuncts (D6), add argument-bearing verbs (D2),
   then retry coordination for person-marked verbs. Include remaining
   promoted copulas even outside ordinary clause-head relations.
4. Gather children, including eligible stranded arguments (D9). Map roles
   against the completed predicate set (D7–D8). Check clitic slots
   (D10–D12), subject inheritance and omission (D13–D14), then remnants
   of gapped clauses (D15–D16).

### When does a dependency xcomp become attr?

For D4, an **argument child** has one of the relations `nsubj`, `nsubj:pass`,
`csubj`, `csubj:pass`, `obj`, `iobj`, legacy `attr`, `xcomp`, `ccomp`, `obl`
or `obl:agent`. An **auxiliary child** has `aux`, `aux:pass` or `cop`.
Inspect immediate children. A modifier alone does not qualify.

D4 excludes an `xcomp` from clause-head promotion when its morphology
is missing or nonverbal **and** it has neither kind of child. D7 then
redirects clausal targets through D3 before testing predicate membership.

| Dependency | Target is a predicate | Target is outside the predicate set |
| --- | --- | --- |
| `xcomp` | `xcomp` | `attr` |
| `ccomp` | `ccomp` | `obj` |
| `csubj`, `csubj:pass` | `subj` | `subj` |

- **Inferno 1:51** — *grame* (51.7) lacks a qualifying child.
  *viver* (51.6) takes `attr=51.7`. There is no predicate at 51.7.
- **Inferno 2:33** — *degno* (33.2) has an oblique argument.
  *crede* (33.10) takes `xcomp=33.2` and *degno* takes `obl:a=33.4`.

Keep the dependency `xcomp` in both analyses. The skeleton also uses
`attr` for the host of a promoted copula (D3) and an inverted nonverbal
copula child (D9). Legacy dependency `attr` remains readable.
[Contrast test](../../tests/test_knowledge_inventory.py) checks both accepted
and derived rows.

## Reviewing a difference

Compare predicate coordinates first, then the target and role of each
argument. Check pronoun slots on the predicate and its auxiliaries before
adding an object. For subjects, distinguish the mechanical proposal from
the alternatives licensed by S1–S4. Check span and preposition equivalence
before editing a citation. The [comparison code](../../dante_corpus/skel/rules.py)
normalizes preposition variants. It has no general equivalence between
`attr` and `xcomp`. V1 requires every retained clausal complement to cite
a predicate in the unit.

## Reading the catalog

The [registry](../../dante_corpus/skel/registry.py) supplies the rule IDs and
conditions. The [census](../../tools/skel/census_rules.py) counts events, including checks
on valid rows. The change column measures the difference in validation
violations after disabling one rule. A zero difference can coexist with
changed derivations. Examples show a recorded position and, when available,
an accepted tuple involving it. A position may occur in several tuples.
See the [audit](../SKELETON_AUDIT.md) for interpretation.

Edit this introduction in [predicate_spec.md](predicate_spec.md) and rule
entries in the registry. From the repository root, run
`uv run tools/skel/generate_rules_doc.py --english-only` to refresh this file.
