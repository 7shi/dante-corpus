# Layer 5 Canonical Grammar & Skeleton Specification (`skel/RULES.md`)

**Dante Corpus — Canonical Predicate-Argument Skeleton Specification**

> 100 cantos, 3477 units, validation violations=0. 29 registered, 29 enabled, 28 observed, 1 enabled without recorded hits.

---

## Canonical Output Contract (For Translation & Interpretation Consumers)

Layer 5 (`Canto.skel()` / `dante-corpus text skel`) provides a **single, normalized predicate-argument representation** across all 14,233 lines of the poem:

1. **Closed Role Vocabulary**: `subj`, `obj`, `iobj`, `attr`, `xcomp`, `ccomp`, and `obl:<prep>` (or bare `obl` when preposition-less).
2. **Unified Copular Representation (`D3`, `D4`)**: Every clause with an overt copula verb (`essere`: *è*, *era*, *fui*, *furon*, *sii*, *fosse*) heads its tuple on the **copula verb** (preserving tense, mood, and person) with the predicate nominal/adjective in `attr` (e.g., *omo già fui* -> `fui(subj=∅, attr=[omo])`; *Poeta fui* -> `fui(subj=∅, attr=[Poeta])`). Non-verbal predicates appear **only** in genuinely verbless/elided clauses.
3. **Complete Participant Clitics (`D10`, `D11`)**: Bound enclitic pronouns fused onto verbs (*Rispuosemi* -> `iobj=[+mi]`, *dipartilla* -> `obj`, *faccel* -> `iobj` + `obj`) and non-reflexive `expl` clitics (*sen* -> `obl`) are deterministically present via the `case/` annex, while inherent `reflexive` voice markers (*mi ritrovai*, *si volse*) are uniformly excluded from argument slots.
4. **Complete Clausal Complements (`D7`)**: Every subordinate complement clause (`ccomp`, `xcomp`) points to an active predicate in the same sentence unit (e.g., *Rispuosemi: «... fui»* -> `ccomp=fui`).
5. **Resolved Pro-Drop & Control Subjects (`S1`–`S4`)**: Finite verbs without overt subjects carry `subj=(0, 0)` (`∅`, with person/number recoverable via `skel.pro_drop_features`) or a validated in-unit concrete subject; non-finite predicates inherit validated control or adnominal subjects.

---

## Architecture & Rule Hierarchy

```mermaid
flowchart TD
    ROOT["Layer 5 Canonical Rule Engine"]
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

Deterministic rules constructing the canonical Layer-5 predicate-argument skeleton from Layer 2 (`morph`), the pronoun `case/` annex, and Layer 4 (`dep`).

### 1.1 Predicate Identification & Copular Unification

Designating clause predicates, promoting overt copula verbs (`essere`) to unify copular clauses under `verb + attr`, and suppressing empty secondary/connective tuples.

#### Rule `D1`: `clause_head_predicate`

- **Category**: `derivation` | **Corpus Firing Count**: **14,498** occurrences | **Change in Violations When Disabled**: 2,249 violations
- **Formal Condition**: `deprel in {root, ccomp, xcomp, csubj, csubj:pass, advcl, acl, acl:relcl, parataxis}`
- **Specification**: Clause-head token initiates a predicate tuple unless filtered or redirected to an overt copula verb.
- **Verified Corpus Examples**:
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:3 `ché la diritta via era smarrita.`  
  Token `3.6` **`smarrita`** (lemma=`smarrire`, pos=`verb`, deprel=`advcl`) — Served tuple: `3.6 smarrita(subj=[la diritta via] (3.4))`

#### Rule `D2`: `verb_with_argument_predicate`

- **Category**: `derivation` | **Corpus Firing Count**: **12** occurrences | **Change in Violations When Disabled**: 12 violations
- **Formal Condition**: `is_verb_pos(pos) and deprel not in {aux, aux:pass, cop} and has child in ARG_DEPRELS`
- **Specification**: Non-auxiliary verb outside clause-head deprels that governs at least one core or oblique argument is promoted as a predicate.
- **Verified Corpus Examples**:
  - *Inferno* 5:137 `Galeotto fu 'l libro e chi lo scrisse:`  
  Token `137.8` **`scrisse`** (lemma=`scrivere`, pos=`verb`, deprel=`conj`) — Served tuple: `137.8 scrisse(subj=[chi lo scrisse] (137.6), obj=lo (137.7))`
  - *Purgatorio* 5:39 `né, sol calando, nuvole d'agosto,`  
  Token `39.3` **`calando`** (lemma=`calare`, pos=`verb`, deprel=`orphan`) — Served tuple: `39.3 calando(subj=[sol] (39.2))`

#### Rule `D3`: `copular_verb_promotion`

