# Stage 8.1 — Correction history and current decisions

Use this index to find the history behind a decision before reviewing a
passage. The six histories record interventions at different dates.
A pattern number identifies a source entry, not a live rule. Multiple
entries can describe one edit. Counts from different passes overlap.

## Reading the index

| Key | Source | Indexed unit |
| --- | --- | --- |
| M | [Morphology](../morph/CORRECTIONS.md) | Patterns 1–40 and canonicalization rows a–j |
| C | [Case](../case/CORRECTIONS.md) | Patterns 1–38 |
| D | [Dependencies](../dep/CORRECTIONS.md) | Patterns 1–49 |
| P | [Noun phrases](../np/CORRECTIONS.md) | Patterns 1–32 |
| S | [Skeleton](../skel/CORRECTIONS.md) | Sections 1–45, including the tables within sections 1–4 |
| E | [Entities](../entity/CORRECTIONS.md) | Sections 1–4, expanded below |

The 32 topics cover 218 source entries at the granularity above. A section
can contain multiple tables and individual decisions.

Each row groups related corrections. The passage is a starting point
for the topic. Some source entries refer to other passages. The final
column names one related test in [tests](../tests), with the leading
`test_` omitted from both file and function. It indicates what can be
checked mechanically. It does not guarantee a regression test for every
historical reading.

**Records** use a letter and a list of numbers, e.g. `D:49` is dependency
pattern 49. **Rules** are identifiers in the [skeleton registry](../dante_corpus/skel/registry.py).
They indicate related logic, including downstream effects. A dash means
the decision belongs to another validator or needs contextual judgment.
The links to code below distinguish the two namespaces.

## Form, scope and reference

| Topic | Records | Current review decision | Passage | Rules | Related test |
| --- | --- | --- | --- | --- | --- |
| Lexical ambiguity | M:1,4,9,16,17,18,20,22,23,24,25,31,33,34,36,39,j C:5,8,15,17,18,19,21,29,33,37 D:9,28 P:2,8,12,13,14,15,18,24,25,26,27,28,31 S:4,22 | Check apocope, tense and the surrounding clause before changing POS. Recheck pronoun slots, spans and predicate ownership together. | Purg. 33:36 | D1 D2 | np.validate_line_flags_a_finite_verb_head_but_not_an_infinitive |
| Feature ownership | M:3,5,7,10,a,b,c,d,e,f,g,i C:7 P:6 | Match the features to the host. Preserve justified exception notes. A nonfinite host cannot inherit its clitic’s person. | Inf. 1:59 | — | morph.committed_fused_verbs_follow_the_host_head_rule |
| Pronoun decomposition | M:2,8 C:4,9,14 D:20 P:4,7,9,20 | Use clitic-form lemmas and ordered case slots. Derive synthetic mentions only for the pronoun components of a fusion. | Inf. 10:23 | D10 V4 | np.clitic_mentions_names_only_the_pronoun_components |
| Relative or connective | M:12,13,14,32 C:11,12,13,30,32 D:5,11,12,13,41 P:11 S:6,7,8,36 | Check whether the word fills a role inside its clause. Restore case scope for relative pronouns. Test the relative head separately. | Inf. 1:20 | D5 V2 | dep.validate_unit_flags_non_nominal_relcl_head |
| Span alignment | M:5 P:1,2,3,5,18 S:22 | Match the actual occurrence of repeated words. Check the nominal head and documented exemptions before adding a span. | Par. 26:10 | N2 | dep.np_head_violations_flag_a_bare_infinitive_but_not_a_substantivized_one |
| Voice and agent | M:11,h C:10 D:10,47 P:10 S:5,43 | Distinguish active compound tense, passive and copular readings. Check passive evidence and the meaning of da or per before marking an agent. | Inf. 1:3 | D3 D9 | dep.agent_violations_want_da_or_per_on_a_passive_participle |
| Nominal modifiers | M:39 D:48 P:31 S:43,44 | A bound title modifies the name as nmod. Quantity adverbs take advmod. Distinguish independent apposition and clausal participles. | Inf. 15:30 | — | dep.nominal_modifier_violations |
| Adjective dependents | M:38 C:36 D:47 P:30 S:43 | Check whether an adjective stands for a noun before choosing nmod over obl. | Par. 4:42 | D8 | dep.adjective_nmod_violations_want_obl_unless_the_adjective_is_nominal |

## Arguments and subjects

