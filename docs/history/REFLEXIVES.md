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

## Reverse check of existing expletives

At `f04785f` the previous table accounted for 262 plain `expl` edges.
The other 1,482 comprised 1,429 single reflexive slots, 29 reflexive
and ablative pairs, eight locatives, six nominatives, six datives,
two ablatives and two tokens without case. This was a targeted screen,
not a manual certification of all 1,482 readings.

For each remaining edge, compare the pronoun with the governing
predicate and its accepted roles. Inspect first- and second-person
clitics for disagreement, including unexpected agreement with a verb
whose subject has been misidentified. Check the 73 single reflexive
markers whose predicates already had an object for affected possessors.
Compare other candidates with the patient readings in the first table.
A fused *sen* can supply an oblique through *ne* even when *se* has
no independent role.

### Direct objects

- Inf. 3:93 *più lieve legno convien che ti porti*. The boat carries
  Dante. Restore *legno* as subject and read *porti* as third person.
- Purg. 11:38–39 *l'ala che … vi lievi*. The wing lifts the addressees.
  The relative pronoun is the subject and *vi* the accusative object.
  Attach the relative clause to *ala*.
- Inf. 29:85, Inf. 34:21 and Par. 1:22 present a person stripping
  scales from himself, arming himself or lending himself to another.
  In the last example *mi* already names the recipient of *ti*.
- In contrast, Purg. 17:73 *perché sì ti dilegue* addresses the fading
  faculty directly. Correct the verb to second person and keep the marker.

- In Inf. 22:39 the devils call one another by name, allowing Dante
  to learn their names. In Par. 17:100 the soul presents itself as
  finished with its task, like *si mostra schivo* in Purg. 2:72.

### Indirect objects

- Inf. 12:79 uses active *ebbe scoperta*. Chiron uncovers his own
  mouth after pushing his beard aside. Restore *bocca* as object
  and the owner as indirect object.
- The Furies cut their own breasts (Inf. 9:49), Minos bites his own
  tail (Inf. 27:126), a speaker opens his own chest (Inf. 28:29),
  Ugolino bites his own hands (Inf. 33:58) and the king beats his
  breast (Purg. 7:106). The body part is the direct object, including
  the anaphoric *la* and the formerly misidentified subject *il petto*.
- In Inf. 33:33 the huntsman places the named men in front of himself,
  as in Purg. 33:13. In Par. 6:33 one faction claims the sign for
  itself. In Par. 31:71 Beatrice makes a crown for herself from the rays.
- Inf. 33:110–111 *anime … data v'è l'ultima posta* addresses several
  souls. The second-person plural recipient already had an indirect
  role in the skeleton. Align the dependency and morphology.

### Reassessment of the five remaining datives

At `757e3ac` five plain expletives still had a single dative slot.
D11 read that slot as evidence for an indirect object. All five
pronouns refer back to the speaker, so use `reflexive` and record
any independent indirect role directly on the dependency edge.
D11 stays unchanged, including its handling of fused pronouns.

| Passage | Dependency | Interpretation |
| --- | --- | --- |
| Inf. 26:110 | `iobj` | The speaker leaves Seville on his right. The clitic identifies the person relative to whom the city is located. Compare Inf. 33:33. |
| Par. 11:11 | `expl` | The speaker himself is received into heaven. The clitic adds no recipient. |
| Purg. 12:2 and 20:151 | `expl` | Both instances of *m'andava* describe the speaker walking. The overt *io* at 12:2 makes the shared reference clear. |
| Purg. 20:55 | `iobj` | Hugh finds the reins of government in his own hands. Keep the reins as object and the affected possessor as indirect object. Read *trova'* as first-person singular remote past, continuing *Figliuol fu' io*. |

Two related dependencies matter for this analysis.

- In Inf. 26:111 *da l'altra* supplies the other side of the same
  journey. Read *m'avea lasciata Setta* with a first-person auxiliary
  and *Setta* as the object matching the feminine participle. The
  clitic has the same indirect role as in line 110. This sixth token
  was previously accusative.
- In Par. 11:10–12 *sciolto* describes the speaker's state when he
  was received. Attach it as an `advcl` of *accolto*. Both predicates
  have the same implicit subject. The clitic supplies neither the
  subject of *sciolto* nor an indirect object of *accolto*.
