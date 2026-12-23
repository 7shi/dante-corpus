# Reviewing a passage in the Divine Comedy

Read the [accepted token records](../../annotations/) in the context of a
complete dependency unit. Each coordinate uses one-based verse and token
numbers within a canto. The [storage contract](../TOKEN_STORAGE.md)
defines how the views share a record. The [predicate specification](RULES.md)
covers the resulting argument structure. Use the [history index](../INVENTORY.md)
to trace a disputed reading to the original interventions.

## Where to look after an edit

| Change | Inspect on the token | Follow the change to |
| --- | --- | --- |
| Lemma, POS or inflection | Component order, host features, pronoun slots, note | Nominal coverage, dependency eligibility, agreement, clitics and mention boundaries |
| Pronoun case | Which participant each component denotes | Its governor, voice, direct or indirect object, oblique and possible controller |
| Relation or head | Old and new paths to the root, siblings and children | Both predicates, inherited subjects, nominal heads and every mention containing the moved token |
| Nominal span or head | Exact occurrence, bounds, nested spans | Dependency evidence for substantivization, argument admissibility and equivalent citations |
| Predicate argument | Role, coordinate, other roles at that coordinate | Underlying dependency, case, nominal span and the target predicate for clausal arguments |
| Entity | Beginning, inclusive end, type, category and canonical referent | All covered verses, outgoing dependency links and other uses of the same name |

A token can belong to a span owned elsewhere. Search incoming references
as well as fields on the edited record. A dependency head and a predicate
argument often point in opposite directions.

## Morphology

Keep the source word intact. Analyze contractions and fused forms on the
same token. Join POS components and lemma components with `+` in matching
order. Use [the morphology tables](../../dante_corpus/morph.py) for atomic
tags, mood and tense pairs, and feature values.

| Host | Features to check |
| --- | --- |
| Indicative, subjunctive, conditional or imperative | Person and number, no gender |
| Infinitive or gerund | No person, number, gender or tense |
| Participle | Number, no person, gender required except for present participles. Check present, past or future against the reading. |
| Nonverbal | No verbal mood or tense |

For a verb with a bound pronoun the inflection belongs to the verb.
Read each member of a compound tense separately. For a participle, inspect
its dependents and the noun it modifies before choosing between a verbal
clause, a modifier and a substantivized form. Preserve a justified
`FOREIGN` note. It relaxes the formal feature checks except atomic POS
membership. Token alignment and other validation still apply.

For *rispuos'*, check the subject before assigning person. The truncated
form can represent first or third person. Both take *rispondere* and the
indicative remote past. See the [pilot follow-up](../history/REVIEW_PILOT.md).

A name of a person, god, creature, place, work or family is a `proper noun`
with a capitalized lemma (*Dio*, *Virgilio*, *Roma*, *Galli* the family).
What names any member of a people, party or town is a `noun` with a
lowercase lemma, whatever the capital in the verse (*Franceschi*: `francesco`,
*Sanesi*: `sanese`), and so is a title or a common word used of one referent
(*Madonna*, *sole*, *chiesa*, and *Cesare* for any emperor in Paradiso VI.10
and 86). Latin words stay nouns under their Latin lemma (*Deus*, *Dominus*),
as do letters (*P*). The glossary depends on this: its lexicon covers nouns,
and names are glossed as entities.

## Pronoun slots

[Case scope](../../dante_corpus/case.py) counts POS components ending in
`pronoun`, including `relative pronoun`. Store one value per such component
in order. Omit the array when none qualify. The in-memory case row joins
values with `+`. A dependency called `case` identifies a marker on a nominal
and creates no pronoun slot by itself.

| Slot | Question for review |
| --- | --- |
| `nominative` | Does the pronoun supply a subject, including a coordinated subject? |
| `accusative` | Does it supply a direct object, possibly the understood subject of another verb? |
| `dative` | Is there a recipient, experiencer or other indirect participant? |
| `genitive` | Does the pronoun express possession or a partitive relation? |
| `ablative` | Does it express source, separation or another oblique relation? |
| `locative` | Does it locate the event or participant? |
| `vocative` | Is it used in direct address? |
| `reflexive` | Does it refer back to the subject, mark reciprocity or belong to the verb? |

