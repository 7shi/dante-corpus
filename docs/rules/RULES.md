# Predicate and argument rules for the Divine Comedy

> 100 cantos, 3477 units, validation violations=0. 29 registered, 29 enabled, 28 observed, 1 enabled without recorded hits.

---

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

---

## Architecture & Rule Hierarchy

```mermaid
flowchart TD
    ROOT["Predicate and Argument Rules"]
    ROOT --> P1["Part 1: Canonical Derivation (D1-D16)"]
    ROOT --> P2["Part 2: Subject Resolution & Normalization (S1-S4, N1-N4)"]
    ROOT --> P3["Part 3: Structural Integrity Gates (V1-V5)"]
    P1 --> B11["1.1 Predicate & Copula Unification: D1, D2, D3, D4, D5, D6"]
    P1 --> B12["1.2 Core, Oblique & Clitic Arguments: D7, D8, D9, D10, D11, D12"]
    P1 --> B13["1.3 Subject Inheritance, Pro-Drop & Gapping: D13, D14, D15, D16"]
    P2 --> B21["2.1 Subject Authority & Control: S1, S2, S3, S4"]
    P2 --> B22["2.2 Span & Preposition Normalization: N1, N2, N3, N4"]
    P3 --> B31["3.1 Coordinate, Admissibility & Dual-Role Gates: V1, V2, V3, V4, V5"]
```

---

## Part 1: Canonical Skeleton Schema & Derivation

Compute predicates and arguments from the dependency tree, morphology and pronoun slots.

### 1.1 Predicate Identification & Copular Unification

Apply D3, D5 and D4 before committing to a clause head. D6 runs on both sides of D2.

#### Rule `D1`: `clause_head_predicate`

- **Category**: `derivation` | **Corpus Firing Count**: **14,500** occurrences | **Change in Violations When Disabled**: 2,283 violations
- **Formal Condition**: `deprel in {root, ccomp, xcomp, csubj, csubj:pass, advcl, acl, acl:relcl, parataxis}`
- **Specification**: Admit a clause head after D5 and D4. Use its promoted copulas when D3 supplies them.
- **Recorded examples**:
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:3 `ché la diritta via era smarrita.`  
  Token `3.6` **`smarrita`** (lemma=`smarrire`, pos=`verb`, deprel=`advcl`) — Served tuple: `3.6 smarrita(subj=[la diritta via] (3.4))`

#### Rule `D2`: `verb_with_argument_predicate`

- **Category**: `derivation` | **Corpus Firing Count**: **12** occurrences | **Change in Violations When Disabled**: 12 violations
- **Formal Condition**: `is_verb_pos(pos) and deprel not in {aux, aux:pass, cop} and has child in ARG_DEPRELS`
- **Specification**: After the first coordination pass, add any remaining verb with an argument child unless its relation is auxiliary or copular.
- **Recorded examples**:
  - *Inferno* 5:137 `Galeotto fu 'l libro e chi lo scrisse:`  
  Token `137.8` **`scrisse`** (lemma=`scrivere`, pos=`verb`, deprel=`conj`) — Served tuple: `137.8 scrisse(subj=[chi lo scrisse] (137.6), obj=lo (137.7))`
  - *Purgatorio* 5:39 `né, sol calando, nuvole d'agosto,`  
  Token `39.3` **`calando`** (lemma=`calare`, pos=`verb`, deprel=`orphan`) — Served tuple: `39.3 calando(subj=[sol] (39.2))`

#### Rule `D3`: `copular_verb_promotion`

- **Category**: `derivation` | **Corpus Firing Count**: **1,473** occurrences | **Change in Violations When Disabled**: 3,485 violations
- **Formal Condition**: `not is_verb_pos(head) and child.deprel == 'cop' and is_verb_pos(child) -> pred=child, attr=head`
- **Specification**: Promote each verbal copula of a nonverbal host and cite the host as attr. Redirect clausal links to the last copula. Its own subject takes precedence over the host’s subject.
- **Recorded examples**:
  - *Inferno* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.6` **`era`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — Served tuple: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`
  - *Inferno* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.7` **`è`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — Served tuple: `4.7 è(subj=dir (4.4), attr=[cosa dura] (4.8))`

#### Rule `D4`: `secondary_xcomp_filter`

- **Category**: `derivation` | **Corpus Firing Count**: **509** occurrences | **Change in Violations When Disabled**: 511 violations
- **Formal Condition**: `xcomp + no verbal tag + no child in ARG_DEPRELS or _AUX_DEPRELS -> skip D1`
- **Specification**: Skip clause-head promotion for a nonverbal or untagged xcomp without argument or auxiliary children. D7 assigns the final role after copula redirection.
- **Recorded examples**:
  - *Inferno* 1:51 `e molte genti fé già viver grame,`  
  Token `51.7` **`grame`** (lemma=`grame`, pos=`adjective`, deprel=`xcomp`) — Served tuple: `51.6 viver(attr=grame (51.7))`
  - *Inferno* 1:58 `tal mi fece la bestia sanza pace,`  
  Token `58.1` **`tal`** (lemma=`tale`, pos=`adjective`, deprel=`xcomp`) — Served tuple: `58.3 fece(subj=[la bestia sanza pace] (58.5), obj=mi (58.2), attr=[tal] (58.1))`

#### Rule `D5`: `connective_and_orphan_filter`

- **Category**: `derivation` | **Corpus Firing Count**: **11** occurrences | **Change in Violations When Disabled**: 1 violations
- **Formal Condition**: `(pos == conjunction without args) or (non-verb head of 'orphan' child)`
- **Specification**: Skip conjunctions without argument children and nonverbal or untagged heads of orphan dependents in the clause-head pass.
- **Recorded examples**:
  - *Inferno* 19:114 `se non ch'elli uno, e voi ne orate cento?`  
  Token `114.4` **`elli`** (lemma=`egli`, pos=`pronoun`, deprel=`advcl`, case=`nominative`) — Served tuple: `114.9 orate(subj=[elli] (114.4), subj=[voi] (114.7), obj=[uno] (114.5), obj=[cento] (114.10), obl=ne (114.8))`
  - *Inferno* 23:18 `che 'l cane a quella lievre ch'elli acceffa’.`  
  Token `18.3` **`cane`** (lemma=`cane`, pos=`noun`, deprel=`advcl`)

