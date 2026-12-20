# Reflexive arguments and verbal markers

At `07f3689`, 341 direct and 18 indirect objects had the single case
`reflexive`. Two more tokens carried an explicit reciprocal note on
another relation. The [decision table](reflexives.tsv) records each
occurrence, its original relation and the accepted reading. It covers
separate pronouns in this sample only. It does not classify every
enclitic or every existing expletive in the poem.

## Decision guide

Read the whole construction. Identify the subject and ask who or what
undergoes the action or benefits from it. A subject can also fill an
object role. Clitic spelling alone cannot distinguish these readings.

| Reading | Count | Evidence and treatment |
| --- | ---: | --- |
| explicit | 33 | An overt self as object, often stressed or reinforced, as in *sé stesso morse* (Inf. 12:14). Keep `obj`. |
| patient | 43 | A person acts on, perceives or presents that same person. Keep `obj`, including Virgil as the one seized in *prender si sentio* (Inf. 31:133). |
| indirect | 9 | Keep `iobj` for a beneficiary, affected possessor or other indirect participant. In Par. 22:108 the chest is the direct object and *mi* identifies its owner. |
| reciprocal | 4 | The participants strike or love each other (Inf. 7:112, Par. 10:9, Purg. 6:115) or answer each other (Inf. 25:103). Use `obj` for the former and `iobj` for the latter. |
| middle | 262 | Motion, change of state, perception or another pronominal construction supplies no separate object. Use `expl` and remove the clitic from the skeleton. |
| passive | 6 | The subject undergoes the action. Keep `reflexive` on the marker, use `expl:pass` and omit the marker from the skeleton. |
| other | 4 | The pronoun denotes someone other than the subject. Correct its case and retain its argument role. |

## Readings that depend on context

- In Inf. 9:58–60 the master turns Dante and covers his eyes. Read
  *chiudessi* as third person and *mi* as the affected possessor
  (`dative`, `iobj`), with the eyes understood.
- In Inf. 11:34–36 plural *danno* agrees with the coordinated harms.
  Treat *Morte* and *ruine* as the heads of the two subject groups,
  preserving the elliptical second clause.
- In Inf. 16:12 *i' me ne rimembri* has a first-person subject.
  The experiencer check allows a first- or second-person clitic matching
  personal *rimembrare* in person and number. Third-person *ti rimembra*
  (Inf. 11:79) still calls for a dative.
- In Inf. 34:19 Virgil steps aside. The same subject continues into
  *fé restarmi*, so the note on *si* is reflexive.
- In Par. 25:85 *a te che ti dilette* and Purg. 25:28 *a tuo voler
  t'adage* address the listener. Both verbs have second-person agreement.
- In Par. 32:129 the bride is acquired through the lance and nails.
  The passive reading follows the existing subject *che*.
- In Purg. 21:123 amazement seizes the listener (`ti`, accusative).
  In Purg. 26:147 *vos* addresses the hearer of the Occitan appeal
  (dative). In Purg. 32:97 the seven women surround Beatrice
  (`le`, dative) with their own bodies (*di sé*).

These are occurrence-level interpretations. For instance, *mi volsi*
(Inf. 1:88) marks a turn, while *volse sé* (Purg. 30:9) presents the
self as an explicit object. The regression test checks each decision
against the token, its head and the corresponding predicate roles.