- **Category**: `derivation` | **Corpus Firing Count**: **1,472** occurrences | **Change in Violations When Disabled**: 3,481 violations
- **Formal Condition**: `not is_verb_pos(head) and child.deprel == 'cop' and is_verb_pos(child) -> pred=child, attr=head`
- **Specification**: When a non-verbal predicate head carries an overt verbal copula (`cop`), the copula verb becomes the canonical predicate and takes the nominal/adjectival head as `attr`.
- **Verified Corpus Examples**:
  - *Inferno* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.6` **`era`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — Served tuple: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`
  - *Inferno* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.7` **`è`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — Served tuple: `4.7 è(subj=dir (4.4), attr=[cosa dura] (4.8))`

#### Rule `D4`: `secondary_xcomp_filter`

- **Category**: `derivation` | **Corpus Firing Count**: **507** occurrences | **Change in Violations When Disabled**: 509 violations
- **Formal Condition**: `deprel == 'xcomp' and not is_verb_pos(pos) and no ARG_DEPRELS / _AUX_DEPRELS children`
- **Specification**: Bare non-verbal `xcomp` complements (`parea fioco`) remain predicative complements of their matrix verb rather than minting redundant empty predicate tuples.
- **Verified Corpus Examples**:
  - *Inferno* 1:51 `e molte genti fé già viver grame,`  
  Token `51.7` **`grame`** (lemma=`grame`, pos=`adjective`, deprel=`xcomp`) — Served tuple: `51.6 viver(attr=grame (51.7))`
  - *Inferno* 1:58 `tal mi fece la bestia sanza pace,`  
  Token `58.1` **`tal`** (lemma=`tale`, pos=`adjective`, deprel=`xcomp`) — Served tuple: `58.3 fece(subj=[la bestia sanza pace] (58.5), obj=mi (58.2), attr=[tal] (58.1))`

#### Rule `D5`: `connective_and_orphan_filter`

- **Category**: `derivation` | **Corpus Firing Count**: **11** occurrences | **Change in Violations When Disabled**: 1 violations
- **Formal Condition**: `(pos == conjunction without args) or (non-verb head of 'orphan' child)`
- **Specification**: Argument-less conjunctions attached in clause-head slots and non-verbal heads of gapped `orphan` clauses are excluded from false predicate promotion.
- **Verified Corpus Examples**:
  - *Inferno* 19:114 `se non ch'elli uno, e voi ne orate cento?`  
  Token `114.4` **`elli`** (lemma=`egli`, pos=`pronoun`, deprel=`advcl`, case=`nominative`) — Served tuple: `114.9 orate(subj=[elli] (114.4), subj=[voi] (114.7), obj=[uno] (114.5), obj=[cento] (114.10), obl=ne (114.8))`
  - *Inferno* 23:18 `che 'l cane a quella lievre ch'elli acceffa’.`  
  Token `18.3` **`cane`** (lemma=`cane`, pos=`noun`, deprel=`advcl`)

#### Rule `D6`: `coordinate_predicate_promotion`

- **Category**: `derivation` | **Corpus Firing Count**: **2,995** occurrences | **Change in Violations When Disabled**: 406 violations
- **Formal Condition**: `deprel == 'conj' resolving to predicate and (is_verb_pos or has arg/aux child)`
- **Specification**: Coordinate `conj` dependents resolving to a clause predicate are promoted when verbal (including pass-2 finite verb conjuncts) or when governing arguments/auxiliaries.
- **Verified Corpus Examples**:
  - *Inferno* 1:9 `dirò de l'altre cose ch'i' v'ho scorte.`  
  Token `9.1` **`dirò`** (lemma=`dire`, pos=`verb`, deprel=`conj`) — Served tuple: `9.1 dirò(subj=∅, obl:di=[l'altre cose ch'i' v'ho scorte] (9.5))`
  - *Inferno* 1:16 `guardai in alto e vidi le sue spalle`  
  Token `16.5` **`vidi`** (lemma=`vedere`, pos=`verb`, deprel=`conj`) — Served tuple: `16.5 vidi(subj=∅, obj=[le sue spalle] (16.8))`

### 1.2 Core, Oblique & Clitic Argument Derivation

Mapping UD core/clausal/oblique dependents onto canonical roles and recovering distinct-participant enclitic (`verb+pronoun`) and `expl` clitic arguments via `case/`.

#### Rule `D7`: `core_and_clausal_arguments`

- **Category**: `derivation` | **Corpus Firing Count**: **20,046** occurrences | **Change in Violations When Disabled**: 12,055 violations
- **Formal Condition**: `nsubj/csubj -> subj; obj -> obj; iobj -> iobj; attr -> attr; xcomp -> xcomp; ccomp -> ccomp`
- **Specification**: Direct UD core and clausal dependents map onto canonical skeleton roles, redirecting clausal targets through `D3` copula promotion.
- **Verified Corpus Examples**:
  - *Inferno* 1:3 `ché la diritta via era smarrita.`  
  Token `3.4` **`via`** (lemma=`via`, pos=`noun`, deprel=`nsubj:pass`) — Served tuple: `3.6 smarrita(subj=[la diritta via] (3.4))`
  - *Inferno* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.6` **`era`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — Served tuple: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`

#### Rule `D8`: `prepositional_oblique_qualification`

- **Category**: `derivation` | **Corpus Firing Count**: **9,214** occurrences | **Change in Violations When Disabled**: 9,215 violations
- **Formal Condition**: `deprel in {obl, obl:agent} -> obl:<prep_lemma> (via case child) or bare obl`
- **Specification**: Oblique dependents (`obl`, `obl:agent`) carry `obl:<prep>` qualified by their governing preposition lemma, or bare `obl` when preposition-less.
- **Verified Corpus Examples**:
  - *Inferno* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### Rule `D9`: `auxiliary_stranded_arguments`

- **Category**: `derivation` | **Corpus Firing Count**: **2** occurrences | **Change in Violations When Disabled**: 2 violations
- **Formal Condition**: `non-subj ARG_DEPRELS attached to aux/cop child (or inverted non-verb cop child)`
- **Specification**: Arguments attached to an auxiliary/copula token in periphrasis (and inverted non-verbal `cop` complements) are collected onto the governing predicate.
- **Verified Corpus Examples**:
  - *Inferno* 16:105 `sì che 'n poc' ora avria l'orecchia offesa.`  
  Token `105.4` **`poc'`** (lemma=`poco`, pos=`noun`, deprel=`obl`) — Served tuple: `105.9 offesa(subj=∅, obj=[l'orecchia offesa] (105.8), obl:in=[poc'] (105.4))`
  - *Purgatorio* 16:15 `pur: «Guarda che da me tu non sia mozzo».`  
  Token `15.5` **`me`** (lemma=`me`, pos=`pronoun`, deprel=`obl`, case=`ablative`) — Served tuple: `15.9 mozzo(subj=[tu] (15.6), obl:da=[me] (15.5))`