#### Rule `D6`: `coordinate_predicate_promotion`

- **Category**: `derivation` | **Corpus Firing Count**: **2,995** occurrences | **Change in Violations When Disabled**: 415 violations
- **Formal Condition**: `deprel == 'conj' resolving to predicate and (is_verb_pos or has arg/aux child)`
- **Specification**: Follow the coordination chain to a predicate, copular host or clause head. Exclude conjunctions and gapped conjuncts. Nonverbs need an argument or auxiliary child. The second pass admits only person-marked verbs.
- **Recorded examples**:
  - *Inferno* 1:9 `dirò de l'altre cose ch'i' v'ho scorte.`  
  Token `9.1` **`dirò`** (lemma=`dire`, pos=`verb`, deprel=`conj`) — Served tuple: `9.1 dirò(subj=∅, obl:di=[l'altre cose ch'i' v'ho scorte] (9.5))`
  - *Inferno* 1:16 `guardai in alto e vidi le sue spalle`  
  Token `16.5` **`vidi`** (lemma=`vedere`, pos=`verb`, deprel=`conj`) — Served tuple: `16.5 vidi(subj=∅, obj=[le sue spalle] (16.8))`

### 1.2 Core, Oblique & Clitic Argument Derivation

Resolve the target coordinate before assigning a role. Check both free and fused clitics.

#### Rule `D7`: `core_and_clausal_arguments`

- **Category**: `derivation` | **Corpus Firing Count**: **19,797** occurrences | **Change in Violations When Disabled**: 11,804 violations
- **Formal Condition**: `xcomp -> xcomp if predicate else attr, ccomp -> ccomp if predicate else obj`
- **Specification**: Map nominal and clausal subjects to subj, including passive variants. Preserve obj and iobj subject to D12. Read legacy attr directly. Redirect clausal targets via D3 before testing membership in the predicate set.
- **Recorded examples**:
  - *Inferno* 1:3 `ché la diritta via era smarrita.`  
  Token `3.4` **`via`** (lemma=`via`, pos=`noun`, deprel=`nsubj:pass`) — Served tuple: `3.6 smarrita(subj=[la diritta via] (3.4))`
  - *Inferno* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.6` **`era`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — Served tuple: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`

#### Rule `D8`: `prepositional_oblique_qualification`

- **Category**: `derivation` | **Corpus Firing Count**: **9,226** occurrences | **Change in Violations When Disabled**: 9,227 violations
- **Formal Condition**: `deprel in {obl, obl:agent} -> obl:<prep_lemma> (via case child) or bare obl`
- **Specification**: Use the first case child by token index. Take the first lemma component before + and normalize it. Use plain obl when no lemma is available.
- **Recorded examples**:
  - *Inferno* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### Rule `D9`: `auxiliary_stranded_arguments`

- **Category**: `derivation` | **Corpus Firing Count**: **2** occurrences | **Change in Violations When Disabled**: 2 violations
- **Formal Condition**: `non-subj ARG_DEPRELS attached to aux/cop child (or inverted non-verb cop child)`
- **Specification**: For a predicate outside the promoted copula path, recover non-subject argument relations absent from its direct children. An inverted nonverbal cop child supplies attr.
- **Recorded examples**:
  - *Inferno* 16:105 `sì che 'n poc' ora avria l'orecchia offesa.`  
  Token `105.4` **`poc'`** (lemma=`poco`, pos=`noun`, deprel=`obl`) — Served tuple: `105.9 offesa(subj=∅, obj=[l'orecchia offesa] (105.8), obl:in=[poc'] (105.4))`
  - *Purgatorio* 16:15 `pur: «Guarda che da me tu non sia mozzo».`  
  Token `15.5` **`me`** (lemma=`me`, pos=`pronoun`, deprel=`obl`, case=`ablative`) — Served tuple: `15.9 mozzo(subj=[tu] (15.6), obl:da=[me] (15.5))`