Choose by clause and sense. Slot validation checks coverage, order,
spelling, arity and vocabulary. It cannot decide the intended participant.
For a relative, inspect the role inside the relative clause. For a
connective reading, reconsider the POS and remove any obsolete slot.
Use clitic lemmas for bound atonic forms, including `si+ne` for *sen*.
A fusion with a preposition takes the tonic form, as in `me+con`.
Check D10–D12 before assuming an `expl` contributes no argument.

## Dependencies

Store the head on the dependent. Use `root` exactly with `[0,0]`.
Every other head must lie in the parse unit. Follow each path to a root,
reject self-links and cycles, and investigate multiple roots in the
context of speech boundaries. The [dependency validator](../../dante_corpus/dep.py)
also checks the relation vocabulary and selected combinations with morphology.

- Attach a bound title to the name as `nmod`. Distinguish independent
  apposition and address. The name can itself bear `vocative`.
- Attach conjuncts to the first member and `cc` to its own conjunct.
  Look for an omitted predicate before using `orphan`. A coordinated
  subject can contribute to plural agreement without a second `nsubj`.
- For a nominal or adjectival predicate with *essere*, attach the copula
  to its host as `cop`. Use `xcomp` for secondary predication. Legacy
  dependency `attr` is readable but flagged. Skeleton `attr` remains valid.
- Distinguish a passive auxiliary and patient from an active compound
  tense. Inspect the subject, agreement and agent before selecting
  `aux:pass`, `nsubj:pass` or `obl:agent`.
- Attach a preposition to its nominal as `case`. Check the complement
  of an infinitive before treating a clause marker as a preposition.
  Resolve a nominal modifier against its noun and an oblique against
  its governing predicate.

A locative *dove* or *dov'* filling a place argument in a subordinate
clause takes `obl` on its predicate. Keep a reflexive marker without a
distinct participant as `expl` and omit it from the argument list. Check
for a stressed prepositional pronoun or a reciprocal reading first.

Case and dependency answer different questions. Keep `reflexive` for
a patient, beneficiary or reciprocal partner that refers back to the
subject. Record its actual role as `obj` or `iobj` in both dependency
and predicate views. Passive *si* takes `expl:pass` and contributes no
argument. See the [reflexive review](../history/REFLEXIVES.md).

## Nominal spans

An [ordinary NP](../../dante_corpus/np.py) is a contiguous source substring
within one verse. The head owns the span and must lie between its inclusive
bounds. Keep nested spans and distinguish repeated occurrences. A noun or
proper noun normally heads at least one span. Check the reason for
`NO_NP` or `CONT_NEXT` before treating a missing span as an error.
Standalone pronouns have no blanket coverage requirement.

A finite verb cannot head an ordinary NP. An infinitive used as its head
needs dependency evidence from a `det`, `det:poss`, `amod` or `nummod`
child. A substantivized participle can head a span while retaining verbal
morphology. For equivalent argument citations under N2, both positions
must fall in one span and one must be its head.

A bound pronoun has a single-token span on the host with explicit text
`+lemma`. Generate these from the aligned `pronoun` components of genuine
fusions. A reflexive can have this span even when it adds no argument.
Review historical simple-host exceptions separately.

## Entity mentions

The [mention validator](../../dante_corpus/entity.py) reads the whole canto.
Store a mention on its first token with an inclusive end that may fall on
a later verse. Recover its surface from the source. Use `proper` for a
name, `periphrasis` for an identifying description and `demonym` for a
name of origin. Classify the referent as `PERSON`, `DEITY`, `CREATURE`,
`PLACE`, `GROUP`, `ASTRONOMY`, `WORK` or `OTHER`.

Classify the expression in its verse before assigning a canonical name.
A conventional name can be lowercase, as with the celestial body *sole*
or the realm *inferno*. Distinguish the planet from the element in
Paradiso I (*terra* at 91 and 117 respectively). Keep names of origin
such as *lombardi* under `demonym` regardless of case.

Include an adjective when it identifies a specific origin, affiliation
or named referent. For example, *trentino* in Inferno XX.67 identifies
origin (`demonym`, Trentini) inside a description of the bishop. In
Paradiso XVIII.70, *giovïal* identifies the planet Giove (`proper`,
`ASTRONOMY`). Keep independently meaningful mentions inside a longer
span. A surname inside a full name need not be a separate mention.