#### Rule `D10`: `fused_enclitic_arguments`

- **Category**: `derivation` | **Corpus Firing Count**: **402** occurrences | **Change in Violations When Disabled**: 403 violations
- **Formal Condition**: `verb+pronoun with case in {accusative->obj, dative->iobj, ablative/locative->obl}`
- **Specification**: Distinct-participant enclitic pronouns fused onto a verb (`Rispuosemi`, `dipartilla`, `faccel`) are derived as self-positioned arguments from the `case/` annex, excluding `reflexive` voice markers; one fused onto an `aux`/`aux:pass` (`averlo visto`, `potert' … far`) is an argument of the predicate the auxiliary serves.
- **Verified Corpus Examples**:
  - *Inferno* 1:59 `che, venendomi 'ncontro, a poco a poco`  
  Token `59.2` **`venendomi`** (lemma=`venire+mi`, pos=`verb+pronoun`, deprel=`advcl`, case=`dative`) — Served tuple: `59.2 venendomi(subj=∅, iobj=[+mi] (59.2))`
  - *Inferno* 1:67 `Rispuosemi: «Non omo, omo già fui,`  
  Token `67.1` **`Rispuosemi`** (lemma=`rispondere+mi`, pos=`verb+pronoun`, deprel=`root`, case=`dative`) — Served tuple: `67.1 Rispuosemi(subj=∅, iobj=[+mi] (67.1), ccomp=fui (67.6))`

#### Rule `D11`: `expletive_clitic_participants`

- **Category**: `derivation` | **Corpus Firing Count**: **45** occurrences | **Change in Violations When Disabled**: 45 violations
- **Formal Condition**: `deprel == 'expl' with non-reflexive case in {dative->iobj, accusative->obj, ablative/locative->obl}`
- **Specification**: Separate `expl`-tagged clitics that `case/` identifies as distinct participants (`sen`, ethical dative `mi`, locative `ci`/`vi`) become arguments, while inherent `reflexive` clitics (`mi ritrovai`) are excluded.
- **Verified Corpus Examples**:
  - *Inferno* 3:118 `Così sen vanno su per l'onda bruna,`  
  Token `118.2` **`sen`** (lemma=`si+ne`, pos=`pronoun+pronoun`, deprel=`expl`, case=`reflexive+ablative`) — Served tuple: `118.3 vanno(subj=∅, obl=[+si] (118.2), obl:per=[l'onda bruna] (118.7))`
  - *Inferno* 8:109 `Così sen va, e quivi m'abbandona`  
  Token `109.2` **`sen`** (lemma=`si+ne`, pos=`pronoun+pronoun`, deprel=`expl`, case=`reflexive+ablative`) — Served tuple: `109.3 va(subj=[lo dolce padre] (110.3), obl=[+ne] (109.2))`

#### Rule `D12`: `case_corroborated_clitic_role`

- **Category**: `derivation` | **Corpus Firing Count**: **0** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `pronoun in {obj, iobj} disambiguated by case/ in {accusative->obj, dative->iobj}`
- **Specification**: Single-slot pronoun arguments attached as `obj` or `iobj` take their definitive `obj`/`iobj` role from `case/` when Layer 4's accusative/dative label disagrees.
- **Verified Corpus Examples**:

### 1.3 Coordinate Subject Inheritance, Pro-Drop & Gapping

Propagating shared subjects across finite coordinate verbs, assigning `∅` (`(0, 0)`) to subject-less finite predicates, and projecting gapped `orphan` remnants.

#### Rule `D13`: `coordinate_subject_inheritance`

- **Category**: `derivation` | **Corpus Firing Count**: **1,109** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `unsubordinated verbal conj takes the overt subj of the nearest earlier conjunct (earlier sibling conj nearest first, then the first conjunct, then outward through nested coordination; cut at a mark-bearing conjunct or, for an asyndetic conj, at a non-verbal donor; none for an impersonal-si conj or an impersonal predicate with a clausal complement)`
- **Specification**: An unsubordinated verbal `conj` predicate without its own subject inherits the overt subject of the nearest earlier conjunct: the earlier sibling conjuncts nearest first, then the first conjunct (every conjunct attaches to the first), then outward through a nested coordination; a subordinated (`mark`-bearing) conjunct stops the search. A conjunct with an impersonal `si` (`expl:impers`, or `expl` flagged `impersonal` in Layer 2), or an impersonal predicate (`convenire`, `bisognare`, `occorrere`) with a clausal complement, inherits nothing; a conjunct without its own `cc` stops at a non-verbal donor.
- **Verified Corpus Examples**:
  - *Inferno* 1:24 `si volge a l'acqua perigliosa e guata,`  
  Token `24.8` **`guata`** (lemma=`guatare`, pos=`verb`, deprel=`conj`) — Served tuple: `24.8 guata(subj=che (22.4))`
  - *Inferno* 1:34 `e non mi si partia dinanzi al volto,`  
  Token `34.5` **`partia`** (lemma=`partire`, pos=`verb`, deprel=`conj`) — Served tuple: `34.5 partia(subj=[una lonza leggera e presta molto] (32.2), obl=[mi] (34.3), obl:dinanzi=[al volto] (34.8))`