#### Rule `D10`: `fused_enclitic_arguments`

- **Category**: `derivation` | **Corpus Firing Count**: **402** occurrences | **Change in Violations When Disabled**: 403 violations
- **Formal Condition**: `verb+pronoun with case in {accusative->obj, dative->iobj, ablative/locative->obl}`
- **Specification**: Read participant slots on a verb fused with pronouns. Cite the verb itself or the attached auxiliary carrying the pronouns. Skip auxiliaries promoted by D3.
- **Recorded examples**:
  - *Inferno* 1:59 `che, venendomi 'ncontro, a poco a poco`  
  Token `59.2` **`venendomi`** (lemma=`venire+mi`, pos=`verb+pronoun`, deprel=`advcl`, case=`dative`) — Served tuple: `59.2 venendomi(subj=∅, iobj=[+mi] (59.2))`
  - *Inferno* 1:67 `Rispuosemi: «Non omo, omo già fui,`  
  Token `67.1` **`Rispuosemi`** (lemma=`rispondere+mi`, pos=`verb+pronoun`, deprel=`root`, case=`dative`) — Served tuple: `67.1 Rispuosemi(subj=∅, iobj=[+mi] (67.1), ccomp=fui (67.6))`

#### Rule `D11`: `expletive_clitic_participants`

- **Category**: `derivation` | **Corpus Firing Count**: **46** occurrences | **Change in Violations When Disabled**: 46 violations
- **Formal Condition**: `deprel in {expl, expl:pass, expl:impers} with non-reflexive case in {dative->iobj, accusative->obj, ablative/locative->obl}`
- **Specification**: For an expl, expl:pass or expl:impers child, add one argument per recognized participant slot. Reflexive and vocative slots contribute none.
- **Recorded examples**:
  - *Inferno* 3:118 `Così sen vanno su per l'onda bruna,`  
  Token `118.2` **`sen`** (lemma=`si+ne`, pos=`pronoun+pronoun`, deprel=`expl`, case=`reflexive+ablative`) — Served tuple: `118.3 vanno(subj=∅, obl=[+ne] (118.2), obl:per=[l'onda bruna] (118.7))`
  - *Inferno* 8:109 `Così sen va, e quivi m'abbandona`  
  Token `109.2` **`sen`** (lemma=`si+ne`, pos=`pronoun+pronoun`, deprel=`expl`, case=`reflexive+ablative`) — Served tuple: `109.3 va(subj=[lo dolce padre] (110.3), obl=[+ne] (109.2))`

#### Rule `D12`: `case_corroborated_clitic_role`

- **Category**: `derivation` | **Corpus Firing Count**: **0** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `direct object role conflicts with one accusative or dative slot`
- **Specification**: Switch obj to iobj for a single dative slot or iobj to obj for a single accusative slot. Multi-slot tokens bypass this correction.
- No example recorded in this census.

### 1.3 Coordinate Subject Inheritance, Pro-Drop & Gapping

Look for a shared subject before inserting a null one. Pair gapped remnants after constructing the matrix slots.

#### Rule `D13`: `coordinate_subject_inheritance`

- **Category**: `derivation` | **Corpus Firing Count**: **1,110** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `unsubordinated verbal conj takes the overt subj of the nearest earlier conjunct (earlier sibling conj nearest first, then the first conjunct, then outward through nested coordination; cut at a mark-bearing conjunct or, for an asyndetic conj, at a non-verbal donor; none for an impersonal-si conj or an impersonal predicate with a clausal complement)`
- **Specification**: A subjectless verbal conjunct searches earlier siblings before the coordination head. A marked donor stops the search. Exclude marked and impersonal recipients and restrict asyndetic inheritance from nominal donors.
- **Recorded examples**:
  - *Inferno* 1:24 `si volge a l'acqua perigliosa e guata,`  
  Token `24.8` **`guata`** (lemma=`guatare`, pos=`verb`, deprel=`conj`) — Served tuple: `24.8 guata(subj=che (22.4))`
  - *Inferno* 1:34 `e non mi si partia dinanzi al volto,`  
  Token `34.5` **`partia`** (lemma=`partire`, pos=`verb`, deprel=`conj`) — Served tuple: `34.5 partia(subj=[una lonza leggera e presta molto] (32.2), obl=[mi] (34.3), obl:dinanzi=[al volto] (34.8))`

#### Rule `D14`: `finite_pro_drop_subject`

- **Category**: `derivation` | **Corpus Firing Count**: **4,105** occurrences | **Change in Violations When Disabled**: 92 violations
- **Formal Condition**: `finite verb (own person or finite aux/cop) without overt/inherited subj -> subj=(0, 0)`
- **Specification**: If no subject was found, a person feature on the predicate or an auxiliary or copula child of the predicate or host licenses subj at (0, 0).
- **Recorded examples**:
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:7 `Tant' è amara che poco è più morte;`  
  Token `7.2` **`è`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — Served tuple: `7.2 è(subj=∅, attr=amara (7.3))`