A sung incipit can identify a work. Preserve a leading function word
when it belongs to the canonical title, as in *In exitu Isräel de Aegypto*
(Purgatorio II.46). Check that vocatives within the quotation attach
inside it. A quoted utterance alone does not establish a work title.

Use `periphrasis` for numbered divisions such as *secondo girone* and
descriptions such as *orribil sabbione* or *Figliuol di Dio*. Omit a bare
species or class noun even when the narrative gives it symbolic weight.
For example, Inferno I.32 introduces a *lonza*, while XVI.108 identifies
the beast by its distinctive coat (*la lonza a la pelle dipinta*).

Check for duplicate spans, leading prepositions and articles before names.
A role, possessive description or address alone may fail to identify an
entity. Choose one canonical referent in context and compare it with the
[catalog decisions](../../resources/entity/review.tsv). A spelling match alone
cannot settle an ambiguous name. For each covered token, follow its head.
More than one link leaving the span triggers review of the boundary and
parse. The token owning the mention need not be its syntactic head.

## Accepted examples

The [example tests](../../tests/test_annotation_guide.py) check these
coordinates and the corresponding spans, arguments and mentions.
The slot column uses the in-memory order. A dash means no case row.

| Canto | Position | Word | Lemma | POS | Slots | Relation | Head |
| --- | --- | --- | --- | --- | --- | --- | --- |
| inferno 1 | 1.3 | del | di+il | preposition+article | - | case | 1.4 |
| inferno 1 | 2.1 | mi | mi | pronoun | reflexive | expl | 2.2 |
| inferno 1 | 67.1 | Rispuosemi | rispondere+mi | verb+pronoun | dative | root | 0.0 |
| inferno 3 | 118.2 | sen | si+ne | pronoun+pronoun | reflexive+ablative | expl | 118.3 |
| inferno 15 | 30.5 | ser | ser | noun | - | nmod | 30.6 |
| inferno 15 | 30.6 | Brunetto | Brunetto | proper noun | - | vocative | 30.2 |
| paradiso 20 | 105.1 | quel | quello | pronoun | nominative | nsubj | 103.6 |
| paradiso 20 | 105.6 | quel | quello | pronoun | nominative | conj | 105.1 |

- At Inferno 1:67, *Rispuosemi* owns the span `+mi`. Its `iobj` cites
  67.1 itself. At Inferno 3:118, *sen* contributes both `+si` and `+ne`
  but *vanno* cites 118.2 only once, as `obl`.
- At Inferno 15:30, *ser* heads its own one-token NP. *Brunetto* heads
  the NP from 30.5 through 30.6. Only 30.6 names the person Brunetto Latini.
- At Paradiso 20:105, the first *quel* supplies the subject of *uscir*
  two verses earlier. The second *quel* joins the first. Follow both
  edges before changing the plural verb or adding a subject.

## Preview and verification

Use [EditSession](../../dante_corpus/editing.py) for a proposed change.
`preview()` works on a copy. Inspect `diff`, `violations` and `reviews`.
The diff shows the token records in the proposed JSONL file.
`changed` lists the views affected by those edits.

1. Repair morphology, case and dependency problems first. An issue there
   skips the remaining unit checks until the next preview.
2. For changed tokens the editor compares old and new derivations for
   whole predicate groups and synthetic clitic spans. It updates an
   untouched group when the accepted group matched the old derivation.
   A conflicting choice requires review. Ordinary spans and entity
   boundaries remain manual. Use `preview(full=True)` to refresh all units.
3. Check nominal spans, infinitive heads and predicate arguments. A verbal
   predicate citing a nonverbal `attr` must not duplicate that target as
   another predicate. Recheck mentions over the entire canto.
4. Resolve every violation, including diagnostics labeled `tag`. Review
   protected choices individually before using the save operation's
   `keep` parameter. Preview again after any further edit. See the
   [editing tests](../../tests/test_jsonl_editing.py) for conflict handling.

Run `uv run dante-corpus check` from the repository root to validate all
accepted cantos offline. A passing check leaves questions of interpretation
to the reviewer.