#### Rule `D14`: `finite_pro_drop_subject`

- **Category**: `derivation` | **Corpus Firing Count**: **4,104** occurrences | **Change in Violations When Disabled**: 93 violations
- **Formal Condition**: `finite verb (own person or finite aux/cop) without overt/inherited subj -> subj=(0, 0)`
- **Specification**: Every finite predicate still lacking an overt or inherited subject receives an explicit pro-drop null subject `subj = (0, 0)` (`∅`).
- **Verified Corpus Examples**:
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:7 `Tant' è amara che poco è più morte;`  
  Token `7.2` **`è`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — Served tuple: `7.2 è(subj=∅, attr=amara (7.3))`

#### Rule `D15`: `gapped_conjunct_remnants`

- **Category**: `derivation` | **Corpus Firing Count**: **26** occurrences | **Change in Violations When Disabled**: 34 violations
- **Formal Condition**: `gapped conj + orphan children paired onto matrix argument slots (pro-drop ∅ queued last); a gapped first conjunct fills the slots of its nearest full conj predicate only; a gapped conj of an argument takes that argument's role`
- **Specification**: Coordinate gapped clauses (`conj` governing `orphan` remnants) fill the matrix predicate's argument slots a second time, matching prepositional slots first and placing `∅` behind overt slots. When the gapped clause comes first it heads the coordination, and its remnants fill the slots of the nearest full predicate among its `conj` children, not of later conjuncts or of the predicate it hangs on. When the gapped conjunct hangs on the argument it parallels, it takes that argument's role and only its orphans are paired, never onto the subject. A prepositional remnant with no parallel slot is an oblique of its own; a verbal remnant pairs only with a clausal slot of its own mood (an article makes it nominal); an adverbial remnant fills no slot.
- **Verified Corpus Examples**:
  - *Inferno* 11:36 `ruine, incendi e tollette dannose;`  
  Token `36.1` **`ruine`** (lemma=`ruina`, pos=`noun`, deprel=`conj`) — Served tuple: `35.4 danno(subj=∅, obj=[Morte per forza e ferute dogliose] (34.1), obj=[ruine, incendi e tollette dannose] (36.1), iobj=si (35.3), obl:in=[prossimo] (35.2), obl:in=[suo avere] (35.8))`
  - *Inferno* 14:26 `e quella men che giacëa al tormento,`  
  Token `26.2` **`quella`** (lemma=`quello`, pos=`pronoun`, deprel=`conj`, case=`nominative`) — Served tuple: `25.5 era(subj=[Quella che giva 'ntorno] (25.1), subj=[quella men che giacëa al tormento] (26.2), attr=molta (25.7))`

#### Rule `D16`: `gapped_remnant_case_claim`

- **Category**: `derivation` | **Corpus Firing Count**: **8** occurrences | **Change in Violations When Disabled**: 4 violations
- **Formal Condition**: `gapped remnant with case/ in {nominative->subj, accusative->obj, dative->iobj}`
- **Specification**: Before positional slot pairing in `D15`, any gapped remnant with a pronoun `case/` value claims its matching core slot regardless of surface word order.
- **Verified Corpus Examples**:
  - *Inferno* 19:114 `se non ch'elli uno, e voi ne orate cento?`  
  Token `114.4` **`elli`** (lemma=`egli`, pos=`pronoun`, deprel=`advcl`, case=`nominative`) — Served tuple: `114.9 orate(subj=[elli] (114.4), subj=[voi] (114.7), obj=[uno] (114.5), obj=[cento] (114.10), obl=ne (114.8))`
  - *Inferno* 25:91 `Elli 'l serpente e quei lui riguardava;`  
  Token `91.1` **`Elli`** (lemma=`elli`, pos=`pronoun`, deprel=`root`, case=`nominative`) — Served tuple: `91.7 riguardava(subj=[Elli] (91.1), subj=[quei] (91.5), obj=['l serpente e quei] (91.3), obj=[lui] (91.6))`

---

## Part 2: Subject Resolution & Cross-Layer Normalization

Rules governing concrete referent resolution for pro-drop and non-finite control predicates, morphological agreement overrides, and cross-layer span/preposition normalization.

### 2.1 Pro-Drop, Control & Participial Subject Resolution

Licensing concrete in-unit subjects over `∅`, resolving non-finite control and adnominal participle subjects, and overriding clashing coordinate subjects.

#### Rule `S1`: `pro_drop_referent_resolution`

- **Category**: `subject_authority` | **Corpus Firing Count**: **360** occurrences | **Change in Violations When Disabled**: 720 violations
- **Formal Condition**: `derived subj == (0, 0) licensed to resolve to concrete in-unit nominal/pronoun unless subject_agreement == 'disagree'`
- **Specification**: Where mechanical derivation yields only pro-drop `∅`, the skeleton licenses a concrete in-unit subject token when grammatically resolved, but not one that Layer 2 says disagrees with the verb in person or number (a vocative addressee, the speaker of a quoted imperative), nor one that Layer 4 attaches as a function word (`mark`, `advmod`, `cc`, `case`, `det`, `aux`: a conjunction *che*, a comparative *tal*); a clausal subject is not tested for agreement.
- **Verified Corpus Examples**:
  - *Inferno* 1:121 `A le quai poi se tu vorrai salire,`  
  Token `121.8` **`salire`** (lemma=`salire`, pos=`verb`, deprel=`advcl`) — Served tuple: `121.8 salire(subj=[tu] (121.6), obl:a=[le quai] (121.3))`
  - *Inferno* 2:63 `sì nel cammin, che vòlt' è per paura;`  
  Token `63.5` **`vòlt'`** (lemma=`volgere`, pos=`verb`, deprel=`advcl`) — Served tuple: `63.5 vòlt'(subj=[l'amico mio] (61.2), obl:in=[cammin] (63.3), obl:per=[paura] (63.8))`