#### Rule `D15`: `gapped_conjunct_remnants`

- **Category**: `derivation` | **Corpus Firing Count**: **25** occurrences | **Change in Violations When Disabled**: 34 violations
- **Formal Condition**: `gapped conj + orphan children paired onto matrix argument slots (pro-drop ∅ queued last); a gapped first conjunct fills the slots of its nearest full conj predicate only; a gapped conj of an argument takes that argument's role`
- **Specification**: Coordinate gapped clauses (`conj` governing `orphan` remnants) fill the matrix predicate's argument slots a second time, matching prepositional slots first and placing `∅` behind overt slots. When the gapped clause comes first it heads the coordination, and its remnants fill the slots of the nearest full predicate among its `conj` children, not of later conjuncts or of the predicate it hangs on. When the gapped conjunct hangs on the argument it parallels, it takes that argument's role and only its orphans are paired, never onto the subject. A prepositional remnant with no parallel slot is an oblique of its own; a verbal remnant pairs only with a clausal slot of its own mood (an article makes it nominal); an adverbial remnant fills no slot.
- **Recorded examples**:
  - *Inferno* 11:36 `ruine, incendi e tollette dannose;`  
  Token `36.1` **`ruine`** (lemma=`ruina`, pos=`noun`, deprel=`conj`) — Served tuple: `35.4 danno(subj=[Morte per forza e ferute dogliose] (34.1), subj=[ruine, incendi e tollette dannose] (36.1), obl:in=[prossimo] (35.2), obl:in=[suo avere] (35.8))`
  - *Inferno* 14:26 `e quella men che giacëa al tormento,`  
  Token `26.2` **`quella`** (lemma=`quello`, pos=`pronoun`, deprel=`conj`, case=`nominative`) — Served tuple: `25.5 era(subj=[Quella che giva 'ntorno] (25.1), subj=[quella men che giacëa al tormento] (26.2), attr=molta (25.7))`

#### Rule `D16`: `gapped_remnant_case_claim`

- **Category**: `derivation` | **Corpus Firing Count**: **8** occurrences | **Change in Violations When Disabled**: 4 violations
- **Formal Condition**: `single slot: ablative or locative -> obl, otherwise unique matching subj, obj or iobj`
- **Specification**: Before positional pairing, ignore multi-slot case values. Assign ablative and locative remnants to bare obl. For other values, claim a core slot only if exactly one remaining slot matches.
- **Recorded examples**:
  - *Inferno* 19:114 `se non ch'elli uno, e voi ne orate cento?`  
  Token `114.4` **`elli`** (lemma=`egli`, pos=`pronoun`, deprel=`advcl`, case=`nominative`) — Served tuple: `114.9 orate(subj=[elli] (114.4), subj=[voi] (114.7), obj=[uno] (114.5), obj=[cento] (114.10), obl=ne (114.8))`
  - *Inferno* 25:91 `Elli 'l serpente e quei lui riguardava;`  
  Token `91.1` **`Elli`** (lemma=`elli`, pos=`pronoun`, deprel=`root`, case=`nominative`) — Served tuple: `91.7 riguardava(subj=[Elli] (91.1), subj=[quei] (91.5), obj=['l serpente e quei] (91.3), obj=[lui] (91.6))`

---

## Part 2: Subject Resolution & Cross-Layer Normalization

These rules cover alternatives accepted during comparison and preposition handling during derivation.

### 2.1 Pro-Drop, Control & Participial Subject Resolution

Check the derived subject first. A null coordinate, a missing role and an inherited citation trigger different checks.

#### Rule `S1`: `pro_drop_referent_resolution`

- **Category**: `subject_authority` | **Corpus Firing Count**: **359** occurrences | **Change in Violations When Disabled**: 718 violations
- **Formal Condition**: `derived subj == (0, 0) licensed to resolve to concrete in-unit nominal/pronoun unless subject_agreement == 'disagree'`
- **Specification**: Compare a derived null subject with an omitted, null or concrete subject. A concrete citation must pass the nominal and agreement checks. Unknown agreement alone does not exclude it.
- **Recorded examples**:
  - *Inferno* 1:121 `A le quai poi se tu vorrai salire,`  
  Token `121.8` **`salire`** (lemma=`salire`, pos=`verb`, deprel=`advcl`) — Served tuple: `121.8 salire(subj=[tu] (121.6), obl:a=[le quai] (121.3))`
  - *Inferno* 2:63 `sì nel cammin, che vòlt' è per paura;`  
  Token `63.5` **`vòlt'`** (lemma=`volgere`, pos=`verb`, deprel=`advcl`) — Served tuple: `63.5 vòlt'(subj=[l'amico mio] (61.2), obl:in=[cammin] (63.3), obl:per=[paura] (63.8))`

