# Predicate and argument rules for the Divine Comedy

> 100 cantos, 3477 units, validation violations=0. 29 registered, 29 enabled, 28 observed, 1 enabled without recorded hits.

---

## Why Universal Dependencies — and why a predicate skeleton on top of it

This document specifies how the corpus derives and validates **predicate-argument structures** ("who does what to whom, and in what relation") across all 100 cantos of Dante's *Divina Commedia*, and serves as a self-contained, example-driven introduction to **Universal Dependencies (UD)** for readers — including linguists and philologists — who have not worked with UD before.

Traditional school grammar and generative syntax usually represent a sentence by grouping words into nested constituent phrases (`NP`, `VP`, `PP`, `CP`). **Universal Dependencies (UD)** instead uses **dependency grammar**: there are no phrasal nodes, and every word in a sentence attaches directly to one governing word (its **head**) by a labeled directed arrow (`head → dependent`), except for the main predicate of the sentence (`root`), whose head coordinate is `0.0`.

Even if you know Italian philology, Latin grammar, or theoretical syntax, **several UD conventions look inverted at first sight**. UD is designed so that languages with very different surface morphosyntax — such as Italian prepositions versus Latin case endings, or Italian *essere* ("to be") versus Russian zero-copula sentences — yield parallel tree topologies. To achieve that cross-linguistic parallelism, UD enforces **content-word heads**:

- A preposition (`nel`, `per`, `di`) does **not** head a prepositional phrase; the **noun** is the head, and the preposition hangs under it (`case`).
- An auxiliary (`era` in *era smarrita*) does **not** head the verb group; the **lexical participle or infinitive** (`smarrita`) is the head, and the auxiliary hangs under it (`aux` or `aux:pass`).
- Most surprisingly, in a copular clause like *è cosa dura* ("is a hard thing") or *Tant' è amara* ("So bitter is it"), the verb *essere* (`è`) is **not** the head of the clause; the **predicate noun or adjective** (`cosa`, `amara`) is the clause head, and *è* hangs under it as `cop`!

While UD's content-head trees are ideal for syntactic parsing, downstream literary and grammatical queries need uniform **propositions** centered on predicates and their participants. In this corpus:

1. **Input annotation layers** record each token's **morphology** (`morph`: lemma, part of speech, and inflection, joining fused components with `+`), **pronoun case slots** (`case`: `nominative`, `accusative`, `dative`, `genitive`, `ablative`, `locative`, `vocative`, `reflexive`), **UD dependency edges** (`dep`), and **nominal spans** (`np`).
2. **The predicate-argument skeleton (`Canto.skel()`)** reads the accepted propositions from the integrated [annotation records](../../annotations), while [derivation](../../dante_corpus/skel/derive.py) mechanically computes a baseline skeleton from `dep`, `morph`, and `case` within one parse unit and [validation](../../dante_corpus/skel/validate.py) checks structural invariants and cross-layer consistency (consulting `np` spans as well).

---

## Universal Dependencies by Example: Reading Dante in UD

Every coordinate in this document has the form `line.token` (1-based within the canto): `2.2` means verse 2, token 2. Punctuation is not counted as a token, and contractions or enclitic fusions written as one orthographic word (`Nel`, `Rispuosemi`, `sen`) occupy a single token coordinate whose internal parts are joined with `+` in morphology (`in+il`, `rispondere+mi`, `si+ne`).

### 1. Content-word heads, verb obliques vs. noun modifiers, and reflexives (Inferno 1:1–3)

Consider the opening three-verse sentence of the *Commedia*:

- *Inferno* 1:1 `Nel mezzo del cammin di nostra vita` ("In the middle of the journey of our life")
- *Inferno* 1:2 `mi ritrovai per una selva oscura,` ("I found myself through a dark wood,")
- *Inferno* 1:3 `ché la diritta via era smarrita.` ("because the straight way had been lost.")

```mermaid
flowchart TD
    ROOT["0.0 (sentence root)"] -->|"root"| RIT["2.2 ritrovai (verb, 1sg)"]
    RIT -->|"obl"| MEZ["1.2 mezzo (noun)"]
    MEZ -->|"case"| NEL["1.1 Nel (in+il)"]
    MEZ -->|"nmod"| CAM["1.4 cammin (noun)"]
    CAM -->|"case"| DEL["1.3 del (di+il)"]
    CAM -->|"nmod"| VIT["1.7 vita (noun)"]
    VIT -->|"case"| DI["1.5 di"]
    VIT -->|"det:poss"| NOS["1.6 nostra"]
    RIT -->|"expl (reflexive)"| MI["2.1 mi (pronoun)"]
    RIT -->|"obl"| SEL["2.5 selva (noun)"]
    SEL -->|"case"| PER["2.3 per"]
    SEL -->|"det"| UNA["2.4 una"]
    SEL -->|"amod"| OSC["2.6 oscura (adj)"]
    RIT -->|"advcl"| SMA["3.6 smarrita (participle)"]
    SMA -->|"mark"| CHE["3.1 ché (conj)"]
    SMA -->|"nsubj:pass"| VIA["3.4 via (noun)"]
    VIA -->|"det"| LA["3.2 la"]
    VIA -->|"amod"| DIR["3.3 diritta (adj)"]
    SMA -->|"aux:pass"| ERA["3.5 era (verb)"]
```

Five foundational UD habits appear in this single sentence:

1. **Function words hang below content words (`case`, `det`, `aux:pass`, `mark`)**:
   Prepositions attach to their noun as **`case`** (`1.1 Nel → 1.2 mezzo`, `2.3 per → 2.5 selva`). Articles and possessives attach to their noun as **`det`** / **`det:poss`** (`2.4 una → 2.5 selva`, `1.6 nostra → 1.7 vita`). In the passive verb group *era smarrita*, the participle `3.6 smarrita` is the clause head while `3.5 era` attaches to it as **`aux:pass`**, and the conjunction `3.1 ché` ("because") attaches to `3.6 smarrita` as **`mark`** (clause marker).
2. **Verb obliques (`obl`) vs. noun modifiers (`nmod`, `amod`)**:
   Why is *Nel mezzo* labeled **`obl`**, whereas *del cammin* and *di nostra vita* are labeled **`nmod`**? UD distinguishes prepositional phrases by **what their head modifies**:
   - `1.2 mezzo` and `2.5 selva` attach to a **predicate** (`2.2 ritrovai`), so they are **oblique arguments/adjuncts (`obl`)**. In the skeleton, Rule **D8** reads each noun's `case` preposition (`Nel` = `in+il`, `per`) and Rule **N4** normalizes it, producing `obl:in` and `obl:per`.
   - `1.4 cammin` modifies the **noun** `1.2 mezzo`, and `1.7 vita` modifies the **noun** `1.4 cammin`, so they are **nominal modifiers (`nmod`)** (just as adjectives like `2.6 oscura` and `3.3 diritta` are adjectival modifiers, **`amod`**). They belong inside the noun phrase span `[mezzo del cammin di nostra vita]` and are *not* separate arguments of `ritrovai`.
3. **Active and passive subjects (`nsubj`, `nsubj:pass`) and pro-drop (`∅`)**:
   In line 3, `3.4 via` is the passive nominal subject (**`nsubj:pass`**) of `3.6 smarrita`; Rule **D7** maps all subject relations (`nsubj`, `nsubj:pass`, `csubj`, `csubj:pass`) onto the single skeleton role **`subj`** (voice is read on demand from the clause). Conversely, `2.2 ritrovai` is 1st-person singular with no overt *io* (**pro-drop**); because the verb carries finite person morphology, Rule **D14** records an explicit implicit subject `subj=∅` at coordinate `(0, 0)`.
4. **Inherent reflexives and `expl`**:
   In `mi ritrovai` ("I found myself"), `2.1 mi` has `case=reflexive` and does not introduce a second participant distinct from the subject. UD labels inherent/pleonastic reflexives, passive *si* (`expl:pass`), and impersonal *si* (`expl:impers`) as **`expl`** rather than `obj`. Rules **D11** and **V5** keep pure reflexive `expl` markers out of the skeleton's argument slots.
5. **Subordinate clauses (`advcl`)**:
   Because *ché la diritta via era smarrita* gives the reason for `ritrovai`, its head `3.6 smarrita` attaches to `2.2 ritrovai` as an **adverbial clause (`advcl`)**, which Rule **D1** admits as a second predicate in the unit.

