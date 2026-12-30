# Form, scope and reference

[Case index](README.md) · [Related history](../INVENTORY.md#form-scope-and-reference)

## PIT-001

### A noun that resembles a finite verb

Historical Italian · [Purg. 33:36.7](../../annotations/purgatorio/33.jsonl) · *suppe*

> che vendetta di Dio non teme suppe.

**Possible misreading** — Read *suppe* as a past form of *supporre*.

**Diagnosis** — *Teme* already has *vendetta* as subject and takes the final noun as object.

**Accepted analysis** — Use the feminine plural noun *suppa*, with *suppe* as `obj` of 36.6.

**Review** — Find the finite governor. Check noun coverage and remove any spurious predicate.

[M:1,4,9,16,17,18,20,22,23,24,25,31,33,34,36,39,41,47,48,49,76,j](../history/morph/CORRECTIONS.md) · [C:5,8,15,17,18,19,21,29,33,37](../history/case/CORRECTIONS.md) · [D:9,28](../history/dep/CORRECTIONS.md) · [P:2,8,12,13,14,15,18,24,25,26,27,28,31](../history/np/CORRECTIONS.md) · [S:4,22](../history/skel/CORRECTIONS.md)

## PIT-002

### Person on a gerund

General · [Inf. 1:59.2](../../annotations/inferno/01.jsonl) · *venendomi*

> che, venendomi 'ncontro, a poco a poco

**Possible misreading** — Assign first person to *venendomi* because it ends in *mi*.

**Diagnosis** — The person belongs to the clitic. The host is a gerund.

**Accepted analysis** — Keep *venire+mi* without verbal person. The dative slot supplies `iobj` on the same token.

**Review** — Split the lemma and POS in parallel. Check the bound span and the self-reference.

[M:3,5,7,10,46,50,51,52,53,56,57,58,59,60,61,62,64,65,66,67,68,69,70,71,72,73,74,75,a,b,c,d,e,f,g,i](../history/morph/CORRECTIONS.md) · [C:7](../history/case/CORRECTIONS.md) · [P:6](../history/np/CORRECTIONS.md)

## PIT-003

### Two pronouns in one syllable

Historical Italian · [Inf. 10:23.2](../../annotations/inferno/10.jsonl) · *ten*

> vivo ten vai così parlando onesto,

**Possible misreading** — Give *ten* one undifferentiated case.

**Diagnosis** — The contraction contains *ti* and *ne*. A reflexive and an oblique have different effects on the predicate.

**Accepted analysis** — Keep *ti+ne* with reflexive then ablative. *Vai* cites 23.2 as `obl`.

**Review** — Count pronoun components. Match each span to its lemma and each participant to its role.

[M:2,8,43,44,45](../history/morph/CORRECTIONS.md) · [C:4,9,14](../history/case/CORRECTIONS.md) · [D:20](../history/dep/CORRECTIONS.md) · [P:4,7,9,20](../history/np/CORRECTIONS.md)

## PIT-004

### Relative subject or connective

General · [Inf. 1:20.1](../../annotations/inferno/01.jsonl) · *che*

> che nel lago del cor m'era durata

**Possible misreading** — Read *che* as a conjunction introducing a clause.

**Diagnosis** — The relative supplies the subject of *durata*. The auxiliary *era* carries finiteness.

**Accepted analysis** — Use a nominative relative pronoun with `nsubj` to 20.8. Keep *era* as `aux`.

**Review** — Find the missing role inside the clause. Check the case slot and the predicate citation.

[M:12,13,14,32,54,55,63](../history/morph/CORRECTIONS.md) · [C:11,12,13,30,32](../history/case/CORRECTIONS.md) · [D:5,11,12,13,41,61](../history/dep/CORRECTIONS.md) · [P:11](../history/np/CORRECTIONS.md) · [S:6,7,8,36](../history/skel/CORRECTIONS.md)

## PIT-005

### An adjective divided from its noun by the verse boundary

Dante-specific · [Par. 26:10.7](../../annotations/paradiso/26.jsonl) · *dia*

> perché la donna che per questa dia

**Possible misreading** — Take *dia* and *regïon* as two halves of one word, or add a noun phrase for *dia*.

**Diagnosis** — *Dia* is the adjective "divine", as in 14:34 and 23:107, and modifies *regïon* at 11.1. An ordinary nominal span cannot cross verses.

**Accepted analysis** — Read *dia* as the adjective *divo*. Its `amod` edge reaches 11.1, which heads its own span.

**Review** — Read the next verse. Look for the noun there before assuming a divided word or a coverage exception.

[M:5](../history/morph/CORRECTIONS.md) · [P:1,2,3,5,18](../history/np/CORRECTIONS.md) · [S:22](../history/skel/CORRECTIONS.md)

## PIT-006

### Passive or active perfect

General · [Inf. 1:3.6](../../annotations/inferno/01.jsonl) · *smarrita*

> ché la diritta via era smarrita.

**Possible misreading** — Treat *era* as a plain auxiliary and *via* as an active subject.

**Diagnosis** — *Via* is the patient of *smarrita*. The auxiliary and subject labels jointly mark passive voice.

**Accepted analysis** — Keep *via* as `nsubj:pass` and *era* as `aux:pass` under *smarrita*. The skeleton uses `subj`.

**Review** — Check the lexical participle, agreement and patient together. Look for an agent separately.

[M:11,h](../history/morph/CORRECTIONS.md) · [C:10](../history/case/CORRECTIONS.md) · [D:10,47](../history/dep/CORRECTIONS.md) · [P:10](../history/np/CORRECTIONS.md) · [S:5,43](../history/skel/CORRECTIONS.md)

## PIT-007

### A title inside a personal name

Historical Italian · [Inf. 15:30.5](../../annotations/inferno/15.jsonl) · *ser*

> rispuosi: «Siete voi qui, ser Brunetto?».

**Possible misreading** — Make *ser* the head or include it in the identifying name.

**Diagnosis** — The title modifies the addressee. Nominal coverage and the name boundary answer different questions.

**Accepted analysis** — Attach *ser* by `nmod` to *Brunetto* at 30.6. Keep the nested title span and the wider NP. Only 30.6 names Brunetto Latini.

**Review** — Distinguish bound title from apposition. Inspect the vocative and both span owners.

[M:39](../history/morph/CORRECTIONS.md) · [D:48](../history/dep/CORRECTIONS.md) · [P:31](../history/np/CORRECTIONS.md) · [S:43,44](../history/skel/CORRECTIONS.md)

## PIT-008

### An adjective with its own complement

General · [Par. 4:42.7](../../annotations/paradiso/04.jsonl) · *degno*

> ciò che fa poscia d'intelletto degno.

**Possible misreading** — Attach *intelletto* as a nominal modifier or directly to *fa*.

**Diagnosis** — The phrase headed by *degno* selects the oblique. Its presence matters for predicate selection.

**Accepted analysis** — Attach *intelletto* as `obl` to *degno*. Keep *degno* as `xcomp` of *fa* with its own `obl:di`.

**Review** — Follow the preposition to its nominal. Apply D4 before D7.

[M:38](../history/morph/CORRECTIONS.md) · [C:36](../history/case/CORRECTIONS.md) · [D:47](../history/dep/CORRECTIONS.md) · [P:30](../history/np/CORRECTIONS.md) · [S:43](../history/skel/CORRECTIONS.md)