#### Rule `S2`: `non_finite_control_resolution`

- **Category**: `subject_authority` | **Corpus Firing Count**: **580** occurrences | **Change in Violations When Disabled**: 1,557 violations
- **Formal Condition**: `non-finite xcomp/advcl/ccomp inherits controller from matrix {subj, obj, iobj, obl, +pronoun}`
- **Specification**: When derivation supplies no subject, test a proposed subject against reachable controllers or the null coordinate. An unresolved search leaves the candidate set open. N1 and N2 can license equivalent citations.
- **Recorded examples**:
  - *Inferno* 1:23 `uscito fuor del pelago a la riva,`  
  Token `23.1` **`uscito`** (lemma=`uscire`, pos=`verb`, deprel=`advcl`) — Served tuple: `23.1 uscito(subj=che (22.4), obl:con=[lena affannata] (22.6), obl:di=[pelago] (23.4), obl:a=[la riva] (23.7))`
  - *Inferno* 1:26 `si volse a retro a rimirar lo passo`  
  Token `26.6` **`rimirar`** (lemma=`rimirare`, pos=`verb`, deprel=`xcomp`) — Served tuple: `26.6 rimirar(subj=[l'animo mio] (25.3), obj=[lo passo] (26.8))`

#### Rule `S3`: `adnominal_participle_subject`

- **Category**: `subject_authority` | **Corpus Firing Count**: **150** occurrences | **Change in Violations When Disabled**: 207 violations
- **Formal Condition**: `deprel in {acl, acl:relcl} -> modified head nominal or co-indexed relative pronoun`
- **Specification**: Use the adnominal control search for acl and acl:relcl, looking through a promoted copula to its host. Check a proposed subject against the resulting candidates.
- **Recorded examples**:
  - *Inferno* 1:17 `vestite già de' raggi del pianeta`  
  Token `17.1` **`vestite`** (lemma=`vestire`, pos=`adjective`, deprel=`acl`) — Served tuple: `17.1 vestite(subj=[le sue spalle] (16.8), obl:di=[raggi del pianeta] (17.4))`
  - *Inferno* 2:128 `chinati e chiusi, poi che 'l sol li 'mbianca,`  
  Token `128.1` **`chinati`** (lemma=`chinare`, pos=`adjective`, deprel=`acl`) — Served tuple: `128.1 chinati(subj=[Quali fioretti dal notturno gelo] (127.2), obl=[notturno gelo] (127.5))`

#### Rule `S4`: `coordinate_agreement_override`

- **Category**: `subject_authority` | **Corpus Firing Count**: **234** occurrences | **Change in Violations When Disabled**: 398 violations
- **Formal Condition**: `subject_agreement == 'disagree' or donor_predicate_disagrees -> drop D13 inherited subj`
- **Specification**: On an agreement clash, allow a null or absent subject. Retain the inherited citation if only the donor clashes and the target does not disagree.
- **Recorded examples**:
  - *Inferno* 2:56 `e cominciommi a dir soave e piana,`  
  Token `56.2` **`cominciommi`** (lemma=`cominciare+mi`, pos=`verb+pronoun`, deprel=`conj`, case=`dative`) — Served tuple: `56.2 cominciommi(subj=∅, iobj=[+mi] (56.2), xcomp=dir (56.4))`
  - *Inferno* 2:64 `e temo che non sia già sì smarrito,`  
  Token `64.2` **`temo`** (lemma=`temere`, pos=`verb`, deprel=`conj`) — Served tuple: `64.2 temo(subj=∅, ccomp=smarrito (64.8))`

### 2.2 Cross-Layer Span & Preposition Normalization

N1 and N2 compare citations. N3 counts fixed dependents and N4 normalizes lemma forms.

#### Rule `N1`: `coordination_head_collapse`

- **Category**: `normalization` | **Corpus Firing Count**: **503** occurrences | **Change in Violations When Disabled**: 7 violations
- **Formal Condition**: `walk {conj, appos, flat, compound} within nominal domain to coordination head`
- **Specification**: Citations of coordinate conjuncts, appositions, or multi-token proper names (`flat`) normalize onto the primary coordination head without crossing into clausal verb chains.
- **Recorded examples**:
  - *Inferno* 1:68 `e li parenti miei furon lombardi,`  
  Token `68.6` **`lombardi`** (lemma=`lombardo`, pos=`adjective`, deprel=`conj`) — Served tuple: `68.5 furon(subj=[li parenti miei] (68.3), attr=[lombardi] (68.6))`
  - *Inferno* 1:86 `tu se' solo colui da cu' io tolsi`  
  Token `86.4` **`colui`** (lemma=`colui`, pos=`pronoun`, deprel=`conj`, case=`nominative`) — Served tuple: `86.2 se'(subj=[tu] (86.1), attr=[colui] (86.4))`

#### Rule `N2`: `np_head_equivalence`