From lines 1–3, the skeleton therefore extracts two clean propositions (displaying each argument's full NP span in brackets next to its head coordinate):

- `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
- `3.6 smarrita(subj=[la diritta via] (3.4))`

### 2. Copulas (`cop`), clausal roles (`csubj`, `ccomp`, `acl:relcl`, `acl`), and coordination (`conj`, `cc`) (Inferno 1:4–6)

Now look at the second tercet:

- *Inferno* 1:4 `Ahi quanto a dir qual era è cosa dura` ("Ah, how hard a thing it is to tell what it was,")
- *Inferno* 1:5 `esta selva selvaggia e aspra e forte` ("this wild and harsh and dense wood")
- *Inferno* 1:6 `che nel pensier rinova la paura!` ("which in thought renews fear!")

```mermaid
flowchart TD
    ROOT2["0.0 (sentence root)"] -->|"root"| COS["4.8 cosa (noun)"]
    COS -->|"cop"| E["4.7 è (verb)"]
    COS -->|"amod"| DUR["4.9 dura (adj)"]
    COS -->|"csubj"| DIR2["4.4 dir (infinitive)"]
    DIR2 -->|"mark"| A["4.3 a"]
    DIR2 -->|"ccomp"| QUAL["4.5 qual (adj)"]
    QUAL -->|"cop"| ERA2["4.6 era (verb)"]
    QUAL -->|"nsubj"| SEL2["5.2 selva (noun)"]
    SEL2 -->|"amod"| SELV["5.3 selvaggia"]
    SELV -->|"conj"| ASP["5.5 aspra"]
    ASP -->|"cc"| E1["5.4 e"]
    SELV -->|"conj"| FOR["5.7 forte"]
    FOR -->|"cc"| E2["5.6 e"]
    SEL2 -->|"acl:relcl"| RIN["6.4 rinova (verb)"]
    RIN -->|"nsubj"| CHE2["6.1 che (rel. pron.)"]
    RIN -->|"obl"| PEN["6.3 pensier (noun)"]
    PEN -->|"case"| NEL2["6.2 nel"]
    RIN -->|"obj"| PAU["6.6 paura (noun)"]
```

Three more core UD mechanisms appear here:

1. **Why UD puts nouns/adjectives above *essere* (`cop`) — and how Rule D3 unifies copular predicates**:
   In UD, `4.8 cosa` ("thing") is the `root` of the whole tercet, with `4.7 è` ("is") hanging below it as **`cop`** (copula); likewise, in *qual era [esta selva]* ("what [this wood] was"), the interrogative predicate `4.5 qual` is the `ccomp` head and `4.6 era` hangs below it as **`cop`**, while the subject `5.2 selva` attaches to `4.5 qual`!
   If the skeleton copied UD heads verbatim, `cosa` and `qual` would be the predicates instead of the verbs `è` and `era`. **Rule D3 (`copular_verb_promotion`)** reverses this inversion for the skeleton: every verbal `cop` under a nonverbal host becomes the predicate, takes its nonverbal host as **`attr`** (predicative attribute), inherits the host's subject and modifiers, and receives any incoming clausal link (`4.4 dir` cites `ccomp=era (4.6)` rather than `4.5 qual`):
   - `4.4 dir(subj=∅, ccomp=era (4.6))`
   - `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`
   - `4.7 è(subj=dir (4.4), attr=[cosa dura] (4.8))`
2. **Clauses as subjects, complements, and noun modifiers (`csubj`, `ccomp`, `acl:relcl`, `acl`)**:
   - **`csubj`** (clausal subject): `4.4 dir` ("to tell...") is a verb heading the subject of *è cosa dura* (notice `4.3 a` before a bare infinitive is **`mark`**, whereas `a` before a noun is **`case`**).
   - **`ccomp`** (closed clausal complement): `qual era` is the clausal object of `4.4 dir`, and direct speech or finite *che*-clauses are likewise `ccomp` (in *Inferno* 1:67, `Rispuosemi: «... omo già fui»` gives `ccomp=fui (67.6)`).
   - **`acl:relcl` and `acl`** (adnominal clauses): In line 6, the relative clause *che nel pensier rinova la paura* modifies `5.2 selva`. UD attaches the relative clause's verb (`6.4 rinova`) to the antecedent noun (`5.2 selva`) as **`acl:relcl`**, while the relative pronoun `6.1 che` plays its own role *inside* the relative clause (`nsubj` of `rinova`, alongside direct object **`obj`** `6.6 paura` and oblique `6.3 pensier`). When a participial clause modifies a noun directly without a relative pronoun — as in *Inferno* 1:16–17 *vidi le sue spalle / vestite già de' raggi* ("I saw its shoulders clothed already in the rays") — UD labels `17.1 vestite` **`acl`** on `16.8 spalle`, and Rule **S3** licenses `spalle` as the subject of `vestite`.
3. **Asymmetric coordination (`conj` and `cc`)**:
   In `selvaggia e aspra e forte` (line 5), UD never puts `e` at the top. The **first conjunct** (`5.3 selvaggia`) represents the whole group; each subsequent conjunct (`5.5 aspra`, `5.7 forte`) attaches to the first conjunct as **`conj`**, and each conjunction `e` attaches to the conjunct that follows it as **`cc`**. The exact same geometry governs coordinated clauses: in *Inferno* 1:16 `guardai in alto e vidi le sue spalle`, `16.5 vidi` attaches to `16.1 guardai` as `conj`. Rule **D6** promotes coordinated predicates like `vidi` to predicates of their own, Rule **D13** lets a subjectless coordinated verb inherit an earlier conjunct's overt subject, and Rule **N1** collapses coordinated nominal citations onto the first member during comparison.

### 3. Secondary predicates (`xcomp` vs. `attr`), fused clitics, and verbless gapping (`orphan`)

Three remaining UD constructions explain why Rules `D4`, `D10`–`D12`, `D15`–`D16`, and `V4` work the way they do:

1. **Open complements vs. bare predicate adjectives (`xcomp` → `xcomp` or `attr`)**:
   UD uses **`xcomp`** ("open clausal complement") for any predicative complement whose subject is controlled from outside: both controlled infinitives (*Inferno* 1:26 `si volse a retro a rimirar lo passo`, where `26.6 rimirar` is `xcomp` of `26.2 volse` and Rule **S2** resolves its controlled subject to `25.3 animo`) **and** bare secondary-predicate adjectives or nouns (*Inferno* 1:51 `e molte genti fé già viver grame,`, where `51.6 viver` is `xcomp` of causative `51.4 fé`, and `51.7 grame` "miserable" is *also* labeled `xcomp` of `51.6 viver`!).
   In our skeleton, every `xcomp` or `ccomp` target must itself be a predicate in the unit (**V1**). Rules **D4** and **D7** therefore split nonverbal `xcomp` targets according to whether they govern arguments or auxiliaries of their own (see [When does a dependency xcomp become attr?](#when-does-a-dependency-xcomp-become-attr) below): bare `51.7 grame` becomes `attr` on `51.6 viver` without creating a spurious predicate at `51.7`, whereas in *Inferno* 2:33 `me degno a ciò né io né altri 'l crede.`, `33.2 degno` governs its own oblique `obl:a=ciò (33.4)`, so `degno` becomes a predicate and `33.10 crede` keeps `xcomp=degno (33.2)`.
2. **Enclitics fused onto verbs and multi-clitic clusters (`D10`–`D12`, `V4`)**:
   Medieval Italian freely fuses unstressed pronouns onto verbs (*Inferno* 1:67 `Rispuosemi: «Non omo, omo già fui,`, where `67.1 Rispuosemi` = `rispondere+mi` "answered me", `pos=verb+pronoun`, `case=dative`; *Inferno* 16:111 `porsila a lui aggroppata e ravvolta.`, where `111.1 porsila` = `porre+si+la`, `case=dative+accusative`) or fuses two clitics into one word (*Inferno* 3:118 `Così sen vanno su per l'onda bruna,`, where `118.2 sen` = `si+ne`, `deprel=expl`, `case=reflexive+ablative`). Because `67.1 Rispuosemi` is a single token, UD can only give it its clause relation (`root`). Rule **D10** reads the pronoun case slots on `verb+pronoun` tokens (and on attached auxiliaries like *averlo*) so `67.1 Rispuosemi` cites `iobj=[+mi] (67.1)` on itself, while Rule **V4** licenses two-pronoun fusions like `111.1 porsila` to fill two roles (`obj=[+la]` and `iobj=[+si]`) at the same coordinate. Likewise, Rule **D11** inspects `expl` tokens like `118.2 sen` (`si+ne`), ignoring `reflexive` `+si` while extracting `ablative` `+ne` ("from there") as `obl=[+ne] (118.2)`.
3. **Verbless gapped clauses and `orphan` (`D5`, `D15`, `D16`)**:
   Consider *Inferno* 25:91 `Elli 'l serpente e quei lui riguardava;` ("He [watched] the serpent, and that one watched him"). The first clause omits the verb *riguardava* (**gapping**). Because basic UD trees forbid inserting invisible empty verb nodes, UD promotes one surviving remnant (`91.1 Elli`, nominative) to stand at the clause root (`root`), hangs the other remnant (`91.3 serpente`) under `Elli` with the special ellipsis relation **`orphan`**, and attaches the second clause's verb (`91.7 riguardava`) to `Elli` via `conj`!
   Rule **D5** prevents the nonverbal `orphan`-head `Elli` from becoming a predicate; Rule **D6** promotes `91.7 riguardava` as the true predicate; and Rules **D15** and **D16** pair the gapped remnants (`91.1 Elli` as a second `subj` via its nominative case slot, and `91.3 serpente` as a second `obj`) onto `riguardava`'s argument frame:
   `91.7 riguardava(subj=[Elli] (91.1), subj=[quei] (91.5), obj=['l serpente e quei] (91.3), obj=[lui] (91.6))`.

### Quick Reference: UD Dependency Labels Used in These Rules

| Group | UD `deprel` | Plain-language meaning | Example in Dante | Skeleton treatment |
| --- | --- | --- | --- | --- |
| **Clause heads** | `root` | Main clause head of the parse unit (`head = 0.0`) | *Inf.* 1:2 `ritrovai` (or `cosa` in 1:4) | Predicate (`D1`), shifted to `cop` verb by `D3` or skipped if gapped remnant by `D5` |
| | `ccomp` | Closed clausal complement (usually finite, with its own subject) | *Inf.* 1:67 `omo già fui` under `Rispuosemi` | Predicate (`D1`) and `ccomp` argument (`D7`; `obj` if nonverbal/outside predicate set) |
| | `xcomp` | Open complement (subject controlled from outside) or secondary predicate | *Inf.* 1:26 `rimirar`; *Inf.* 1:51 `grame` | Predicate + `xcomp` if verbal or argument-bearing; else `attr` (`D4`, `D7`) |
| | `csubj`, `csubj:pass` | Clausal subject (active or passive) | *Inf.* 1:4 `a dir qual era` under `cosa` | Predicate (`D1`) and `subj` argument of matrix predicate (`D7`) |
| | `advcl` | Adverbial subordinate clause (cause, time, condition, participle) | *Inf.* 1:3 `ché ... era smarrita` | Predicate (`D1`); non-finite subject resolvable via `S2` |
| | `acl`, `acl:relcl` | Clause modifying a noun (participial `acl` or relative clause `acl:relcl`) | *Inf.* 1:17 `vestite`; *Inf.* 1:6 `rinova` | Predicate (`D1`); modified noun / relative pronoun licenses subject (`S3`) |
| | `parataxis` | Side-by-side, parenthetical, or juxtaposed clause | *Inf.* 1:67 `Non omo` alongside `omo già fui` | Predicate (`D1`) when not filtered by `D5` |
| **Core & oblique args** | `nsubj`, `nsubj:pass` | Nominal subject (active or passive) | *Inf.* 1:3 `via`; *Inf.* 1:6 `che` | `subj` (`D7`) |
| | `obj` | Direct object | *Inf.* 1:6 `paura`; *Inf.* 1:16 `spalle` | `obj` (`D7`, or `iobj` if single dative clitic under `D12`) |
| | `iobj` | Indirect object (typically dative pronoun/clitic) | *Inf.* 2:94 `mi` | `iobj` (`D7`, or `obj` if single accusative clitic under `D12`) |
| | `obl`, `obl:agent` | Oblique nominal/adverb on a predicate, or passive agent | *Inf.* 1:1 `Nel mezzo`; *Inf.* 1:2 `per ... selva` | `obl:<prep_lemma>` when a `case` preposition is present, else bare `obl` (`D8`, `N4`) |
| | `attr` *(legacy)* | Legacy predicate nominal/attribute relation | Retained for backward compatibility | Read directly as `attr` (`D7`) |
| **Auxiliaries & clitics** | `cop` | Copula verb (*essere*) attached under a nonverbal predicate | *Inf.* 1:4 `era`, `è`; *Inf.* 1:7 `è` | Promoted to predicate taking its host as `attr` (`D3`; inverted nonverbal `cop` → `attr` in `D9`) |
| | `aux`, `aux:pass` | Tense, modal, or passive auxiliary attached under main verb | *Inf.* 1:3 `era` under `smarrita` | Supplies finiteness (`D14`), fused clitics (`D10`), and stranded non-subject args (`D9`) |
| | `expl`, `expl:pass`, `expl:impers` | Reflexive, passive-*si*, impersonal-*si*, or clitic cluster | *Inf.* 1:2 `mi`; *Inf.* 3:118 `sen` (`si+ne`) | Reflexive slots ignored (`V5`); non-reflexive participant slots extracted (`D11`) |
| **Function markers & modifiers** | `case` | Preposition marking a noun or substantivized word | *Inf.* 1:1 `Nel`, `del`, `di` | Supplies the `<lemma>` in `obl:<lemma>` (`D8`, `N4`) |
| | `mark` | Subordinating conjunction or preposition before a bare infinitive | *Inf.* 1:3 `ché`; *Inf.* 1:26 `a` before `rimirar` | Marks clause boundary (blocks subject inheritance across `D13`) |
| | `det`, `det:poss`, `amod`, `nmod`, `advmod` | Determiner, adjectival/nominal modifier of a noun, adverbial modifier | *Inf.* 1:1 `nostra`, `cammin`; 1:2 `oscura` | Part of nominal span (`np`), not separate verbal arguments (supported adverbs allowed as `obl` in `V2`) |
| | `fixed` | Grammaticalized second word of a multi-word function expression | *Inf.* 4:7 `'n su` (`su` → `'n` as `fixed`) | Recorded on `case` stacks and normalized during comparison (`N3`) |
| **Coordination & ellipsis** | `conj`, `cc` | Coordinated sibling attached to first member (`conj`), conjunction (`cc`) | *Inf.* 1:5 `e aspra`; *Inf.* 1:16 `e vidi` | Clausal `conj` promoted (`D6`) & shares subject (`D13`); nominal `conj` normalized (`N1`) |
| | `orphan` | Surviving remnant attached to another remnant in a verbless gapped clause | *Inf.* 25:91 `serpente` under `Elli` | Head excluded from predicates (`D5`); remnants paired onto matrix verb slots (`D15`, `D16`) |
| | `appos`, `flat`, `compound` | Apposition (renaming), multi-token name (*Vanni Fucci*), or compound | *Inf.* 2:33 `me`; multi-word proper names | Normalized onto primary nominal head during citation comparison (`N1`) |

---

## How to read a predicate

`Canto.skel()` groups accepted arguments by predicate. The integrated
[annotation records](../../annotations) supply the accepted analysis.
[Derivation](../../dante_corpus/skel/derive.py) computes a comparison from
morphology, pronoun case slots and dependencies within one parse unit.
[Validation](../../dante_corpus/skel/validate.py) also consults nominal spans.
Review the whole unit when an argument crosses a verse boundary.

A coordinate `51.7` means verse 51, token 7 in the current canto. Each
argument gives a role and a target coordinate. The closed role vocabulary consists of:

- **`subj`** — Grammatical subject (unifying active, passive, and clausal subjects, as well as implicit `(0, 0)` pro-drop subjects and validated control/participial subjects).
- **`obj`** — Direct object.
- **`iobj`** — Indirect object (such as dative clitic recipients and experiencers).
- **`attr`** — Nonverbal predicative complement or attribute (either the noun/adjective host of a promoted `cop` verb under `D3`, or a bare secondary predicate without own arguments/auxiliaries under `D4`/`D7`).
- **`xcomp`** — Open clausal/predicative complement that is itself a predicate in the unit (a controlled non-finite verb, or an adjective/noun governing arguments or auxiliaries of its own).
- **`ccomp`** — Closed clausal complement that is itself a predicate in the unit (such as a finite content clause or reported speech).
- **`obl` and `obl:<lemma>`** — Oblique argument or prepositional complement/adjunct, qualified by the normalized base preposition lemma (`obl:in`, `obl:per`, `obl:da`, `obl:a`, etc.) whenever a `case` preposition is present, or bare `obl` for prepositionless obliques (such as clitic `ne`/`vi` or locative adverbs).

Distinguish three special cases in the flat stored row view:

| Representation | Reading |
| --- | --- |
| Predicate token 0 | Line sentinel. No predicate begins on this line. |
| Positive predicate token, empty role | A predicate with no listed arguments. |
| Positive predicate token, `subj` at `(0, 0)` | An implicit (pro-drop) subject, rendered as `subj=∅` in tuples. No token is cited. |

### Note: How does the skeleton record an instrument without an instrumental case?

In *Inferno* 3:111, *batte col remo qualunque s'adagia* ("with his oar he strikes anyone who lingers"), *col remo* names the instrument used to strike. In [the annotation for this verse](../../annotations/inferno/03.jsonl#L776-L781), *remo* ("oar") depends on *batte* ("strikes") as `obl`, and *col* (`con+il`) depends on *remo* as UD `case`. Rules D8 and N4 thus preserve `obl:con=remo (111.3)` as an argument of *batte*.

Unlike the UD dependency relation `case`, the corpus's `case` layer records the grammatical functions of pronouns only. The noun *remo* is outside its scope. Latin absorbed the functions of the instrumental into the ablative, and Italian pronouns have no distinct instrumental form. The [pronoun case inventory](../../dante_corpus/case.py) therefore omits `instrumental` and classifies archaic forms expressing accompaniment, such as *meco* ("with me"), as `ablative`.

The label `obl:con` identifies the preposition, not the semantic role. In *Inferno* 1:22–23, *con lena affannata* ("with labored breath") modifies *uscito* ("emerged") and likewise receives `obl:con`, but expresses manner. To retrieve instruments alone, readers must examine the context or use a separate semantic role annotation.

## From dependencies to predicates

Mechanical derivation (`derive_unit`) runs in four ordered stages over one parse unit:

1. **Unify copulas (`D3`)**: Index verbal copulas (`deprel=cop`, e.g., *essere*) under nonverbal hosts. Each promoted copula becomes a predicate and takes its nonverbal host as `attr`. When a single host carries multiple copulas, the last copula in text order receives redirected clausal links and inherits the host's children.
2. **Select primary clause heads (`D1`, `D4`, `D5`)**: Inspect tokens bearing clause-head dependency labels (`root`, `ccomp`, `xcomp`, `csubj`, `csubj:pass`, `advcl`, `acl`, `acl:relcl`, `parataxis`). Before admitting a head, apply the connective and gapped-orphan exclusions (`D5`) and the bare secondary-predicate filter (`D4`). If the clause head has promoted copulas from step 1, admit those copula verbs instead of the nonverbal host.
3. **Expand through coordination and remaining argument-bearing verbs (`D6`, `D2`)**: Promote eligible coordinated conjuncts (`D6`), add any remaining non-auxiliary verbs that directly govern an argument child (`D2`), and run a second coordination pass restricted to person-marked finite verbs. Finally, include any remaining promoted copulas from step 1 even when their host sits outside ordinary clause-head relations.
4. **Collect arguments, clitics, subjects, and gapped remnants (`D7`–`D16`, `N3`–`N4`)**: Gather each predicate's children, recovering non-subject arguments stranded on an auxiliary (`D9`). Map core, clausal, and preposition-qualified oblique roles against the completed predicate set (`D7`–`D8`, `N3`–`N4`). Extract participant pronouns from fused `verb+pronoun` tokens (`D10`) and non-reflexive `expl` clitics (`D11`–`D12`), propagate shared subjects across coordinated verbs or assign finite pro-drop `subj=(0, 0)` (`D13`–`D14`), and finally pair remnants of verbless gapped clauses onto the matrix predicate's argument slots (`D15`–`D16`).

### When does a dependency xcomp become attr?

For D4, an **argument child** has one of the relations `nsubj`, `nsubj:pass`,
`csubj`, `csubj:pass`, `obj`, `iobj`, legacy `attr`, `xcomp`, `ccomp`, `obl`
or `obl:agent`. An **auxiliary child** has `aux`, `aux:pass` or `cop`.
Inspect immediate children. A modifier alone (such as `advmod` or `amod`) does not qualify.

D4 excludes an `xcomp` from clause-head promotion when its morphology
is missing or nonverbal **and** it has neither kind of child. D7 then
redirects clausal targets through D3 before testing predicate membership:

| Dependency | Target is a predicate | Target is outside the predicate set |
| --- | --- | --- |
| `xcomp` | `xcomp` | `attr` |
| `ccomp` | `ccomp` | `obj` |
| `csubj`, `csubj:pass` | `subj` | `subj` |

- **Inferno 1:51** (`e molte genti fé già viver grame,`) — Adjective *grame* (`51.7`) has `deprel=xcomp` on *viver* (`51.6`) and lacks any argument or auxiliary child. D4 skips promoting `51.7`, so *viver* (`51.6`) takes `attr=grame (51.7)` and there is no predicate at `51.7`.
- **Inferno 2:33** (`me degno a ciò né io né altri 'l crede.`) — Adjective *degno* (`33.2`) has `deprel=xcomp` on *crede* (`33.10`), **and** governs its own oblique child *a ciò* (`33.4`, `obl`). D4 therefore lets `33.2` become a predicate: *crede* (`33.10`) takes `xcomp=degno (33.2)` and *degno* (`33.2`) takes `obl:a=ciò (33.4)`.

Keep the dependency `xcomp` in both analyses. The skeleton also uses
`attr` for the host of a promoted copula (D3) and an inverted nonverbal
copula child (D9). Legacy dependency `attr` remains readable.
[Contrast test](../../tests/test_knowledge_inventory.py) checks both accepted
and derived rows.

## Reviewing a difference

Accepted corpus annotations can legitimately refine the purely mechanical
derivation — most commonly by naming the concrete referent of an implicit or
controlled subject. When reviewing a difference between an accepted row and
`derive_unit()`:

1. Compare predicate coordinates first, then the target coordinate and role of each argument.
2. Check pronoun case slots on the predicate and its auxiliaries (`D10`–`D12`) before adding or removing an object.
3. For subjects, distinguish the mechanical baseline proposal (`D13`–`D14`) from the concrete resolutions and agreement overrides licensed by `S1`–`S4`.
4. Check nominal span equivalence (`N1`–`N2`) and preposition normalization (`N3`–`N4`) before editing a citation. The [comparison code](../../dante_corpus/skel/rules.py) normalizes preposition variants (`nel → in`, `sanza → senza`, etc.), but intentionally defines no general equivalence between `attr` and `xcomp`: rule `V1` requires every retained `xcomp` or `ccomp` to cite an actual predicate in the unit.

## Reading the catalog

The [registry](../../dante_corpus/skel/registry.py) defines all 29 rule IDs,
formal conditions, and specifications. The [census](../../tools/skel/census_rules.py)
runs live validation across all 100 cantos (3,477 parse units) and records two
empirical metrics for every rule:

- **Corpus Firing Count**: How many times the rule fired while deriving and validating the 100 cantos (including structural checks on valid rows).
- **Change in Violations When Disabled**: The change in total validation violations across the corpus when *only* that rule is switched off (baseline violations = `0`). Notice that a `0` change does **not** mean a rule is unused:
  - Validation gates (`V1`–`V3`, `V5`) verify that accepted rows obey structural constraints; because the published corpus has `0` errors, turning a check off still leaves `0` errors (whereas disabling `V4`, which *licenses* valid dual-role clitics like *porsila*, creates `3` violations).
  - Derivation or normalization rules like `D13` (1,110 firings) or `N4` (1,409 firings) can change derived outputs that remain compatible with accepted rows under `S1` or canonical role comparison.

Each rule entry displays up to two recorded positions from the live corpus and,
when available, an accepted skeleton tuple involving that position (a single
token coordinate may participate in multiple tuples). See the
[audit](../SKELETON_AUDIT.md) for further interpretation.

Edit this introduction in [predicate_spec.md](predicate_spec.md) (and its
Japanese counterpart in [predicate_spec-ja.md](predicate_spec-ja.md)), and edit
individual rule entries in [registry.py](../../dante_corpus/skel/registry.py).
From the repository root, run `uv run tools/skel/generate_rules_doc.py` to
regenerate both `RULES.md` and `RULES-ja.md` together (or pass `--english-only`
to refresh only `RULES.md`).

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

Mechanically derive a baseline set of predicates and their arguments from the UD dependency tree, morphological tags, and pronoun case slots within one parse unit — without guessing discourse context.

### 1.1 Predicate Identification & Copular Unification

Decide which tokens in the sentence act as predicates. Because UD places predicate nouns and adjectives above copula verbs (`cop`), labels bare secondary-predicate adjectives `xcomp`, promotes verbless gapped remnants (`orphan` heads) to clause positions, and chains coordinated clauses under the first verb (`conj`), D3, D5, and D4 reshape UD clause heads before D1 admits them, and D6 runs on both sides of D2 to promote coordinated and argument-bearing verbs.

#### Rule `D1`: `clause_head_predicate`

- **Category**: `derivation` | **Corpus Firing Count**: **14,500** occurrences | **Change in Violations When Disabled**: 2,283 violations
- **Formal Condition**: `deprel in {root, ccomp, xcomp, csubj, csubj:pass, advcl, acl, acl:relcl, parataxis}`
- **Specification**: Admit any token bearing a UD clause-head relation (main root, clausal complement ccomp/xcomp, clausal subject csubj/csubj:pass, adverbial clause advcl, adnominal/relative clause acl/acl:relcl, or side-by-side parataxis) as a predicate once it passes filters D5 and D4; if the token is a nonverbal host with promoted copula verbs from D3, admit those copula verbs instead.
- **Recorded examples**:
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:3 `ché la diritta via era smarrita.`  
  Token `3.6` **`smarrita`** (lemma=`smarrire`, pos=`verb`, deprel=`advcl`) — Served tuple: `3.6 smarrita(subj=[la diritta via] (3.4))`

#### Rule `D2`: `verb_with_argument_predicate`

- **Category**: `derivation` | **Corpus Firing Count**: **12** occurrences | **Change in Violations When Disabled**: 12 violations
- **Formal Condition**: `is_verb_pos(pos) and deprel not in {aux, aux:pass, cop} and has child in ARG_DEPRELS`
- **Specification**: After the first coordination pass, promote any remaining lexical verb (excluding auxiliary aux/aux:pass and copula cop tokens) that directly governs at least one argument dependent, even when UD attached the verb itself under a non-clausal relation such as conj or an elliptical orphan.
- **Recorded examples**:
  - *Inferno* 5:137 `Galeotto fu 'l libro e chi lo scrisse:`  
  Token `137.8` **`scrisse`** (lemma=`scrivere`, pos=`verb`, deprel=`conj`) — Served tuple: `137.8 scrisse(subj=[chi lo scrisse] (137.6), obj=lo (137.7))`
  - *Purgatorio* 5:39 `né, sol calando, nuvole d'agosto,`  
  Token `39.3` **`calando`** (lemma=`calare`, pos=`verb`, deprel=`orphan`) — Served tuple: `39.3 calando(subj=[sol] (39.2))`

#### Rule `D3`: `copular_verb_promotion`

- **Category**: `derivation` | **Corpus Firing Count**: **1,473** occurrences | **Change in Violations When Disabled**: 3,485 violations
- **Formal Condition**: `not is_verb_pos(head) and child.deprel == 'cop' and is_verb_pos(child) -> pred=child, attr=head`
- **Specification**: In UD, a copular clause like 'è cosa dura' makes the noun or adjective ('cosa') the head and hangs the verb 'essere' ('è') under it as cop. D3 reverses this for the skeleton: promote each verbal cop of a nonverbal host to predicate status, record the nonverbal host as its attr argument, redirect incoming clausal links and shared dependents to the last copula in text order, and let a copula's own subject override the host's subject.
- **Recorded examples**:
  - *Inferno* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.6` **`era`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — Served tuple: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`
  - *Inferno* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.7` **`è`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — Served tuple: `4.7 è(subj=dir (4.4), attr=[cosa dura] (4.8))`

#### Rule `D4`: `secondary_xcomp_filter`

- **Category**: `derivation` | **Corpus Firing Count**: **509** occurrences | **Change in Violations When Disabled**: 511 violations
- **Formal Condition**: `xcomp + no verbal tag + no child in ARG_DEPRELS or _AUX_DEPRELS -> skip D1`
- **Specification**: UD uses xcomp both for controlled verb clauses ('fé ... viver') and for bare secondary-predicate adjectives or nouns ('viver grame' = 'live miserable'). When an xcomp token is nonverbal (or untagged) and governs no argument or auxiliary/copula children of its own, D4 blocks it from becoming a separate predicate so D7 can attach it simply as attr on the governing verb.
- **Recorded examples**:
  - *Inferno* 1:51 `e molte genti fé già viver grame,`  
  Token `51.7` **`grame`** (lemma=`grame`, pos=`adjective`, deprel=`xcomp`) — Served tuple: `51.6 viver(attr=grame (51.7))`
  - *Inferno* 1:58 `tal mi fece la bestia sanza pace,`  
  Token `58.1` **`tal`** (lemma=`tale`, pos=`adjective`, deprel=`xcomp`) — Served tuple: `58.3 fece(subj=[la bestia sanza pace] (58.5), obj=mi (58.2), attr=[tal] (58.1))`

#### Rule `D5`: `connective_and_orphan_filter`

- **Category**: `derivation` | **Corpus Firing Count**: **11** occurrences | **Change in Violations When Disabled**: 1 violations
- **Formal Condition**: `(pos == conjunction without args) or (non-verb head of 'orphan' child)`
- **Specification**: Filter out two non-predicates that can occupy clause-head positions in UD: pure conjunctions without argument children, and nonverbal (or untagged) tokens that UD promoted to stand for a verbless gapped clause governing orphan remnants (such as 'elli' in 'elli [orate] uno' at Inferno 19:114, whose remnants D15 later pairs onto the full verb).
- **Recorded examples**:
  - *Inferno* 19:114 `se non ch'elli uno, e voi ne orate cento?`  
  Token `114.4` **`elli`** (lemma=`egli`, pos=`pronoun`, deprel=`advcl`, case=`nominative`) — Served tuple: `114.9 orate(subj=[elli] (114.4), subj=[voi] (114.7), obj=[uno] (114.5), obj=[cento] (114.10), obl=ne (114.8))`
  - *Inferno* 23:18 `che 'l cane a quella lievre ch'elli acceffa’.`  
  Token `18.3` **`cane`** (lemma=`cane`, pos=`noun`, deprel=`advcl`)

#### Rule `D6`: `coordinate_predicate_promotion`

- **Category**: `derivation` | **Corpus Firing Count**: **2,995** occurrences | **Change in Violations When Disabled**: 415 violations
- **Formal Condition**: `deprel == 'conj' resolving to predicate and (is_verb_pos or has arg/aux child)`
- **Specification**: In UD, coordinated clauses ('guardai ... e vidi') attach the second and later predicates to the first via conj. D6 walks conj chains back to an admitted predicate, copular host, or clause head and promotes eligible conjuncts (excluding pure conjunctions, verbless gapped conjuncts with orphan children, and bare nonverbs lacking argument/auxiliary children; the post-D2 pass restricts promotion to person-marked finite verbs).
- **Recorded examples**:
  - *Inferno* 1:9 `dirò de l'altre cose ch'i' v'ho scorte.`  
  Token `9.1` **`dirò`** (lemma=`dire`, pos=`verb`, deprel=`conj`) — Served tuple: `9.1 dirò(subj=∅, obl:di=[l'altre cose ch'i' v'ho scorte] (9.5))`
  - *Inferno* 1:16 `guardai in alto e vidi le sue spalle`  
  Token `16.5` **`vidi`** (lemma=`vedere`, pos=`verb`, deprel=`conj`) — Served tuple: `16.5 vidi(subj=∅, obj=[le sue spalle] (16.8))`

### 1.2 Core, Oblique & Clitic Argument Derivation

Once the unit's predicate set is complete, collect each predicate's participants from three sources: direct and auxiliary-stranded dependency children (D7–D9, redirecting clausal targets to promoted copulas first), unstressed pronouns fused onto a verb or its auxiliary (D10), and standalone `expl` clitics whose pronoun case slot denotes a non-reflexive participant (D11–D12).

#### Rule `D7`: `core_and_clausal_arguments`

- **Category**: `derivation` | **Corpus Firing Count**: **19,797** occurrences | **Change in Violations When Disabled**: 11,804 violations
- **Formal Condition**: `xcomp -> xcomp if predicate else attr, ccomp -> ccomp if predicate else obj`
- **Specification**: Map core and clausal UD dependents onto skeleton roles: merge active, passive, and clausal subjects (nsubj, nsubj:pass, csubj, csubj:pass) into subj; keep obj and iobj (subject to D12 case check) and legacy attr; and after redirecting clausal targets to promoted copulas via D3, keep xcomp/ccomp when the target is in the unit's predicate set or demote non-predicate targets from xcomp to attr and from ccomp to obj.
- **Recorded examples**:
  - *Inferno* 1:3 `ché la diritta via era smarrita.`  
  Token `3.4` **`via`** (lemma=`via`, pos=`noun`, deprel=`nsubj:pass`) — Served tuple: `3.6 smarrita(subj=[la diritta via] (3.4))`
  - *Inferno* 1:4 `Ahi quanto a dir qual era è cosa dura`  
  Token `4.6` **`era`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — Served tuple: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`

#### Rule `D8`: `prepositional_oblique_qualification`

- **Category**: `derivation` | **Corpus Firing Count**: **9,226** occurrences | **Change in Violations When Disabled**: 9,227 violations
- **Formal Condition**: `deprel in {obl, obl:agent} -> obl:<prep_lemma> (via case child) or bare obl`
- **Specification**: Turn UD oblique dependents (obl and passive agent obl:agent) into preposition-qualified skeleton roles: inspect the oblique token's earliest preposition child (deprel=case), take its base lemma before '+' (e.g., articulated 'Nel' = 'in+il' -> 'in') normalized via N4 to produce obl:<lemma> (such as obl:in or obl:per), or emit bare obl when no case preposition is attached.
- **Recorded examples**:
  - *Inferno* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### Rule `D9`: `auxiliary_stranded_arguments`

- **Category**: `derivation` | **Corpus Firing Count**: **2** occurrences | **Change in Violations When Disabled**: 2 violations
- **Formal Condition**: `non-subj ARG_DEPRELS attached to aux/cop child (or inverted non-verb cop child)`
- **Specification**: For a lexical predicate outside D3 copula promotion, recover non-subject arguments that poetic word order or upstream parsing stranded on an auxiliary/copula child (aux, aux:pass, cop) whenever the main verb does not already have that relation, and record any inverted nonverbal cop dependent as attr.
- **Recorded examples**:
  - *Inferno* 16:105 `sì che 'n poc' ora avria l'orecchia offesa.`  
  Token `105.4` **`poc'`** (lemma=`poco`, pos=`noun`, deprel=`obl`) — Served tuple: `105.9 offesa(subj=∅, obj=[l'orecchia offesa] (105.8), obl:in=[poc'] (105.4))`
  - *Purgatorio* 16:15 `pur: «Guarda che da me tu non sia mozzo».`  
  Token `15.5` **`me`** (lemma=`me`, pos=`pronoun`, deprel=`obl`, case=`ablative`) — Served tuple: `15.9 mozzo(subj=[tu] (15.6), obl:da=[me] (15.5))`

#### Rule `D10`: `fused_enclitic_arguments`

- **Category**: `derivation` | **Corpus Firing Count**: **402** occurrences | **Change in Violations When Disabled**: 403 violations
- **Formal Condition**: `verb+pronoun with case in {accusative->obj, dative->iobj, ablative/locative->obl}`
- **Specification**: Extract arguments from unstressed pronouns fused directly onto the end of a verb ('Rispuosemi' = rispondere+mi, 'venendomi' = venire+mi) or onto an unpromoted auxiliary serving the verb ('averlo visto'). Because the verb and pronoun share one token coordinate, D10 reads the token's pronoun case slots (accusative -> obj, dative -> iobj, ablative/locative -> obl) and cites that verb or auxiliary token itself.
- **Recorded examples**:
  - *Inferno* 1:59 `che, venendomi 'ncontro, a poco a poco`  
  Token `59.2` **`venendomi`** (lemma=`venire+mi`, pos=`verb+pronoun`, deprel=`advcl`, case=`dative`) — Served tuple: `59.2 venendomi(subj=∅, iobj=[+mi] (59.2))`
  - *Inferno* 1:67 `Rispuosemi: «Non omo, omo già fui,`  
  Token `67.1` **`Rispuosemi`** (lemma=`rispondere+mi`, pos=`verb+pronoun`, deprel=`root`, case=`dative`) — Served tuple: `67.1 Rispuosemi(subj=∅, iobj=[+mi] (67.1), ccomp=fui (67.6))`

#### Rule `D11`: `expletive_clitic_participants`

- **Category**: `derivation` | **Corpus Firing Count**: **46** occurrences | **Change in Violations When Disabled**: 46 violations
- **Formal Condition**: `deprel in {expl, expl:pass, expl:impers} with non-reflexive case in {dative->iobj, accusative->obj, ablative/locative->obl}`
- **Specification**: UD groups inherent reflexive markers ('mi ritrovai'), passive/impersonal 'si', and fused clitic clusters like 'sen' (si+ne in 'sen vanno') under expl, expl:pass, or expl:impers. D11 checks their pronoun case slots: reflexive and vocative slots add no argument, while each non-reflexive participant slot (such as ablative '+ne' = 'from there' -> obl) adds an explicit argument.
- **Recorded examples**:
  - *Inferno* 3:118 `Così sen vanno su per l'onda bruna,`  
  Token `118.2` **`sen`** (lemma=`si+ne`, pos=`pronoun+pronoun`, deprel=`expl`, case=`reflexive+ablative`) — Served tuple: `118.3 vanno(subj=∅, obl=[+ne] (118.2), obl:per=[l'onda bruna] (118.7))`
  - *Inferno* 8:109 `Così sen va, e quivi m'abbandona`  
  Token `109.2` **`sen`** (lemma=`si+ne`, pos=`pronoun+pronoun`, deprel=`expl`, case=`reflexive+ablative`) — Served tuple: `109.3 va(subj=[lo dolce padre] (110.3), obl=[+ne] (109.2))`

#### Rule `D12`: `case_corroborated_clitic_role`

- **Category**: `derivation` | **Corpus Firing Count**: **0** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `direct object role conflicts with one accusative or dative slot`
- **Specification**: Safety cross-check for single-pronoun object clitics: if a token carries a single pronoun case slot that contradicts its dependency object label, switch obj with a dative slot to iobj or iobj with an accusative slot to obj (multi-pronoun fused tokens bypass this rule; 0 conflicts remain in the accepted corpus).
- No example recorded in this census.

### 1.3 Coordinate Subject Inheritance, Pro-Drop & Gapping

Supply missing subjects and elided verbal frames. Coordinated verbs look back to inherit an earlier conjunct's overt subject before falling back to an implicit pro-drop subject `subj=∅` at `(0, 0)` (D13–D14). Finally, verbless coordinated clauses represented in UD by `orphan` remnants reuse the matrix predicate's argument slots, guided by prepositions and pronoun case (D15–D16).

#### Rule `D13`: `coordinate_subject_inheritance`

- **Category**: `derivation` | **Corpus Firing Count**: **1,110** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `unsubordinated verbal conj takes the overt subj of the nearest earlier conjunct (earlier sibling conj nearest first, then the first conjunct, then outward through nested coordination; cut at a mark-bearing conjunct or, for an asyndetic conj, at a non-verbal donor; none for an impersonal-si conj or an impersonal predicate with a clausal complement)`
- **Specification**: In coordinated verb sequences ('si volge ... e guata'), UD attaches the overt subject only to an earlier verb while chaining later verbs via conj. When a coordinated verb lacks its own subject, is not introduced by a subordinating mark, and is not impersonal, D13 inherits the overt subject from the nearest earlier sibling conjunct or coordination head (stopping at any mark boundary, or at a nonverbal donor when there is no coordinating conjunction cc).
- **Recorded examples**:
  - *Inferno* 1:24 `si volge a l'acqua perigliosa e guata,`  
  Token `24.8` **`guata`** (lemma=`guatare`, pos=`verb`, deprel=`conj`) — Served tuple: `24.8 guata(subj=che (22.4))`
  - *Inferno* 1:34 `e non mi si partia dinanzi al volto,`  
  Token `34.5` **`partia`** (lemma=`partire`, pos=`verb`, deprel=`conj`) — Served tuple: `34.5 partia(subj=[una lonza leggera e presta molto] (32.2), obl=[mi] (34.3), obl:dinanzi=[al volto] (34.8))`

#### Rule `D14`: `finite_pro_drop_subject`

- **Category**: `derivation` | **Corpus Firing Count**: **4,104** occurrences | **Change in Violations When Disabled**: 92 violations
- **Formal Condition**: `finite verb (own person or finite aux/cop) without overt/inherited subj -> subj=(0, 0)`
- **Specification**: Italian is a pro-drop language that routinely omits subject pronouns ('mi ritrovai' = '[I] found myself') because person and number are inflected on the finite verb. When a predicate still has no overt or D13-inherited subject, D14 assigns an explicit implicit subject subj=(0, 0) (shown as subj=∅) whenever the predicate itself or an attached aux/cop carries a morphological person feature.
- **Recorded examples**:
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:7 `Tant' è amara che poco è più morte;`  
  Token `7.2` **`è`** (lemma=`essere`, pos=`verb`, deprel=`cop`) — Served tuple: `7.2 è(subj=∅, attr=amara (7.3))`

#### Rule `D15`: `gapped_conjunct_remnants`

- **Category**: `derivation` | **Corpus Firing Count**: **25** occurrences | **Change in Violations When Disabled**: 34 violations
- **Formal Condition**: `gapped conj + orphan children paired onto matrix argument slots (pro-drop ∅ queued last); a gapped first conjunct fills the slots of its nearest full conj predicate only; a gapped conj of an argument takes that argument's role`
- **Specification**: Recover participants from coordinated clauses that omit a repeated verb (gapping, represented in UD by a conj remnant governing orphan dependents). D15 pairs those remnants onto the full predicate's argument slots a second time — matching prepositional obliques first and queuing null pro-drop ∅ slots behind overt slots. In backward gapping (Inferno 25:91 'Elli 'l serpente e quei lui riguardava'), the gapped first clause fills only the nearest full conj verb; when a gapped conjunct attaches directly to the parallel argument, it inherits that argument's role and pairs its orphans onto non-subject slots; unmatched prepositional remnants become obliques, bare verbal remnants match only same-mood clausal slots, and adverbs fill no slot.
- **Recorded examples**:
  - *Inferno* 11:36 `ruine, incendi e tollette dannose;`  
  Token `36.1` **`ruine`** (lemma=`ruina`, pos=`noun`, deprel=`conj`) — Served tuple: `35.4 danno(subj=[Morte per forza e ferute dogliose] (34.1), subj=[ruine, incendi e tollette dannose] (36.1), obl:in=[prossimo] (35.2), obl:in=[suo avere] (35.8))`
  - *Inferno* 14:26 `e quella men che giacëa al tormento,`  
  Token `26.2` **`quella`** (lemma=`quello`, pos=`pronoun`, deprel=`conj`, case=`nominative`) — Served tuple: `25.5 era(subj=[Quella che giva 'ntorno] (25.1), subj=[quella men che giacëa al tormento] (26.2), attr=molta (25.7))`

