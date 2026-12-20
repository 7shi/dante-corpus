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

### Reassessment of the six nominatives

The six tokens with a single nominative slot and a plain `expl` edge
at `abde937` were reviewed in context.

| Passage | Decision | Evidence |
| --- | --- | --- |
| Inf. 5:92.1 | Keep `expl`. | The second *noi* resumes *noi che tignemmo* (90.1) across the conditional clause. Both denote Francesca and Paolo and agree with first-person plural *pregheremmo*. The earlier *noi* supplies the single subject and *lui* is the object. Compare the resumed *voi* in Par. 3:65. |
| Inf. 28:7.2 | Keep `expl`. | The masculine singular *el* anticipates the postverbal feminine collective *tutta la gente*, which supplies the subject of *s'aunasse*. The gathering is the condition for the comparison in 19–21. [Treccani's Dante encyclopedia](https://www.treccani.it/enciclopedia/egli_%28Enciclopedia-Dantesca%29/) distinguishes this anticipatory use from the impersonal *El* in Inf. 32:98. |
| Inf. 32:98.3 | Keep `expl`. | *El* has no personal referent. Third-person singular *converrà* takes the clause headed by *nomi* as subject. *Tu* is the subject within that clause. Compare the impersonal *convien* with a clausal subject in Inf. 3:93. |
| Inf. 34:61.5 | Read *che*, `nsubj`. | *C'ha maggior pena* modifies *anima*, with *c'*, elided from *che*, as the subject of third-person singular *ha*. Compare *c'hanno il capo di sotto* at 64.5–6. The full description is the subject of *è Giuda Scarïotto*, across the speech attribution. [Princeton Dante Project, Inf. 34:61–67](https://dante.princeton.edu/cgi-bin/dante/DispPoemByTitle.pl?LINE=61-67&SECT=xxxiv.&TITLE=Inf.) |
| Par. 3:65.2 | Keep `expl`. | The postverbal *voi* resumes *voi che siete qui felici* (64.3), addressing the same blessed souls. Second-person plural *disiderate* has the earlier *voi* as its single subject and *più alto loco* as object. |
| Par. 26:134.1 | Read *I*, proper noun, `xcomp`. | Adam gives two successive divine names, *I* and *El* (136.2). Both name *il sommo bene*, the overt subject of third-person singular *appellava* and the understood subject of *chiamò*. Both names take skeleton `attr`, as *Creta* does in Inf. 14:95. The name mentions continue to identify Dio. [Princeton Dante Project, Par. 26:134 commentary](https://dante.princeton.edu/cgi-bin/dante/DispCommentByTitOrId.pl?EDIT=1&INP_ID=254525) |

The initial correction left the two naming markers as plain `expl`.
The follow-up below classifies their voice.

## Voice and fused-slot follow-up

The screen at `1d4bd77` found 1,642 single-component and 186
multi-component tokens with a pronoun and the lemma *si*, *se* or *sé*.
Among these were 17 `expl:pass` edges and 176 morphological notes
including *impersonal*. These counts define the screen. The decisions
below come from checking the context of selected candidates.

| Reading | Passages | Evidence |
| --- | --- | --- |
| Passive naming | Inf. 14:95, Par. 26:134 and 136, Purg. 18:82 | Crete, the supreme good and Pietola receive their names. Use `expl:pass` and a passive subject edge where the patient is overt. *Creta*, *I* and *El* remain predicative names. Compare the passive marker in *Eünoè si chiama* (Purg. 28:131). |
| Passive agreement | Inf. 12:106, 34:111, Par. 10:71–72, 29:104–105, Purg. 24:137–138 | The mourned harms, drawn weights, celestial joys, preached tales and visible materials supply the plural agreement. They undergo the action. Par. 10:72 has the same joys as its unspoken patient. |
| Affected possessor | Inf. 24:9 | The farmer hits his own hip. *L'anca* is the object and *si* is `iobj` with reflexive case. Compare the body-part constructions in the reverse check. |
| Pronominal verbs | Inf. 24:10, Par. 19:147–148 | The farmer and the cities lament. The relative subject at 148, referring to *bestia*, does not move away. Use plain `expl` for the markers of *lagnarsi*, *lamentarsi* and *scostarsi*. |
| Impersonal | Inf. 3:1–3, Purg. 4:25–26, Purg. 11:111 | The inscription and the ascent describe what people in general do. In *sen pispiglia*, speakers in Siena are generic and *ne* refers to what they whisper about. Preserve the existing impersonal annotation, including its representation on fused forms. |

The 42 *si+ne* tokens all had ordered reflexive and ablative slots.
Checking the verb and its participants revealed four clear problems.

- Inf. 14:81 *tal per la rena giù sen giva quello*. The brook flows
  down through the sand. *Giva* is the imperfect of *gire*. Its
  demonstrative subject and the fused slots already match that reading.
- Inf. 23:145 *Appresso il duca a gran passi sen gì*. *Appresso* is
  temporal and Virgil is the subject of *gì*, the third-person singular
  remote past of *gire*. The participial description at 146 refers to
  Virgil. [Princeton Dante Project, Inf. 23:119–148](https://dante.princeton.edu/cgi-bin/dante/campuscgi/mpb/GetCantoSection.pl?INP_LEN=30&INP_POEM=Inf&INP_SECT=23&INP_START=119&LANG=2)
- Inf. 27:2 *già da noi sen gia*. The first *già* locates the action in
  time. The second form is the imperfect of *gire*, with *la fiamma*
  inherited as subject. The fused marker and the two prepositional
  phrases depend on the restored verb.
- Par. 11:4–5 *Chi dietro a iura e chi ad amforismi sen giva*. The
  paired *chi* phrases name the people pursuing studies. *Giva* is
  *gire* and the fused edge is `expl`, with the ablative slot contributing
  the oblique.

In these passages the reflexive slot stays a verbal marker. D11 reads the
ablative slot as an oblique on the fused token. Three follow-up changes
resolved the remaining open items:

- **Read-time component span selection**: `np_head_spans` and `arg_np`
  select the unique `+component` span supported by the argument role and
  ordered morphology and case slots (so Inf. 3:118 displays `[+ne]`
  instead of `[+si]`, and distinct roles on one fused verb such as
  Par. 5:41 *fermalvi* resolve to `[+lo]` and `[+vi]`), falling back to
  token-level references when the evidence is ambiguous or inapplicable.
- **Passive and impersonal expletives with independent obliques**: D11
  now reads non-reflexive participant slots on `expl`, `expl:pass` and
  `expl:impers`. Par. 15:18 *nulla sen perde* uses `nsubj:pass` and
  `expl:pass` with an independent oblique `ne`, matching the separate
  passive *se ne schianta* at Purg. 20:45. Inf. 13:104 *sen rivesta* and
  Par. 31:105 *sen sazia* were corrected from `obj` to `expl` with `obl`.
- **Remaining passive and impersonal voice notes**: 17 single `si`
  markers with `passive` notes moved from `expl` to `expl:pass` with
  `nsubj:pass` on overt patients; Purg. 31:63 *o si saetta* moved to
  `impersonal`, preventing false inheritance of *rete*. Par. 1:28 *se ne
  coglie* was aligned as impersonal with parenthetical *colpa e vergogna*
  detached from `obj`. `props.py` now reads `passive` and `impersonal`
  notes on fused `verb+si` forms across the verbal chain, aligning
  *Védeisi* (Purg. 22:112), *fassi* (Purg. 25:127), *Lascisi*, *vedeasi*,
  *discernesi*, *Fassi*, *potrebbesi*, *potiersi*, *vuolsi* and *vivesi*.