#### Rule `S2`: `non_finite_control_resolution`

- **Category**: `subject_authority` | **Corpus Firing Count**: **581** occurrences | **Change in Violations When Disabled**: 1,557 violations
- **Formal Condition**: `non-finite xcomp/advcl/ccomp inherits controller from matrix {subj, obj, iobj, obl, +pronoun}`
- **Specification**: Non-finite predicates (infinitives, gerunds, participles) lacking a local `nsubj` resolve their subject along the governing control/raising chain (including fused-clitic controllers).
- **Verified Corpus Examples**:
  - *Inferno* 1:23 `uscito fuor del pelago a la riva,`  
  Token `23.1` **`uscito`** (lemma=`uscire`, pos=`verb`, deprel=`advcl`) — Served tuple: `23.1 uscito(subj=che (22.4), obl:con=[lena affannata] (22.6), obl:di=[pelago] (23.4), obl:a=[la riva] (23.7))`
  - *Inferno* 1:26 `si volse a retro a rimirar lo passo`  
  Token `26.6` **`rimirar`** (lemma=`rimirare`, pos=`verb`, deprel=`xcomp`) — Served tuple: `26.6 rimirar(subj=[l'animo mio] (25.3), obj=[lo passo] (26.8))`

#### Rule `S3`: `adnominal_participle_subject`

- **Category**: `subject_authority` | **Corpus Firing Count**: **150** occurrences | **Change in Violations When Disabled**: 208 violations
- **Formal Condition**: `deprel in {acl, acl:relcl} -> modified head nominal or co-indexed relative pronoun`
- **Specification**: Adnominal participles and reduced relative predicates (`acl`, `acl:relcl`) resolve their subject to the modified head nominal or its co-indexed relative pronoun.
- **Verified Corpus Examples**:
  - *Inferno* 1:17 `vestite già de' raggi del pianeta`  
  Token `17.1` **`vestite`** (lemma=`vestire`, pos=`adjective`, deprel=`acl`) — Served tuple: `17.1 vestite(subj=[le sue spalle] (16.8), obl:di=[raggi del pianeta] (17.4))`
  - *Inferno* 2:128 `chinati e chiusi, poi che 'l sol li 'mbianca,`  
  Token `128.1` **`chinati`** (lemma=`chinare`, pos=`adjective`, deprel=`acl`) — Served tuple: `128.1 chinati(subj=[Quali fioretti dal notturno gelo] (127.2), obl=[notturno gelo] (127.5))`

#### Rule `S4`: `coordinate_agreement_override`

- **Category**: `subject_authority` | **Corpus Firing Count**: **234** occurrences | **Change in Violations When Disabled**: 398 violations
- **Formal Condition**: `subject_agreement == 'disagree' or donor_predicate_disagrees -> drop D13 inherited subj`
- **Specification**: When a coordinate inherited subject (`D13`) clashes in person or number with the target verb or donor verb, the clashing subject is dropped in favor of `∅` or control resolution, whether or not the stored row repeats it; the stored row keeps the same subject only where the target verb itself agrees, and control resolution and the coordination-head match accept only a subject that agrees.
- **Verified Corpus Examples**:
  - *Inferno* 2:56 `e cominciommi a dir soave e piana,`  
  Token `56.2` **`cominciommi`** (lemma=`cominciare+mi`, pos=`verb+pronoun`, deprel=`conj`, case=`dative`) — Served tuple: `56.2 cominciommi(subj=∅, iobj=[+mi] (56.2), xcomp=dir (56.4))`
  - *Inferno* 2:64 `e temo che non sia già sì smarrito,`  
  Token `64.2` **`temo`** (lemma=`temere`, pos=`verb`, deprel=`conj`) — Served tuple: `64.2 temo(subj=∅, ccomp=smarrito (64.8))`

### 2.2 Cross-Layer Span & Preposition Normalization

Harmonizing citations across coordinate nominals, Layer-3 NP heads, multi-word `fixed` prepositions, and articulated/archaic preposition lemmas.

#### Rule `N1`: `coordination_head_collapse`

- **Category**: `normalization` | **Corpus Firing Count**: **504** occurrences | **Change in Violations When Disabled**: 8 violations
- **Formal Condition**: `walk {conj, appos, flat, compound} within nominal domain to coordination head`
- **Specification**: Citations of coordinate conjuncts, appositions, or multi-token proper names (`flat`) normalize onto the primary coordination head without crossing into clausal verb chains.
- **Verified Corpus Examples**:
  - *Inferno* 1:68 `e li parenti miei furon lombardi,`  
  Token `68.6` **`lombardi`** (lemma=`lombardo`, pos=`adjective`, deprel=`conj`) — Served tuple: `68.5 furon(subj=[li parenti miei] (68.3), attr=[lombardi] (68.6))`
  - *Inferno* 1:86 `tu se' solo colui da cu' io tolsi`  
  Token `86.4` **`colui`** (lemma=`colui`, pos=`pronoun`, deprel=`conj`, case=`nominative`) — Served tuple: `86.2 se'(subj=[tu] (86.1), attr=[colui] (86.4))`

#### Rule `N2`: `np_head_equivalence`