#### Rule `D16`: `gapped_remnant_case_claim`

- **Category**: `derivation` | **Corpus Firing Count**: **8** occurrences | **Change in Violations When Disabled**: 4 violations
- **Formal Condition**: `single slot: ablative or locative -> obl, otherwise unique matching subj, obj or iobj`
- **Specification**: Before D15 falls back to word-order pairing on gapped remnants, consult single-pronoun case slots: assign prepositionless ablative or locative pronouns (such as 'teco' = 'with you') directly to bare obl, and let nominative, accusative, or dative pronouns claim a core slot (subj, obj, or iobj) whenever exactly one compatible slot remains open.
- **Recorded examples**:
  - *Inferno* 19:114 `se non ch'elli uno, e voi ne orate cento?`  
  Token `114.4` **`elli`** (lemma=`egli`, pos=`pronoun`, deprel=`advcl`, case=`nominative`) — Served tuple: `114.9 orate(subj=[elli] (114.4), subj=[voi] (114.7), obj=[uno] (114.5), obj=[cento] (114.10), obl=ne (114.8))`
  - *Inferno* 25:91 `Elli 'l serpente e quei lui riguardava;`  
  Token `91.1` **`Elli`** (lemma=`elli`, pos=`pronoun`, deprel=`root`, case=`nominative`) — Served tuple: `91.7 riguardava(subj=[Elli] (91.1), subj=[quei] (91.5), obj=['l serpente e quei] (91.3), obj=[lui] (91.6))`