| Topic | Records | Current review decision | Passage | Rules | Related test |
| --- | --- | --- | --- | --- | --- |
| Clitic valency | C:1,4,24,27,31 D:4,35,38,42 S:1,30,33,37 | Distinguish a recipient or experiencer from a reflexive or ethical dative. Check the lexical verb and each case slot. | Inf. 6:9 | D10 D11 D12 | dep.experiencer_dative_violations_want_iobj_on_verbs_of_seeming |
| Reflexive subjects | M:6,19 C:16 D:23 S:16 | Separate reflexive voice from participants and impersonal si. Reject a subject citation on a reflexive clitic. | Inf. 32:66 | D11 V5 | skel.validate_unit_flags_subject_on_reflexive_clitic |
| Auxiliary hosts | C:34 D:45 S:40,41 | Follow the auxiliary chain to the lexical predicate. Account for a fused participant even when its host is an auxiliary. | Inf. 23:36 | D9 D10 D12 | skel.derive_unit_d10_reads_a_clitic_fused_onto_an_aux |
| Argument multiplicity | C:1 D:1,6 S:1,2,24 | Distinguish coordinated objects from multiple independent objects. Check the explicit slot evidence before accepting two roles at one address. | Inf. 3:103 | D7 V3 V4 | skel.dual_role_needs_the_lemma_and_the_annex_to_align |
| Inversion and agreement | M:15,27,29,30 C:2,3,23,25,26 D:2,14,32,34,36,37 P:22,23 S:9,29,31,32 | Check person and number against the whole coordination. Distinguish distributive modifiers, postposed subjects, pro-drop and clausal subjects. | Purg. 22:35 | D13 D14 S1 S4 | skel.s1_refuses_a_subject_that_disagrees_with_the_verb |
| Comparative and relative scope | C:24,25,27 D:35,36,38 S:30,31,33 | A pronoun’s case can reflect its own clause while the dependency reflects the matrix. Distinguish a compared phrase from a clause. | Inf. 5:107 | D8 N4 | dep.comparative_marker_violations_want_case_on_a_compared_phrase_with_no_verb |
| Causees and control | M:35 C:28 D:39,44 S:34,39 | In a causative or perception construction check the matrix object before assigning a subject to the infinitive. Test a proposed controller against the actual chain. | Inf. 13:114 | D7 S2 | dep.causee_subject_violations_want_the_causee_as_the_matrix_object |
| Modals and raising | D:40,45 S:35,40 | Apply the later modal-as-aux convention before interpreting older examples of raising. Locate the shared subject on the surviving predicate. | Inf. 2:85 | D9 S2 | dep.modal_head_violations_want_the_modal_as_aux |
| Impersonal infinitives | M:21,37 C:18,35 D:25,46 P:16,29 S:19,42 | A clause serving as subject takes csubj. Check whether the matrix verb already has a subject. | Inf. 1:4 | D1 D7 | dep.impersonal_infinitive_violations_want_the_infinitive_as_csubj |
| Adverb or nominal | M:34,37 C:35 D:43,46 P:26,29 S:38,42 | Distinguish a word mentioned as a noun from an ordinary modifier. Test nominal use before projecting an argument. | Inf. 23:7 | V2 | dep.adverb_argument_violations_license_only_nominal_adverbs |

## Clause structure and ellipsis