- **Category**: `normalization` | **Corpus Firing Count**: **3** occurrences | **Change in Violations When Disabled**: 3 violations
- **Formal Condition**: `both citations in [start, end] and one equals NPSpan.head`
- **Specification**: Compare two distinct token citations inside a single nominal span on the same line. One citation must be the head of that span.
- **Recorded examples**:
  - *Purgatorio* 30:25 `e la faccia del sol nascere ombrata,`  
  Token `25.5` **`sol`** (lemma=`sole`, pos=`noun`, deprel=`nmod`) — Served tuple: `25.6 nascere(subj=[sol nascere] (25.5))`
  - *Purgatorio* 31:131 `ne li atti, l'altre tre si fero avanti,`  
  Token `131.6` **`tre`** (lemma=`tre`, pos=`numeral`, deprel=`nummod`) — Served tuple: `132.1 danzando(subj=[l'altre tre] (131.6), obl:a=[loro angelico caribo] (132.5))`

#### Rule `N3`: `multiword_preposition_stack`

- **Category**: `normalization` | **Corpus Firing Count**: **158** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `first case marker has a fixed child -> record event only`
- **Specification**: Record a fixed child of the selected case marker. D8 still uses the marker lemma when this counter is disabled.
- **Recorded examples**:
  - *Inferno* 4:7 `Vero è che 'n su la proda mi trovai`  
  Token `7.4` **`'n`** (lemma=`in`, pos=`preposition`, deprel=`case`)
  - *Inferno* 8:82 `Io vidi più di mille in su le porte`  
  Token `82.6` **`in`** (lemma=`in`, pos=`preposition`, deprel=`case`)

#### Rule `N4`: `preposition_lemma_canonicalization`

- **Category**: `normalization` | **Corpus Firing Count**: **1,409** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `articulated/archaic prepositions (nel->in, pel->per, sanza->senza, fra->tra, inver'->verso)`
- **Specification**: Normalize preposition variants using the lemma table. Count changed spellings and compound lemmas. D8 splits off the first component independently.
- **Recorded examples**:
  - *Inferno* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.1` **`Nel`** (lemma=`in+il`, pos=`preposition+article`, deprel=`case`)
  - *Inferno* 1:6 `che nel pensier rinova la paura!`  
  Token `6.2` **`nel`** (lemma=`in+il`, pos=`preposition+article`, deprel=`case`)

---

## Part 3: Structural Integrity & Admissibility Gates

Validate accepted rows and their references within the same parse unit.

### 3.1 Coordinate, Slot & Dual-Role Invariants

Check structural integrity before interpreting a difference from the derived rows.

#### Rule `V1`: `token_and_clausal_integrity`

- **Category**: `integrity` | **Corpus Firing Count**: **17,628** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `in-unit bounds & word match; (0,0) only for subj/empty; arg==pred only for verb+pronoun; ccomp/xcomp in preds`
- **Specification**: Check sentinel placement, predicate spelling, duplicate rows, self-reference and argument bounds. Require xcomp and ccomp targets to be predicates. Role vocabulary is checked separately.
- **Recorded examples**:
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:3 `ché la diritta via era smarrita.`  
  Token `3.6` **`smarrita`** (lemma=`smarrire`, pos=`verb`, deprel=`advcl`) — Served tuple: `3.6 smarrita(subj=[la diritta via] (3.4))`

#### Rule `V2`: `nominal_and_adverbial_admissibility`

- **Category**: `membership` | **Corpus Firing Count**: **28,206** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `arg in NP_heads | pronouns | predicates | adverbial_obl | ARG_DEPRELS`
- **Specification**: Check non-null subject, object and oblique citations against nominal heads, pronouns, predicates and dependency arguments. Allow supported adverbs, fused forms, auxiliary and coordination links and eligible marker slots. Skip attr and clausal complements.
- **Recorded examples**:
  - *Inferno* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### Rule `V3`: `single_role_per_argument_gate`

- **Category**: `dual_role` | **Corpus Firing Count**: **32,959** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `|roles(pred, arg)| <= 1 unless licensed by V4 multi-slot fused clitic`
- **Specification**: Artifact self-consistency gate forbidding a single argument token from filling two distinct roles of the same predicate unless licensed by `V4`.
- **Recorded examples**:
  - *Inferno* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### Rule `V4`: `multi_slot_fused_clitic_license`

- **Category**: `dual_role` | **Corpus Firing Count**: **3** occurrences | **Change in Violations When Disabled**: 3 violations
- **Formal Condition**: `multiple pronoun components + compatible role pair and slot evidence when available`
- **Specification**: Require at least two pronoun components. Check distinct supporting slots when case data exists. Without a case entry, allow obj paired with iobj or obl:a.
- **Recorded examples**:
  - *Inferno* 16:111 `porsila a lui aggroppata e ravvolta.`  
  Token `111.1` **`porsila`** (lemma=`porre+si+la`, pos=`verb+pronoun+pronoun`, deprel=`root`, case=`dative+accusative`) — Served tuple: `111.1 porsila(subj=∅, obj=[+la] (111.1), obj=aggroppata (111.4), iobj=[+si] (111.1), obl:a=[lui] (111.3))`
  - *Paradiso* 5:41 `e fermalvi entro; ché non fa scïenza,`  
  Token `41.2` **`fermalvi`** (lemma=`fermare+lo+vi`, pos=`verb+pronoun+pronoun`, deprel=`conj`, case=`accusative+locative`) — Served tuple: `41.2 fermalvi(subj=∅, obj=[+lo] (41.2), obl=[+vi] (41.2))`

#### Rule `V5`: `reflexive_clitic_subject_gate`

- **Category**: `membership` | **Corpus Firing Count**: **11,766** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `overt subject + expl prefix + (missing case table or reflexive prefix) -> violation`
- **Specification**: Reject a subject on an expl-prefixed dependency with a reflexive case prefix. Without a case table, reject all expl-prefixed subject citations.
- **Recorded examples**:
  - *Inferno* 1:3 `ché la diritta via era smarrita.`  
  Token `3.4` **`via`** (lemma=`via`, pos=`noun`, deprel=`nsubj:pass`) — Served tuple: `3.6 smarrita(subj=[la diritta via] (3.4))`
  - *Inferno* 1:5 `esta selva selvaggia e aspra e forte`  
  Token `5.2` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`nsubj`) — Served tuple: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`

