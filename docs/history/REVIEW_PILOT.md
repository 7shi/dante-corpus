# Corrections following the paired review pilot

The [pilot](../../tools/review/EXPERIMENT.md) evaluated the accepted
corpus at `52e299c`. Its injected errors existed only in the submitted
copies. The changes below address independent findings and related
passages. Read the [regression tests](../../tests/test_review_corrections.py)
for coordinates and the expected cross-view effects. The edits changed
82 token records in 37 cantos. Source text and speech boundaries stayed
fixed.

## The remote past of rispondere

The pilot found *rispuos' io* at Inferno 26:49.3 with lemma *rispuovere*
and present tense. The corresponding full forms expose the same problem.
Of 93 tokens beginning with *rispuos*, 22 required changes.

| Form | Occurrences | Corrected |
| --- | ---: | ---: |
| rispuos' | 12 | 10 |
| rispuose | 69 | 10 |
| rispuosi | 7 | 2 |
| rispuoser, rispuosero, rispuosemi | 5 | 0 |

Use *rispondere* and indicative remote past. Preserve the clitic in
*rispuosemi*. Eleven truncated forms have *io* and one has *elli*
(Purgatorio 5:94). The morphology diagnostic leaves person to the
context. At Inferno 19:89, the form *rispuosi* reports the reply in
the past even though the preceding speaker questions his own judgment.

## Locative adverbs

The baseline had 20 occurrences of adverbial *dove* or *dov'* labeled
`case`. All introduce a location inside a clause. Keep their heads and
use `obl` with a matching bare oblique in the predicate. At Inferno
26:54.1, *dov'* refers back to the pyre but fills the location of
*miso*. The other dependency labels for this lemma were outside this
pass. A diagnostic flags renewed use of `case` with adverbial *dove*.

The review also exposed *insempra* at Paradiso 10:148.7. It heads
the clause, takes infinitival *gioir* as subject and has a separate
reflexive clitic. Record it as third-person singular indicative present
of *insemprare*. Its previous adverb analysis left the clause without
a finite verb.

## Weak reflexives

Seventeen tokens with a single reflexive slot had an `obl` edge.
Seven stressed forms of *sé* have prepositions and retain their roles.
Of the ten weak forms, nine serve as markers. Keep the reflexive case
slot, attach by `expl` and remove the corresponding predicate argument.
This includes *si raccolse* at Purgatorio 8:62. The pronoun in *si
rispuosero* at Inferno 25:103.2 carries an explicit reciprocal note.
Preserve that reading pending a separate review of reciprocal roles.

A separate investigation should address the 341 direct and 18 indirect
object edges with a single reflexive slot. Case alone cannot decide
whether a participant has an independent role.

## The flame and the consequence

At Inferno 26:52–54 the first *che* modifies *foco* through *vien*.
The second *che* introduces the consequence of *sì diviso*. The pilot
correctly questioned the attachment to *chi*. Moving the relative
clause to *foco* would still miss the degree and result construction.

Keep the first relative. Change 53.3 to a conjunction with `mark` under
*par* and remove its nominal number and case. Attach *par* by `advcl`
to *vien* at 52.7. Its subject is implicit and *surger* remains its
`xcomp`. The other two relative attachments of *parere* to *chi*
(Inferno 1:63 and Purgatorio 17:121) have no such result construction.