---

## Part 2: Subject Resolution & Cross-Layer Normalization

Bridge purely mechanical derivation and curated human reading: license valid concrete subject resolutions where syntax alone leaves an implicit or controlled slot, and normalize equivalent nominal coordinates and Italian preposition variants.

### 2.1 Pro-Drop, Control & Participial Subject Resolution

Curated annotations often name the concrete in-unit subject of a finite pro-drop verb (S1), a controlled non-finite complement or adverbial clause (S2), or an adnominal participle/relative clause (S3), and drop mechanically inherited coordinate subjects when person/number morphology shows a subject shift (S4).

#### Rule `S1`: `pro_drop_referent_resolution`

- **Category**: `subject_authority` | **Corpus Firing Count**: **358** occurrences | **Change in Violations When Disabled**: 716 violations
- **Formal Condition**: `derived subj == (0, 0) licensed to resolve to concrete in-unit nominal/pronoun unless subject_agreement == 'disagree'`
- **Specification**: When mechanical derivation yields a finite pro-drop null subject subj=(0, 0) (via D14), S1 licenses the accepted annotation to leave it omitted/null or to resolve it to a concrete nominal or pronoun token in the same parse unit, provided that token is not a function word (such as mark, det, or advmod) and does not clash in person or number agreement with the finite verb.
- **Recorded examples**:
  - *Inferno* 1:121 `A le quai poi se tu vorrai salire,`  
  Token `121.8` **`salire`** (lemma=`salire`, pos=`verb`, deprel=`advcl`) — Served tuple: `121.8 salire(subj=[tu] (121.6), obl:a=[le quai] (121.3))`
  - *Inferno* 2:63 `sì nel cammin, che vòlt' è per paura;`  
  Token `63.5` **`vòlt'`** (lemma=`volgere`, pos=`verb`, deprel=`advcl`) — Served tuple: `63.5 vòlt'(subj=[l'amico mio] (61.2), obl:in=[cammin] (63.3), obl:per=[paura] (63.8))`