- **Category**: `normalization` | **Corpus Firing Count**: **3** occurrences | **Change in Violations When Disabled**: 3 violations
- **Formal Condition**: `Layer-3 NPSpan(start..end, head) unifies modifier/determiner attachment with NP head`
- **Specification**: When Layer 4's dependency edge and Layer 3's `NPSpan.head` land on different tokens of the same noun phrase, citations normalize onto a single canonical head.
- **Verified Corpus Examples**:
  - *Purgatorio* 30:25 `e la faccia del sol nascere ombrata,`  
  Token `25.5` **`sol`** (lemma=`sole`, pos=`noun`, deprel=`nmod`) — Served tuple: `25.6 nascere(subj=[sol nascere] (25.5))`
  - *Purgatorio* 31:131 `ne li atti, l'altre tre si fero avanti,`  
  Token `131.6` **`tre`** (lemma=`tre`, pos=`numeral`, deprel=`nummod`) — Served tuple: `132.1 danzando(subj=[l'altre tre] (131.6), obl:a=[loro angelico caribo] (132.5))`

#### Rule `N3`: `multiword_preposition_stack`

- **Category**: `normalization` | **Corpus Firing Count**: **158** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `case head with fixed child (e.g. dinanzi a, in su, dietro a) -> governing nominal & head lemma`
- **Specification**: Complex multi-word prepositions connected via `fixed` edges resolve through the preposition stack to the governing nominal argument and primary preposition lemma.
- **Verified Corpus Examples**:
  - *Inferno* 4:7 `Vero è che 'n su la proda mi trovai`  
  Token `7.4` **`'n`** (lemma=`in`, pos=`preposition`, deprel=`case`)
  - *Inferno* 8:82 `Io vidi più di mille in su le porte`  
  Token `82.6` **`in`** (lemma=`in`, pos=`preposition`, deprel=`case`)

#### Rule `N4`: `preposition_lemma_canonicalization`

- **Category**: `normalization` | **Corpus Firing Count**: **1,410** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `articulated/archaic prepositions (nel->in, pel->per, sanza->senza, fra->tra, inver'->verso)`
- **Specification**: Articulated contractions and archaic poetic preposition spellings normalize onto a closed canonical `obl:<prep>` lemma vocabulary.
- **Verified Corpus Examples**:
  - *Inferno* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.1` **`Nel`** (lemma=`in+il`, pos=`preposition+article`, deprel=`case`)
  - *Inferno* 1:6 `che nel pensier rinova la paura!`  
  Token `6.2` **`nel`** (lemma=`in+il`, pos=`preposition+article`, deprel=`case`)

---

## Part 3: Structural Integrity & Admissibility Gates

Hard and soft invariants guaranteeing every served tuple is coordinate-valid, syntactically admissible across Layers 1–4, and free of dual-role contradictions.

### 3.1 Coordinate, Slot & Dual-Role Invariants

Enforcing token bounds, clausal predicate targets, nominal/adverbial slot admissibility, and single-role-per-token consistency (with multi-slot clitic licensing).

#### Rule `V1`: `token_and_clausal_integrity`

- **Category**: `integrity` | **Corpus Firing Count**: **17,626** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `in-unit bounds & word match; (0,0) only for subj/empty; arg==pred only for verb+pronoun; ccomp/xcomp in preds`
- **Specification**: Hard structural gate verifying token coordinates, surface word anchors, `(0, 0)` sentinel placement, fused-verb-only self-citation, and clausal target existence.
- **Verified Corpus Examples**:
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:3 `ché la diritta via era smarrita.`  
  Token `3.6` **`smarrita`** (lemma=`smarrire`, pos=`verb`, deprel=`advcl`) — Served tuple: `3.6 smarrita(subj=[la diritta via] (3.4))`

#### Rule `V2`: `nominal_and_adverbial_admissibility`

- **Category**: `membership` | **Corpus Firing Count**: **28,445** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `arg in NP_heads | pronouns | predicates | adverbial_obl | ARG_DEPRELS`
- **Specification**: Every non-null core or oblique argument must head a Layer-3 NP, be a pronoun/relativizer, be an in-unit predicate, or occupy a licensed adverbial/UD argument position.
- **Verified Corpus Examples**:
  - *Inferno* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### Rule `V3`: `single_role_per_argument_gate`

- **Category**: `dual_role` | **Corpus Firing Count**: **33,195** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `|roles(pred, arg)| <= 1 unless licensed by V4 multi-slot fused clitic`
- **Specification**: Artifact self-consistency gate forbidding a single argument token from filling two distinct roles of the same predicate unless licensed by `V4`.
- **Verified Corpus Examples**:
  - *Inferno* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### Rule `V4`: `multi_slot_fused_clitic_license`

- **Category**: `dual_role` | **Corpus Firing Count**: **3** occurrences | **Change in Violations When Disabled**: 3 violations
- **Formal Condition**: `pos.count('pronoun') >= 2 with distinct supporting case/ slots (e.g. dative+accusative)`
- **Specification**: Tokens fusing two distinct-participant pronouns (`gliel'`, `faccel`, `dammelo`) corroborated by multi-slot `case/` values legitimately fill two argument roles on one predicate.
- **Verified Corpus Examples**:
  - *Inferno* 16:111 `porsila a lui aggroppata e ravvolta.`  
  Token `111.1` **`porsila`** (lemma=`porre+si+la`, pos=`verb+pronoun+pronoun`, deprel=`root`, case=`dative+accusative`) — Served tuple: `111.1 porsila(subj=∅, obj=[+si] (111.1), obj=aggroppata (111.4), iobj=[+si] (111.1), obl:a=[lui] (111.3))`
  - *Paradiso* 5:41 `e fermalvi entro; ché non fa scïenza,`  
  Token `41.2` **`fermalvi`** (lemma=`fermare+lo+vi`, pos=`verb+pronoun+pronoun`, deprel=`conj`, case=`accusative+locative`) — Served tuple: `41.2 fermalvi(subj=∅, obj=[+lo] (41.2), obl=[+lo] (41.2))`