---

## Master Rule Index

| ID | Name | Category | Section | Firing Count | Change in Violations When Disabled | Verified Sample | Summary |
| :--- | :--- | :--- | :---: | ---: | ---: | :--- | :--- |
| `D1` | `clause_head_predicate` | `derivation` | 1.1 | 14,500 | 2,283 | `inferno 1:2.2` | Admit a clause head after D5 and D4. Use its promoted copulas when D3 supplies them. |
| `D2` | `verb_with_argument_predicate` | `derivation` | 1.1 | 12 | 12 | `inferno 5:137.8` | After the first coordination pass, add any remaining verb with an argument child unless its relation is auxiliary or copular. |
| `D3` | `copular_verb_promotion` | `derivation` | 1.1 | 1,473 | 3,485 | `inferno 1:4.6` | Promote each verbal copula of a nonverbal host and cite the host as attr. Redirect clausal links to the last copula. Its own subject takes precedence over the host’s subject. |
| `D4` | `secondary_xcomp_filter` | `derivation` | 1.1 | 509 | 511 | `inferno 1:51.7` | Skip clause-head promotion for a nonverbal or untagged xcomp without argument or auxiliary children. D7 assigns the final role after copula redirection. |
| `D5` | `connective_and_orphan_filter` | `derivation` | 1.1 | 11 | 1 | `inferno 19:114.4` | Skip conjunctions without argument children and nonverbal or untagged heads of orphan dependents in the clause-head pass. |
| `D6` | `coordinate_predicate_promotion` | `derivation` | 1.1 | 2,995 | 415 | `inferno 1:9.1` | Follow the coordination chain to a predicate, copular host or clause head. Exclude conjunctions and gapped conjuncts. Nonverbs need an argument or auxiliary child. The second pass admits only person-marked verbs. |
| `D7` | `core_and_clausal_arguments` | `derivation` | 1.2 | 19,797 | 11,804 | `inferno 1:3.4` | Map nominal and clausal subjects to subj, including passive variants. Preserve obj and iobj subject to D12. Read legacy attr directly. Redirect clausal targets via D3 before testing membership in the predicate set. |
| `D8` | `prepositional_oblique_qualification` | `derivation` | 1.2 | 9,226 | 9,227 | `inferno 1:1.2` | Use the first case child by token index. Take the first lemma component before + and normalize it. Use plain obl when no lemma is available. |
| `D9` | `auxiliary_stranded_arguments` | `derivation` | 1.2 | 2 | 2 | `inferno 16:105.4` | For a predicate outside the promoted copula path, recover non-subject argument relations absent from its direct children. An inverted nonverbal cop child supplies attr. |
| `D10` | `fused_enclitic_arguments` | `derivation` | 1.2 | 402 | 403 | `inferno 1:59.2` | Read participant slots on a verb fused with pronouns. Cite the verb itself or the attached auxiliary carrying the pronouns. Skip auxiliaries promoted by D3. |
| `D11` | `expletive_clitic_participants` | `derivation` | 1.2 | 46 | 46 | `inferno 3:118.2` | For an expl, expl:pass or expl:impers child, add one argument per recognized participant slot. Reflexive and vocative slots contribute none. |
| `D12` | `case_corroborated_clitic_role` | `derivation` | 1.2 | 0 | 0 | `-` | Switch obj to iobj for a single dative slot or iobj to obj for a single accusative slot. Multi-slot tokens bypass this correction. |
| `D13` | `coordinate_subject_inheritance` | `derivation` | 1.3 | 1,110 | 0 | `inferno 1:24.8` | A subjectless verbal conjunct searches earlier siblings before the coordination head. A marked donor stops the search. Exclude marked and impersonal recipients and restrict asyndetic inheritance from nominal donors. |
| `D14` | `finite_pro_drop_subject` | `derivation` | 1.3 | 4,105 | 92 | `inferno 1:2.2` | If no subject was found, a person feature on the predicate or an auxiliary or copula child of the predicate or host licenses subj at (0, 0). |
| `D15` | `gapped_conjunct_remnants` | `derivation` | 1.3 | 25 | 34 | `inferno 11:36.1` | Coordinate gapped clauses (`conj` governing `orphan` remnants) fill the matrix predicate's argument slots a second time, matching prepositional slots first and placing `∅` behind overt slots. When the gapped clause comes first it heads the coordination, and its remnants fill the slots of the nearest full predicate among its `conj` children, not of later conjuncts or of the predicate it hangs on. When the gapped conjunct hangs on the argument it parallels, it takes that argument's role and only its orphans are paired, never onto the subject. A prepositional remnant with no parallel slot is an oblique of its own; a verbal remnant pairs only with a clausal slot of its own mood (an article makes it nominal); an adverbial remnant fills no slot. |
| `D16` | `gapped_remnant_case_claim` | `derivation` | 1.3 | 8 | 4 | `inferno 19:114.4` | Before positional pairing, ignore multi-slot case values. Assign ablative and locative remnants to bare obl. For other values, claim a core slot only if exactly one remaining slot matches. |
| `S1` | `pro_drop_referent_resolution` | `subject_authority` | 2.1 | 359 | 718 | `inferno 1:121.8` | Compare a derived null subject with an omitted, null or concrete subject. A concrete citation must pass the nominal and agreement checks. Unknown agreement alone does not exclude it. |
| `S2` | `non_finite_control_resolution` | `subject_authority` | 2.1 | 580 | 1,557 | `inferno 1:23.1` | When derivation supplies no subject, test a proposed subject against reachable controllers or the null coordinate. An unresolved search leaves the candidate set open. N1 and N2 can license equivalent citations. |
| `S3` | `adnominal_participle_subject` | `subject_authority` | 2.1 | 150 | 207 | `inferno 1:17.1` | Use the adnominal control search for acl and acl:relcl, looking through a promoted copula to its host. Check a proposed subject against the resulting candidates. |
| `S4` | `coordinate_agreement_override` | `subject_authority` | 2.1 | 234 | 398 | `inferno 2:56.2` | On an agreement clash, allow a null or absent subject. Retain the inherited citation if only the donor clashes and the target does not disagree. |
| `N1` | `coordination_head_collapse` | `normalization` | 2.2 | 503 | 7 | `inferno 1:68.6` | Citations of coordinate conjuncts, appositions, or multi-token proper names (`flat`) normalize onto the primary coordination head without crossing into clausal verb chains. |
| `N2` | `np_head_equivalence` | `normalization` | 2.2 | 3 | 3 | `purgatorio 30:25.5` | Compare two distinct token citations inside a single nominal span on the same line. One citation must be the head of that span. |
| `N3` | `multiword_preposition_stack` | `normalization` | 2.2 | 158 | 0 | `inferno 4:7.4` | Record a fixed child of the selected case marker. D8 still uses the marker lemma when this counter is disabled. |
| `N4` | `preposition_lemma_canonicalization` | `normalization` | 2.2 | 1,409 | 0 | `inferno 1:1.1` | Normalize preposition variants using the lemma table. Count changed spellings and compound lemmas. D8 splits off the first component independently. |
| `V1` | `token_and_clausal_integrity` | `integrity` | 3.1 | 17,628 | 0 | `inferno 1:2.2` | Check sentinel placement, predicate spelling, duplicate rows, self-reference and argument bounds. Require xcomp and ccomp targets to be predicates. Role vocabulary is checked separately. |
| `V2` | `nominal_and_adverbial_admissibility` | `membership` | 3.1 | 28,206 | 0 | `inferno 1:1.2` | Check non-null subject, object and oblique citations against nominal heads, pronouns, predicates and dependency arguments. Allow supported adverbs, fused forms, auxiliary and coordination links and eligible marker slots. Skip attr and clausal complements. |
| `V3` | `single_role_per_argument_gate` | `dual_role` | 3.1 | 32,959 | 0 | `inferno 1:1.2` | Artifact self-consistency gate forbidding a single argument token from filling two distinct roles of the same predicate unless licensed by `V4`. |
| `V4` | `multi_slot_fused_clitic_license` | `dual_role` | 3.1 | 3 | 3 | `inferno 16:111.1` | Require at least two pronoun components. Check distinct supporting slots when case data exists. Without a case entry, allow obj paired with iobj or obl:a. |
| `V5` | `reflexive_clitic_subject_gate` | `membership` | 3.1 | 11,766 | 0 | `inferno 1:3.4` | Reject a subject on an expl-prefixed dependency with a reflexive case prefix. Without a case table, reject all expl-prefixed subject citations. |