| Topic | Records | Current review decision | Passage | Rules | Related test |
| --- | --- | --- | --- | --- | --- |
| Copular promotion | M:38 D:47,49 S:1,43,45 | The dependency tree places cop on essere under the predicate. The skeleton promotes the copula and cites its complement as attr. Avoid duplicate tuples. | Inf. 1:67 | D3 D7 | dep.copula_head_violations_want_essere_as_the_cop_of_its_predicate |
| Secondary predicates | M:40 D:49 S:45 | Encode the complement as dependency xcomp. Determine whether the complement is itself a predicate before assigning its skeleton role. | Inf. 2:33 | D4 D7 V1 | knowledge_inventory.secondary_predicate_contrast |
| Participles and clauses | M:20,22,23,40 C:17,19,20 D:24,26,27,48 P:15,17 S:18,20,21,44 | Inspect arguments and markers before choosing amod or acl. Use advcl for a verbal adjunct. Check the modified noun as a possible subject. | Purg. 24:21 | D1 D2 S3 | skel.classify_divergence_adnominal_participle_subject_is_modified_noun |
| Infinitive boundaries | M:25 C:20 D:29,31,49 P:19 S:23,25 | Separate bare and substantivized infinitives before attaching mark or case. Decide complement type from control and context. | Purg. 1:19 | D1 D7 S2 | dep.infinitive_marker_violations_want_mark_on_a_bare_infinitive_and_case_on_an_articled_one |
| Preposition stacks | M:28 C:24 D:3,18,35 P:21 S:1,30 | Keep a preposition on its nominal. Trace fixed or stacked elements before normalizing an oblique role. | Purg. 6:102 | D8 N3 N4 | skel.find_repairs_prep_stack_accepts_chained_preposition |
| Coordination | D:15,16,19,33 S:10,11,13,28 | Attach conjuncts to the first member and cc to its own conjunct. Cite the head once and recover members for display. | Inf. 7:59 | D6 D13 N1 N2 S4 | skel.coordination_head_rule_dt_collapses_a_compound_onto_its_coordination_head |
| Gapping | M:26 C:22 D:17,30 S:12,17,27 | Verify that the verb is absent. Associate remnants with the matching predicate and inspect the remnant’s case marker. | Inf. 25:91 | D5 D15 D16 | skel.derive_unit_still_promotes_gapped_non_conjunction_conj |
| Speech and word order | M:17,18 D:2,21,22 P:12,13 S:14,15 | Inspect discontinuous constituents. A speech boundary can separate roots. A second root within one side still requires review. | Inf. 5:67 | V1 | dep.validate_unit_flags_two_roots_on_the_same_side_of_a_quote_edge |
| Nominal ellipsis | M:40 C:38 D:49 P:32 S:45 | Recover the missing nominal head locally. Preserve the separate referents of the two coordinated pronouns. | Par. 20:105 | N1 S1 | skel_canonical.paradiso_20_elliptical_subjects_of_uscir |
| Accepted exceptions | D:6,32,33 S:2,24,26,27,28 | Trace each historical exemption to its disposition. Do not restore removed role equivalences just because an old comparison accepted them. | Par. 11:21 | N1 N2 V1 | skel.classify_divergence_explicit_xcomp_contradicted_still_flagged |

## Entity decisions

| Topic | Records | Current review decision | Passage | Rules | Related test |
| --- | --- | --- | --- | --- | --- |
| Mention boundaries | E:1,2,3 C:6 D:7,8 S:3 | Check trimming, overlap and the dependency exit before accepting a variant. A relative clause can continue the mention into the next verse. | Par. 13:40 | — | entity.validate_entities_reports_a_mention_with_two_dependency_heads |
| Name or description | E:1,2,3,4 D:48 | Distinguish a role, vocative or demonstrative description from an identifying epithet. A syntactic title alone does not determine mention status. | Par. 6:10 | — | entity.is_role_noun_phrase |
| Referent and category | E:1,2,3,4 | Resolve person, family, location or celestial referent in the scene. Preserve a disputed identity instead of expanding a name by frequency. | Inf. 19:17 | — | entity.entity_catalog |
| Cross-view alignment | E:1,3 C:6 D:7,8 S:3 | Check whether a split exit indicates bad attachment, misplaced case or a truncated span. Recheck the affected arguments. | Purg. 11:109 | — | entity.expected_span_text_single_and_multiline |

The entity history uses several independent tables. Use the row labels
within each table to preserve their meaning.

- **E1, rule pass.** Rows 1–4 concern inclusion and exclusion. Rows 5–7
  cover boundaries, canonical spelling and overlap. Check the current
  [mention validator](../dante_corpus/entity.py) separately from historical
  [merge heuristics](../entity/merge.py).
- **E2, review.** C, the two single-model classes, B and A describe
  candidate provenance. The seven drop categories cover generic readings,
  plural referents, vocatives, variants, directional terms, attributes or
  quotations and clause boundaries. The six correction categories cover
  scene context, seed misidentification, demonyms, false names, astronomical
  readings and shared model errors. Agreement between models is evidence
  about provenance only.
- **E3, post-adoption.** Rows 1–6 and 11 distinguish aliases and categories,
  including planets, saints, places and families. Rows 7–10 and 12–13
  reconsider mention eligibility. Row 14 repairs boundaries. At Inf. 10:26
  the longer span includes *natio* despite the earlier rejection of a
  variant in the review table.
- **E4, residue.** At Inf. 10:120 the title identifies a person. At
  Par. 6:10 *Cesare* functions as a predicate. Keep this contrast separate
  from the dependency decision for *ser Brunetto* at Inf. 15:30.

## Implementation map

- [Morphology](../dante_corpus/morph.py) checks feature combinations.
  [Case](../dante_corpus/case.py) defines pronoun scope and ordered slots.
  [NP checks](../dante_corpus/np.py) cover span heads and clitic mentions.
- [Dependencies](../dante_corpus/dep.py) define sentence groups and check
  constructions including copulas, causees, modals and nominal modifiers.
  [Phrase rendering](../dante_corpus/phrase.py) exposes attachment anomalies.