#### Rule `S2`: `non_finite_control_resolution`

- **Category**: `subject_authority` | **Corpus Firing Count**: **580** occurrences | **Change in Violations When Disabled**: 1,557 violations
- **Formal Condition**: `non-finite xcomp/advcl/ccomp inherits controller from matrix {subj, obj, iobj, obl, +pronoun}`
- **Specification**: Non-finite predicates (infinitives, gerunds, adverbial participles in xcomp, advcl, or ccomp) normally carry no overt subject child and receive no D14 pro-drop slot. S2 walks upward through governing matrix predicates to collect potential controllers (matrix subj, obj, iobj, obliques, and fused verb+pronoun hosts) and licenses a curated subject matching any reachable controller (or equivalent under N1/N2, or left open when the matrix controller itself is an unresolved null subject).
- **Recorded examples**:
  - *Inferno* 1:23 `uscito fuor del pelago a la riva,`  
  Token `23.1` **`uscito`** (lemma=`uscire`, pos=`verb`, deprel=`advcl`) — Served tuple: `23.1 uscito(subj=che (22.4), obl:con=[lena affannata] (22.6), obl:di=[pelago] (23.4), obl:a=[la riva] (23.7))`
  - *Inferno* 1:26 `si volse a retro a rimirar lo passo`  
  Token `26.6` **`rimirar`** (lemma=`rimirare`, pos=`verb`, deprel=`xcomp`) — Served tuple: `26.6 rimirar(subj=[l'animo mio] (25.3), obj=[lo passo] (26.8))`