#### Rule `V5`: `reflexive_clitic_subject_gate`

- **Category**: `membership` | **Corpus Firing Count**: **11,765** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `role == subj and arg != (0,0) => not (deprel(arg) ~ expl* and case(arg) ~ reflexive*)`
- **Specification**: An overt subject never cites a reflexive `expl` clitic (*si*, *mi*, *ti*): the clitic stays out of argument slots, and the subject is overt elsewhere or pro-dropped. A clitic fused onto an infinitive that is itself a clausal subject (`nsubj`) is not affected.
- **Verified Corpus Examples**:
  - *Inferno* 1:3 `ché la diritta via era smarrita.`  
  Token `3.4` **`via`** (lemma=`via`, pos=`noun`, deprel=`nsubj:pass`) — Served tuple: `3.6 smarrita(subj=[la diritta via] (3.4))`
  - *Inferno* 1:5 `esta selva selvaggia e aspra e forte`  
  Token `5.2` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`nsubj`) — Served tuple: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`

---

## Master Rule Index

| ID | Name | Category | Section | Firing Count | Change in Violations When Disabled | Verified Sample | Summary |
| :--- | :--- | :--- | :---: | ---: | ---: | :--- | :--- |
| `D1` | `clause_head_predicate` | `derivation` | 1.1 | 14,498 | 2,249 | `inferno 1:2.2` | Clause-head token initiates a predicate tuple unless filtered or redirected to an overt copula verb. |
| `D2` | `verb_with_argument_predicate` | `derivation` | 1.1 | 12 | 12 | `inferno 5:137.8` | Non-auxiliary verb outside clause-head deprels that governs at least one core or oblique argument is promoted as a predicate. |
| `D3` | `copular_verb_promotion` | `derivation` | 1.1 | 1,472 | 3,481 | `inferno 1:4.6` | When a non-verbal predicate head carries an overt verbal copula (`cop`), the copula verb becomes the canonical predicate and takes the nominal/adjectival head as `attr`. |
| `D4` | `secondary_xcomp_filter` | `derivation` | 1.1 | 507 | 509 | `inferno 1:51.7` | Bare non-verbal `xcomp` complements (`parea fioco`) remain predicative complements of their matrix verb rather than minting redundant empty predicate tuples. |
| `D5` | `connective_and_orphan_filter` | `derivation` | 1.1 | 11 | 1 | `inferno 19:114.4` | Argument-less conjunctions attached in clause-head slots and non-verbal heads of gapped `orphan` clauses are excluded from false predicate promotion. |
| `D6` | `coordinate_predicate_promotion` | `derivation` | 1.1 | 2,995 | 406 | `inferno 1:9.1` | Coordinate `conj` dependents resolving to a clause predicate are promoted when verbal (including pass-2 finite verb conjuncts) or when governing arguments/auxiliaries. |
| `D7` | `core_and_clausal_arguments` | `derivation` | 1.2 | 20,046 | 12,055 | `inferno 1:3.4` | Direct UD core and clausal dependents map onto canonical skeleton roles, redirecting clausal targets through `D3` copula promotion. |
| `D8` | `prepositional_oblique_qualification` | `derivation` | 1.2 | 9,214 | 9,215 | `inferno 1:1.2` | Oblique dependents (`obl`, `obl:agent`) carry `obl:<prep>` qualified by their governing preposition lemma, or bare `obl` when preposition-less. |
| `D9` | `auxiliary_stranded_arguments` | `derivation` | 1.2 | 2 | 2 | `inferno 16:105.4` | Arguments attached to an auxiliary/copula token in periphrasis (and inverted non-verbal `cop` complements) are collected onto the governing predicate. |
| `D10` | `fused_enclitic_arguments` | `derivation` | 1.2 | 402 | 403 | `inferno 1:59.2` | Distinct-participant enclitic pronouns fused onto a verb (`Rispuosemi`, `dipartilla`, `faccel`) are derived as self-positioned arguments from the `case/` annex, excluding `reflexive` voice markers; one fused onto an `aux`/`aux:pass` (`averlo visto`, `potert' … far`) is an argument of the predicate the auxiliary serves. |
| `D11` | `expletive_clitic_participants` | `derivation` | 1.2 | 45 | 45 | `inferno 3:118.2` | Separate `expl`-tagged clitics that `case/` identifies as distinct participants (`sen`, ethical dative `mi`, locative `ci`/`vi`) become arguments, while inherent `reflexive` clitics (`mi ritrovai`) are excluded. |
| `D12` | `case_corroborated_clitic_role` | `derivation` | 1.2 | 0 | 0 | `-` | Single-slot pronoun arguments attached as `obj` or `iobj` take their definitive `obj`/`iobj` role from `case/` when Layer 4's accusative/dative label disagrees. |
| `D13` | `coordinate_subject_inheritance` | `derivation` | 1.3 | 1,109 | 0 | `inferno 1:24.8` | An unsubordinated verbal `conj` predicate without its own subject inherits the overt subject of the nearest earlier conjunct: the earlier sibling conjuncts nearest first, then the first conjunct (every conjunct attaches to the first), then outward through a nested coordination; a subordinated (`mark`-bearing) conjunct stops the search. A conjunct with an impersonal `si` (`expl:impers`, or `expl` flagged `impersonal` in Layer 2), or an impersonal predicate (`convenire`, `bisognare`, `occorrere`) with a clausal complement, inherits nothing; a conjunct without its own `cc` stops at a non-verbal donor. |
| `D14` | `finite_pro_drop_subject` | `derivation` | 1.3 | 4,104 | 93 | `inferno 1:2.2` | Every finite predicate still lacking an overt or inherited subject receives an explicit pro-drop null subject `subj = (0, 0)` (`∅`). |
| `D15` | `gapped_conjunct_remnants` | `derivation` | 1.3 | 26 | 34 | `inferno 11:36.1` | Coordinate gapped clauses (`conj` governing `orphan` remnants) fill the matrix predicate's argument slots a second time, matching prepositional slots first and placing `∅` behind overt slots. When the gapped clause comes first it heads the coordination, and its remnants fill the slots of the nearest full predicate among its `conj` children, not of later conjuncts or of the predicate it hangs on. When the gapped conjunct hangs on the argument it parallels, it takes that argument's role and only its orphans are paired, never onto the subject. A prepositional remnant with no parallel slot is an oblique of its own; a verbal remnant pairs only with a clausal slot of its own mood (an article makes it nominal); an adverbial remnant fills no slot. |
| `D16` | `gapped_remnant_case_claim` | `derivation` | 1.3 | 8 | 4 | `inferno 19:114.4` | Before positional slot pairing in `D15`, any gapped remnant with a pronoun `case/` value claims its matching core slot regardless of surface word order. |
| `S1` | `pro_drop_referent_resolution` | `subject_authority` | 2.1 | 360 | 720 | `inferno 1:121.8` | Where mechanical derivation yields only pro-drop `∅`, the skeleton licenses a concrete in-unit subject token when grammatically resolved, but not one that Layer 2 says disagrees with the verb in person or number (a vocative addressee, the speaker of a quoted imperative), nor one that Layer 4 attaches as a function word (`mark`, `advmod`, `cc`, `case`, `det`, `aux`: a conjunction *che*, a comparative *tal*); a clausal subject is not tested for agreement. |
| `S2` | `non_finite_control_resolution` | `subject_authority` | 2.1 | 581 | 1,557 | `inferno 1:23.1` | Non-finite predicates (infinitives, gerunds, participles) lacking a local `nsubj` resolve their subject along the governing control/raising chain (including fused-clitic controllers). |
| `S3` | `adnominal_participle_subject` | `subject_authority` | 2.1 | 150 | 208 | `inferno 1:17.1` | Adnominal participles and reduced relative predicates (`acl`, `acl:relcl`) resolve their subject to the modified head nominal or its co-indexed relative pronoun. |
| `S4` | `coordinate_agreement_override` | `subject_authority` | 2.1 | 234 | 398 | `inferno 2:56.2` | When a coordinate inherited subject (`D13`) clashes in person or number with the target verb or donor verb, the clashing subject is dropped in favor of `∅` or control resolution, whether or not the stored row repeats it; the stored row keeps the same subject only where the target verb itself agrees, and control resolution and the coordination-head match accept only a subject that agrees. |
| `N1` | `coordination_head_collapse` | `normalization` | 2.2 | 504 | 8 | `inferno 1:68.6` | Citations of coordinate conjuncts, appositions, or multi-token proper names (`flat`) normalize onto the primary coordination head without crossing into clausal verb chains. |
| `N2` | `np_head_equivalence` | `normalization` | 2.2 | 3 | 3 | `purgatorio 30:25.5` | When Layer 4's dependency edge and Layer 3's `NPSpan.head` land on different tokens of the same noun phrase, citations normalize onto a single canonical head. |
| `N3` | `multiword_preposition_stack` | `normalization` | 2.2 | 158 | 0 | `inferno 4:7.4` | Complex multi-word prepositions connected via `fixed` edges resolve through the preposition stack to the governing nominal argument and primary preposition lemma. |
| `N4` | `preposition_lemma_canonicalization` | `normalization` | 2.2 | 1,410 | 0 | `inferno 1:1.1` | Articulated contractions and archaic poetic preposition spellings normalize onto a closed canonical `obl:<prep>` lemma vocabulary. |
| `V1` | `token_and_clausal_integrity` | `integrity` | 3.1 | 17,626 | 0 | `inferno 1:2.2` | Hard structural gate verifying token coordinates, surface word anchors, `(0, 0)` sentinel placement, fused-verb-only self-citation, and clausal target existence. |
| `V2` | `nominal_and_adverbial_admissibility` | `membership` | 3.1 | 28,445 | 0 | `inferno 1:1.2` | Every non-null core or oblique argument must head a Layer-3 NP, be a pronoun/relativizer, be an in-unit predicate, or occupy a licensed adverbial/UD argument position. |
| `V3` | `single_role_per_argument_gate` | `dual_role` | 3.1 | 33,195 | 0 | `inferno 1:1.2` | Artifact self-consistency gate forbidding a single argument token from filling two distinct roles of the same predicate unless licensed by `V4`. |
| `V4` | `multi_slot_fused_clitic_license` | `dual_role` | 3.1 | 3 | 3 | `inferno 16:111.1` | Tokens fusing two distinct-participant pronouns (`gliel'`, `faccel`, `dammelo`) corroborated by multi-slot `case/` values legitimately fill two argument roles on one predicate. |
| `V5` | `reflexive_clitic_subject_gate` | `membership` | 3.1 | 11,765 | 0 | `inferno 1:3.4` | An overt subject never cites a reflexive `expl` clitic (*si*, *mi*, *ti*): the clitic stays out of argument slots, and the subject is overt elsewhere or pro-dropped. A clitic fused onto an infinitive that is itself a clausal subject (`nsubj`) is not affected. |