- [Derivation](../dante_corpus/skel/derive.py) proposes predicate rows.
  [Divergence rules](../dante_corpus/skel/rules.py) compare alternatives.
  [Skeleton validation](../dante_corpus/skel/validate.py) checks row integrity.
- [Entity checks](../dante_corpus/entity.py) use token and dependency data.
  [Integrated review](../dante_corpus/editing.py) combines these checks
  without automatically deciding disputed readings.

## Two checks that deserve their own examples

**A shared dependency label can produce different skeleton roles.**
Read [predicate selection and argument projection](../dante_corpus/skel/derive.py)
together. D4 can exclude a bare nonverbal xcomp from predicate positions.
D7 assigns the skeleton role attr if the target is outside those positions.

| Passage | Dependency | Accepted skeleton |
| --- | --- | --- |
| [Inf. 1:51](../annotations/inferno/01.jsonl) | *grame* 51.7 is xcomp of *viver* 51.6 | *viver* cites *grame* as attr. No tuple on *grame*. |
| [Inf. 2:33](../annotations/inferno/02.jsonl) | *degno* 33.2 is xcomp of *crede* 33.10 | *crede* cites *degno* as xcomp. *degno* has its own obl:a at 33.4. |

**A structurally admissible attachment can be a wrong reading.**
At [Par. 20:103–105](../annotations/paradiso/20.jsonl) the two nominative
*quel* refer to people. The first heads the coordination and supplies
the subject of *uscir*. The missing first *piedi* licenses *passuri* as
the head of the modifier. The second *passi* modifies overt *piedi*.
M40, C38, D49, P32 and S45 describe one correction. Use the
[exact regression](../tests/test_skel_canonical.py) alongside the
[dependency diagnostic](../tests/test_dep.py).

## Disposition and open questions

| Evidence | Disposition | Next action |
| --- | --- | --- |
| S26 → S27 → S28 | Superseded | The open conjunct list was reconciled in S28. Preserve N1 and N2 for comparing proposals. Do not restore blanket attr/xcomp equivalence. |
| S43 → D48 and S44 → D49 and S45 | Resolved in later passes | Quantity, titles and participles were reviewed. The explicitly deferred ellipsis has a later decision. |
| S27, Par. 11:21 | Interpretation open | The accepted *cagioni* at 21.5 is a noun. Record the competing verbal analysis for philological review. No automatic change. |
| Case standing decisions | Accepted scope differences | The historical 10 contradictions and 23 impossible pairings include free relatives, a Latin quotation and comparisons. Recount before publishing current totals. |
| NP standing note | Local convention | Audit historical single-token +lemma mentions in Inferno 18 and 23 separately from productive fused forms. Do not generalize the historical count of 160. |
| E2, E4 | Provenance and review pending | The [decision file](../entity/review.tsv) has 567 keep and 448 drop rows. The heading says 566 keep. The table sums to 567. Preserve the original record and flag the discrepancy. Human spot checks remain pending, including *Carlo* at Par. 8:72, *Giovanni* at Par. 4:29 and *Arrigo* at Inf. 6:80. |
| D49 and S45 | Review method | A minority label in a head-lemma group is a lead. Do not convert a whole group without reading the clauses. |

## Handoff to the rule audit

1. Reconcile D4 and D7 in the [registry](../dante_corpus/skel/registry.py),
   [generator](../skel/generate_rules_doc.py) and [published specification](../skel/RULES.md).
   The D7 shorthand currently maps xcomp directly to xcomp.
2. Check the old attr/xcomp comparison test in [test_skel.py](../tests/test_skel.py)
   against [role normalization](../dante_corpus/skel/models.py) and
   [divergence checks](../dante_corpus/skel/rules.py). Its name alone
   cannot establish equivalence.
3. Reconcile the 28-rule reference in the skeleton history with the 29
   registered identifiers. Recompute hits, removal effects and validation
   results with the [census](../skel/census_rules.py). The generator currently
   prints zero violations and zero dormant rules as fixed text. Distinguish
   code wiring, enablement, observed hits and measurable removal effects.
4. Sample each rule against accepted records. Keep historical TSV storage
   advice separate from linguistic conventions. The [current contract](../redesign/TOKEN_STORAGE.md)
   owns storage and preserves the six logical views.

Run `uv run pytest -q tests/test_knowledge_inventory.py` to check source
coverage, registry links, example coordinates and named tests. This is
a navigation check. It cannot certify an interpretation or replace the
rule audit.