#### Rule `S3`: `adnominal_participle_subject`

- **Category**: `subject_authority` | **Corpus Firing Count**: **151** occurrences | **Change in Violations When Disabled**: 208 violations
- **Formal Condition**: `deprel in {acl, acl:relcl} -> modified head nominal or co-indexed relative pronoun`
- **Specification**: For an adnominal clause or participial modifier attached to a noun via acl or acl:relcl (looking through a D3-promoted copula back to its nonverbal host), S3 licenses resolving an unexpressed subject to the modified head noun itself ('le sue spalle vestite...' -> subj=spalle) or to a co-indexed relative pronoun serving that antecedent.
- **Recorded examples**:
  - *Inferno* 1:17 `vestite già de' raggi del pianeta`  
  Token `17.1` **`vestite`** (lemma=`vestire`, pos=`adjective`, deprel=`acl`) — Served tuple: `17.1 vestite(subj=[le sue spalle] (16.8), obl:di=[raggi del pianeta] (17.4))`
  - *Inferno* 2:128 `chinati e chiusi, poi che 'l sol li 'mbianca,`  
  Token `128.1` **`chinati`** (lemma=`chinare`, pos=`adjective`, deprel=`acl`) — Served tuple: `128.1 chinati(subj=[Quali fioretti dal notturno gelo] (127.2), obl=[notturno gelo] (127.5))`

#### Rule `S4`: `coordinate_agreement_override`

- **Category**: `subject_authority` | **Corpus Firing Count**: **234** occurrences | **Change in Violations When Disabled**: 398 violations
- **Formal Condition**: `subject_agreement == 'disagree' or donor_predicate_disagrees -> drop D13 inherited subj`
- **Specification**: Coordinated clauses in Dante frequently switch grammatical person or number mid-sentence without repeating a pronoun ('e cominciommi a dir [3sg] ... e temo [1sg]' at Inferno 2:56–64). When D13 mechanically propagates an earlier subject onto a conj verb whose person/number clashes with that subject or with the donor verb, S4 cancels the inherited subject and licenses a null/omitted subject (or keeps the citation if only the donor verb clashed while the target verb agrees).
- **Recorded examples**:
  - *Inferno* 2:56 `e cominciommi a dir soave e piana,`  
  Token `56.2` **`cominciommi`** (lemma=`cominciare+mi`, pos=`verb+pronoun`, deprel=`conj`, case=`dative`) — Served tuple: `56.2 cominciommi(subj=∅, iobj=[+mi] (56.2), xcomp=dir (56.4))`
  - *Inferno* 2:64 `e temo che non sia già sì smarrito,`  
  Token `64.2` **`temo`** (lemma=`temere`, pos=`verb`, deprel=`conj`) — Served tuple: `64.2 temo(subj=∅, ccomp=smarrito (64.8))`

### 2.2 Cross-Layer Span & Preposition Normalization

Two valid analyses may cite different tokens inside the same coordinated/appositive phrase (N1) or inside a noun phrase whose NP-layer head differs from its UD attachment point (N2). N3 tracks and normalizes stacked multi-word prepositions (`in su`), while N4 maps articulated and archaic Dantean prepositions (`nel`, `pel`, `sanza`, `inver'`) onto canonical lemmas.

#### Rule `N1`: `coordination_head_collapse`

- **Category**: `normalization` | **Corpus Firing Count**: **503** occurrences | **Change in Violations When Disabled**: 7 violations
- **Formal Condition**: `walk {conj, appos, flat, compound} within nominal domain to coordination head`
- **Specification**: During comparison between accepted and derived arguments, walk nominal coordination (conj), apposition (appos, renaming the same referent), headless multi-word names (flat, e.g., 'Vanni Fucci'), and compounds (compound) back to the opening nominal head — without crossing from a nominal argument into a clausal verb chain — so citing a coordinated or appositive member matches citing the head.
- **Recorded examples**:
  - *Inferno* 1:68 `e li parenti miei furon lombardi,`  
  Token `68.6` **`lombardi`** (lemma=`lombardo`, pos=`adjective`, deprel=`conj`) — Served tuple: `68.5 furon(subj=[li parenti miei] (68.3), attr=[lombardi] (68.6))`
  - *Inferno* 1:86 `tu se' solo colui da cu' io tolsi`  
  Token `86.4` **`colui`** (lemma=`colui`, pos=`pronoun`, deprel=`conj`, case=`nominative`) — Served tuple: `86.2 se'(subj=[tu] (86.1), attr=[colui] (86.4))`

#### Rule `N2`: `np_head_equivalence`

- **Category**: `normalization` | **Corpus Firing Count**: **3** occurrences | **Change in Violations When Disabled**: 3 violations
- **Formal Condition**: `both citations in [start, end] and one equals NPSpan.head`
- **Specification**: In quantified or complex noun phrases, the syntactic token attached in UD can occasionally differ from the semantic/phrasal head recorded in the nominal-span (np) layer on the same verse. N2 treats two distinct token coordinates in the same role as equivalent if and only if both lie inside one NP span on that line and at least one of them is that span's declared head.
- **Recorded examples**:
  - *Purgatorio* 30:25 `e la faccia del sol nascere ombrata,`  
  Token `25.5` **`sol`** (lemma=`sole`, pos=`noun`, deprel=`nmod`) — Served tuple: `25.6 nascere(subj=[sol nascere] (25.5))`
  - *Purgatorio* 31:131 `ne li atti, l'altre tre si fero avanti,`  
  Token `131.6` **`tre`** (lemma=`tre`, pos=`numeral`, deprel=`nummod`) — Served tuple: `132.1 danzando(subj=[l'altre tre] (131.6), obl:a=[loro angelico caribo] (132.5))`

#### Rule `N3`: `multiword_preposition_stack`

- **Category**: `normalization` | **Corpus Firing Count**: **158** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `first case marker has a fixed child -> record event only`
- **Specification**: Track and normalize multi-word prepositions such as 'in su' or ''n su' (Inferno 4:7), which UD analyzes by attaching the first word to the noun as case and the second word to the first as a grammaticalized fixed dependent: N3 records fixed children on the leading case marker during derivation (while D8 still extracts the leading lemma) and resolves citations placed on the preposition stack onto its nominal during comparison.
- **Recorded examples**:
  - *Inferno* 4:7 `Vero è che 'n su la proda mi trovai`  
  Token `7.4` **`'n`** (lemma=`in`, pos=`preposition`, deprel=`case`)
  - *Inferno* 8:82 `Io vidi più di mille in su le porte`  
  Token `82.6` **`in`** (lemma=`in`, pos=`preposition`, deprel=`case`)

