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