#### Rule `N4`: `preposition_lemma_canonicalization`

- **Category**: `normalization` | **Corpus Firing Count**: **1,409** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `articulated/archaic prepositions (nel->in, pel->per, sanza->senza, fra->tra, inver'->verso)`
- **Specification**: Canonicalize Dante's articulated preposition-article contractions ('nel' = in+il -> 'in', 'pel' -> 'per') and archaic or poetic variants ('sanza' -> 'senza', 'fra' -> 'tra', 'inver'' -> 'verso') onto standard Italian preposition lemmas when forming obl:<lemma> roles, counting every compound or normalized spelling.
- **Recorded examples**:
  - *Inferno* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.1` **`Nel`** (lemma=`in+il`, pos=`preposition+article`, deprel=`case`)
  - *Inferno* 1:6 `che nel pensier rinova la paura!`  
  Token `6.2` **`nel`** (lemma=`in+il`, pos=`preposition+article`, deprel=`case`)

---

## Part 3: Structural Integrity & Admissibility Gates

Enforce hard and structural invariants on every accepted skeleton row within its parse unit before evaluating any difference against mechanical derivation.

### 3.1 Coordinate, Slot & Dual-Role Invariants

Verify token coordinates, word forms, and predicate-only clausal targets (V1); check that core and oblique arguments cite valid nominal heads, pronouns, predicates, or supported adverbs (V2); forbid one argument token from filling two roles of the same predicate (V3) unless it is a multi-pronoun fusion like `porsila` (V4); and forbid reflexive voice clitics as subjects (V5).

#### Rule `V1`: `token_and_clausal_integrity`

- **Category**: `integrity` | **Corpus Firing Count**: **17,628** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `in-unit bounds & word match; (0,0) only for subj/empty; arg==pred only for verb+pronoun; ccomp/xcomp in preds`
- **Specification**: Hard structural gate on every accepted row: empty-line token-0 sentinels cannot coexist with predicates on the same line; predicate coordinates must lie in range and match the verse's surface word; duplicate rows are forbidden; an argument may cite its own predicate token only when morphology marks a fused verb+pronoun; (0, 0) is reserved for subj or empty roles; every non-null argument must lie inside the parse unit; and every xcomp or ccomp target must itself be a predicate in the unit.
- **Recorded examples**:
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.2` **`ritrovai`** (lemma=`ritrovare`, pos=`verb`, deprel=`root`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:3 `ché la diritta via era smarrita.`  
  Token `3.6` **`smarrita`** (lemma=`smarrire`, pos=`verb`, deprel=`advcl`) — Served tuple: `3.6 smarrita(subj=[la diritta via] (3.4))`

#### Rule `V2`: `nominal_and_adverbial_admissibility`

- **Category**: `membership` | **Corpus Firing Count**: **28,206** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `arg in NP_heads | pronouns | predicates | adverbial_obl | ARG_DEPRELS`
- **Specification**: Check that every non-null core or oblique argument (skipping attr, xcomp, and ccomp) cites an admissible participant token: an NP-layer head, a pronoun, a predicate, a UD argument dependent, an adverb when filling obl/obl:<lemma>, a self-cited verb+pronoun fusion, a link resolvable through an auxiliary or nominal coordination head, or a non-conjunction pronoun/adjective/adverb parked in the predicate's mark slot.
- **Recorded examples**:
  - *Inferno* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### Rule `V3`: `single_role_per_argument_gate`

- **Category**: `dual_role` | **Corpus Firing Count**: **32,959** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `|roles(pred, arg)| <= 1 unless licensed by V4 multi-slot fused clitic`
- **Specification**: Self-consistency gate forbidding a single argument token coordinate from simultaneously filling two different roles (such as both subj and obj) of the same predicate, unless explicitly licensed as a multi-pronoun fusion by V4.
- **Recorded examples**:
  - *Inferno* 1:1 `Nel mezzo del cammin di nostra vita`  
  Token `1.2` **`mezzo`** (lemma=`mezzo`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`
  - *Inferno* 1:2 `mi ritrovai per una selva oscura,`  
  Token `2.5` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`obl`) — Served tuple: `2.2 ritrovai(subj=∅, obl:in=[mezzo del cammin di nostra vita] (1.2), obl:per=[una selva oscura] (2.5))`

#### Rule `V4`: `multi_slot_fused_clitic_license`

- **Category**: `dual_role` | **Corpus Firing Count**: **3** occurrences | **Change in Violations When Disabled**: 3 violations
- **Formal Condition**: `multiple pronoun components + compatible role pair and slot evidence when available`
- **Specification**: Exception to V3 for single orthographic tokens containing two or more fused pronouns — such as 'porsila' (porre+si+la, dative+accusative -> iobj and obj at 111.1) or 'fermalvi' (fermare+lo+vi, accusative+locative -> obj and obl at 41.2). V4 requires at least two pronoun POS components and verifies that distinct case slots support the two roles (or, if case data is absent, allows obj paired with iobj or obl:a).
- **Recorded examples**:
  - *Inferno* 16:111 `porsila a lui aggroppata e ravvolta.`  
  Token `111.1` **`porsila`** (lemma=`porre+si+la`, pos=`verb+pronoun+pronoun`, deprel=`root`, case=`dative+accusative`) — Served tuple: `111.1 porsila(subj=∅, obj=[+la] (111.1), obj=aggroppata (111.4), iobj=[+si] (111.1), obl:a=[lui] (111.3))`
  - *Paradiso* 5:41 `e fermalvi entro; ché non fa scïenza,`  
  Token `41.2` **`fermalvi`** (lemma=`fermare+lo+vi`, pos=`verb+pronoun+pronoun`, deprel=`conj`, case=`accusative+locative`) — Served tuple: `41.2 fermalvi(subj=∅, obj=[+lo] (41.2), obl=[+vi] (41.2))`

#### Rule `V5`: `reflexive_clitic_subject_gate`

- **Category**: `membership` | **Corpus Firing Count**: **11,766** occurrences | **Change in Violations When Disabled**: 0 violations
- **Formal Condition**: `overt subject + expl prefix + (missing case table or reflexive prefix) -> violation`
- **Specification**: Forbid citing a reflexive clitic token (attached in UD as expl, expl:pass, or expl:impers with a reflexive case slot, such as 'mi', 'ti', or passive/impersonal 'si') as an overt grammatical subject; if no case table is provided, reject all expl-prefixed tokens as subjects.
- **Recorded examples**:
  - *Inferno* 1:3 `ché la diritta via era smarrita.`  
  Token `3.4` **`via`** (lemma=`via`, pos=`noun`, deprel=`nsubj:pass`) — Served tuple: `3.6 smarrita(subj=[la diritta via] (3.4))`
  - *Inferno* 1:5 `esta selva selvaggia e aspra e forte`  
  Token `5.2` **`selva`** (lemma=`selva`, pos=`noun`, deprel=`nsubj`) — Served tuple: `4.6 era(subj=[esta selva selvaggia e aspra e forte] (5.2), attr=qual (4.5))`

---

## Master Rule Index

| ID | Name | Category | Section | Firing Count | Change in Violations When Disabled | Verified Sample | Summary |
| :--- | :--- | :--- | :---: | ---: | ---: | :--- | :--- |
| `D1` | `clause_head_predicate` | `derivation` | 1.1 | 14,500 | 2,283 | `inferno 1:2.2` | Admit any token bearing a UD clause-head relation (main root, clausal complement ccomp/xcomp, clausal subject csubj/csubj:pass, adverbial clause advcl, adnominal/relative clause acl/acl:relcl, or side-by-side parataxis) as a predicate once it passes filters D5 and D4; if the token is a nonverbal host with promoted copula verbs from D3, admit those copula verbs instead. |
| `D2` | `verb_with_argument_predicate` | `derivation` | 1.1 | 12 | 12 | `inferno 5:137.8` | After the first coordination pass, promote any remaining lexical verb (excluding auxiliary aux/aux:pass and copula cop tokens) that directly governs at least one argument dependent, even when UD attached the verb itself under a non-clausal relation such as conj or an elliptical orphan. |
| `D3` | `copular_verb_promotion` | `derivation` | 1.1 | 1,473 | 3,485 | `inferno 1:4.6` | In UD, a copular clause like 'è cosa dura' makes the noun or adjective ('cosa') the head and hangs the verb 'essere' ('è') under it as cop. D3 reverses this for the skeleton: promote each verbal cop of a nonverbal host to predicate status, record the nonverbal host as its attr argument, redirect incoming clausal links and shared dependents to the last copula in text order, and let a copula's own subject override the host's subject. |
| `D4` | `secondary_xcomp_filter` | `derivation` | 1.1 | 509 | 511 | `inferno 1:51.7` | UD uses xcomp both for controlled verb clauses ('fé ... viver') and for bare secondary-predicate adjectives or nouns ('viver grame' = 'live miserable'). When an xcomp token is nonverbal (or untagged) and governs no argument or auxiliary/copula children of its own, D4 blocks it from becoming a separate predicate so D7 can attach it simply as attr on the governing verb. |
| `D5` | `connective_and_orphan_filter` | `derivation` | 1.1 | 11 | 1 | `inferno 19:114.4` | Filter out two non-predicates that can occupy clause-head positions in UD: pure conjunctions without argument children, and nonverbal (or untagged) tokens that UD promoted to stand for a verbless gapped clause governing orphan remnants (such as 'elli' in 'elli [orate] uno' at Inferno 19:114, whose remnants D15 later pairs onto the full verb). |
| `D6` | `coordinate_predicate_promotion` | `derivation` | 1.1 | 2,995 | 415 | `inferno 1:9.1` | In UD, coordinated clauses ('guardai ... e vidi') attach the second and later predicates to the first via conj. D6 walks conj chains back to an admitted predicate, copular host, or clause head and promotes eligible conjuncts (excluding pure conjunctions, verbless gapped conjuncts with orphan children, and bare nonverbs lacking argument/auxiliary children; the post-D2 pass restricts promotion to person-marked finite verbs). |
| `D7` | `core_and_clausal_arguments` | `derivation` | 1.2 | 19,797 | 11,804 | `inferno 1:3.4` | Map core and clausal UD dependents onto skeleton roles: merge active, passive, and clausal subjects (nsubj, nsubj:pass, csubj, csubj:pass) into subj; keep obj and iobj (subject to D12 case check) and legacy attr; and after redirecting clausal targets to promoted copulas via D3, keep xcomp/ccomp when the target is in the unit's predicate set or demote non-predicate targets from xcomp to attr and from ccomp to obj. |
| `D8` | `prepositional_oblique_qualification` | `derivation` | 1.2 | 9,226 | 9,227 | `inferno 1:1.2` | Turn UD oblique dependents (obl and passive agent obl:agent) into preposition-qualified skeleton roles: inspect the oblique token's earliest preposition child (deprel=case), take its base lemma before '+' (e.g., articulated 'Nel' = 'in+il' -> 'in') normalized via N4 to produce obl:<lemma> (such as obl:in or obl:per), or emit bare obl when no case preposition is attached. |
| `D9` | `auxiliary_stranded_arguments` | `derivation` | 1.2 | 2 | 2 | `inferno 16:105.4` | For a lexical predicate outside D3 copula promotion, recover non-subject arguments that poetic word order or upstream parsing stranded on an auxiliary/copula child (aux, aux:pass, cop) whenever the main verb does not already have that relation, and record any inverted nonverbal cop dependent as attr. |
| `D10` | `fused_enclitic_arguments` | `derivation` | 1.2 | 402 | 403 | `inferno 1:59.2` | Extract arguments from unstressed pronouns fused directly onto the end of a verb ('Rispuosemi' = rispondere+mi, 'venendomi' = venire+mi) or onto an unpromoted auxiliary serving the verb ('averlo visto'). Because the verb and pronoun share one token coordinate, D10 reads the token's pronoun case slots (accusative -> obj, dative -> iobj, ablative/locative -> obl) and cites that verb or auxiliary token itself. |
| `D11` | `expletive_clitic_participants` | `derivation` | 1.2 | 46 | 46 | `inferno 3:118.2` | UD groups inherent reflexive markers ('mi ritrovai'), passive/impersonal 'si', and fused clitic clusters like 'sen' (si+ne in 'sen vanno') under expl, expl:pass, or expl:impers. D11 checks their pronoun case slots: reflexive and vocative slots add no argument, while each non-reflexive participant slot (such as ablative '+ne' = 'from there' -> obl) adds an explicit argument. |
| `D12` | `case_corroborated_clitic_role` | `derivation` | 1.2 | 0 | 0 | `-` | Safety cross-check for single-pronoun object clitics: if a token carries a single pronoun case slot that contradicts its dependency object label, switch obj with a dative slot to iobj or iobj with an accusative slot to obj (multi-pronoun fused tokens bypass this rule; 0 conflicts remain in the accepted corpus). |
| `D13` | `coordinate_subject_inheritance` | `derivation` | 1.3 | 1,110 | 0 | `inferno 1:24.8` | In coordinated verb sequences ('si volge ... e guata'), UD attaches the overt subject only to an earlier verb while chaining later verbs via conj. When a coordinated verb lacks its own subject, is not introduced by a subordinating mark, and is not impersonal, D13 inherits the overt subject from the nearest earlier sibling conjunct or coordination head (stopping at any mark boundary, or at a nonverbal donor when there is no coordinating conjunction cc). |
| `D14` | `finite_pro_drop_subject` | `derivation` | 1.3 | 4,104 | 92 | `inferno 1:2.2` | Italian is a pro-drop language that routinely omits subject pronouns ('mi ritrovai' = '[I] found myself') because person and number are inflected on the finite verb. When a predicate still has no overt or D13-inherited subject, D14 assigns an explicit implicit subject subj=(0, 0) (shown as subj=∅) whenever the predicate itself or an attached aux/cop carries a morphological person feature. |
| `D15` | `gapped_conjunct_remnants` | `derivation` | 1.3 | 25 | 34 | `inferno 11:36.1` | Recover participants from coordinated clauses that omit a repeated verb (gapping, represented in UD by a conj remnant governing orphan dependents). D15 pairs those remnants onto the full predicate's argument slots a second time — matching prepositional obliques first and queuing null pro-drop ∅ slots behind overt slots. In backward gapping (Inferno 25:91 'Elli 'l serpente e quei lui riguardava'), the gapped first clause fills only the nearest full conj verb; when a gapped conjunct attaches directly to the parallel argument, it inherits that argument's role and pairs its orphans onto non-subject slots; unmatched prepositional remnants become obliques, bare verbal remnants match only same-mood clausal slots, and adverbs fill no slot. |
| `D16` | `gapped_remnant_case_claim` | `derivation` | 1.3 | 8 | 4 | `inferno 19:114.4` | Before D15 falls back to word-order pairing on gapped remnants, consult single-pronoun case slots: assign prepositionless ablative or locative pronouns (such as 'teco' = 'with you') directly to bare obl, and let nominative, accusative, or dative pronouns claim a core slot (subj, obj, or iobj) whenever exactly one compatible slot remains open. |
| `S1` | `pro_drop_referent_resolution` | `subject_authority` | 2.1 | 358 | 716 | `inferno 1:121.8` | When mechanical derivation yields a finite pro-drop null subject subj=(0, 0) (via D14), S1 licenses the accepted annotation to leave it omitted/null or to resolve it to a concrete nominal or pronoun token in the same parse unit, provided that token is not a function word (such as mark, det, or advmod) and does not clash in person or number agreement with the finite verb. |
| `S2` | `non_finite_control_resolution` | `subject_authority` | 2.1 | 580 | 1,557 | `inferno 1:23.1` | Non-finite predicates (infinitives, gerunds, adverbial participles in xcomp, advcl, or ccomp) normally carry no overt subject child and receive no D14 pro-drop slot. S2 walks upward through governing matrix predicates to collect potential controllers (matrix subj, obj, iobj, obliques, and fused verb+pronoun hosts) and licenses a curated subject matching any reachable controller (or equivalent under N1/N2, or left open when the matrix controller itself is an unresolved null subject). |
| `S3` | `adnominal_participle_subject` | `subject_authority` | 2.1 | 151 | 208 | `inferno 1:17.1` | For an adnominal clause or participial modifier attached to a noun via acl or acl:relcl (looking through a D3-promoted copula back to its nonverbal host), S3 licenses resolving an unexpressed subject to the modified head noun itself ('le sue spalle vestite...' -> subj=spalle) or to a co-indexed relative pronoun serving that antecedent. |
| `S4` | `coordinate_agreement_override` | `subject_authority` | 2.1 | 234 | 398 | `inferno 2:56.2` | Coordinated clauses in Dante frequently switch grammatical person or number mid-sentence without repeating a pronoun ('e cominciommi a dir [3sg] ... e temo [1sg]' at Inferno 2:56–64). When D13 mechanically propagates an earlier subject onto a conj verb whose person/number clashes with that subject or with the donor verb, S4 cancels the inherited subject and licenses a null/omitted subject (or keeps the citation if only the donor verb clashed while the target verb agrees). |
| `N1` | `coordination_head_collapse` | `normalization` | 2.2 | 503 | 7 | `inferno 1:68.6` | During comparison between accepted and derived arguments, walk nominal coordination (conj), apposition (appos, renaming the same referent), headless multi-word names (flat, e.g., 'Vanni Fucci'), and compounds (compound) back to the opening nominal head — without crossing from a nominal argument into a clausal verb chain — so citing a coordinated or appositive member matches citing the head. |
| `N2` | `np_head_equivalence` | `normalization` | 2.2 | 3 | 3 | `purgatorio 30:25.5` | In quantified or complex noun phrases, the syntactic token attached in UD can occasionally differ from the semantic/phrasal head recorded in the nominal-span (np) layer on the same verse. N2 treats two distinct token coordinates in the same role as equivalent if and only if both lie inside one NP span on that line and at least one of them is that span's declared head. |
| `N3` | `multiword_preposition_stack` | `normalization` | 2.2 | 158 | 0 | `inferno 4:7.4` | Track and normalize multi-word prepositions such as 'in su' or ''n su' (Inferno 4:7), which UD analyzes by attaching the first word to the noun as case and the second word to the first as a grammaticalized fixed dependent: N3 records fixed children on the leading case marker during derivation (while D8 still extracts the leading lemma) and resolves citations placed on the preposition stack onto its nominal during comparison. |
| `N4` | `preposition_lemma_canonicalization` | `normalization` | 2.2 | 1,409 | 0 | `inferno 1:1.1` | Canonicalize Dante's articulated preposition-article contractions ('nel' = in+il -> 'in', 'pel' -> 'per') and archaic or poetic variants ('sanza' -> 'senza', 'fra' -> 'tra', 'inver'' -> 'verso') onto standard Italian preposition lemmas when forming obl:<lemma> roles, counting every compound or normalized spelling. |
| `V1` | `token_and_clausal_integrity` | `integrity` | 3.1 | 17,628 | 0 | `inferno 1:2.2` | Hard structural gate on every accepted row: empty-line token-0 sentinels cannot coexist with predicates on the same line; predicate coordinates must lie in range and match the verse's surface word; duplicate rows are forbidden; an argument may cite its own predicate token only when morphology marks a fused verb+pronoun; (0, 0) is reserved for subj or empty roles; every non-null argument must lie inside the parse unit; and every xcomp or ccomp target must itself be a predicate in the unit. |
| `V2` | `nominal_and_adverbial_admissibility` | `membership` | 3.1 | 28,206 | 0 | `inferno 1:1.2` | Check that every non-null core or oblique argument (skipping attr, xcomp, and ccomp) cites an admissible participant token: an NP-layer head, a pronoun, a predicate, a UD argument dependent, an adverb when filling obl/obl:<lemma>, a self-cited verb+pronoun fusion, a link resolvable through an auxiliary or nominal coordination head, or a non-conjunction pronoun/adjective/adverb parked in the predicate's mark slot. |
| `V3` | `single_role_per_argument_gate` | `dual_role` | 3.1 | 32,959 | 0 | `inferno 1:1.2` | Self-consistency gate forbidding a single argument token coordinate from simultaneously filling two different roles (such as both subj and obj) of the same predicate, unless explicitly licensed as a multi-pronoun fusion by V4. |
| `V4` | `multi_slot_fused_clitic_license` | `dual_role` | 3.1 | 3 | 3 | `inferno 16:111.1` | Exception to V3 for single orthographic tokens containing two or more fused pronouns — such as 'porsila' (porre+si+la, dative+accusative -> iobj and obj at 111.1) or 'fermalvi' (fermare+lo+vi, accusative+locative -> obj and obl at 41.2). V4 requires at least two pronoun POS components and verifies that distinct case slots support the two roles (or, if case data is absent, allows obj paired with iobj or obl:a). |
| `V5` | `reflexive_clitic_subject_gate` | `membership` | 3.1 | 11,766 | 0 | `inferno 1:3.4` | Forbid citing a reflexive clitic token (attached in UD as expl, expl:pass, or expl:impers with a reflexive case slot, such as 'mi', 'ti', or passive/impersonal 'si') as an overt grammatical subject; if no case table is provided, reject all expl-prefixed tokens as subjects. |
