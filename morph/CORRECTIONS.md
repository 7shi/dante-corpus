# morph — Layer 2 Correction Patterns

Layer 2 (`morph/<canticle>/NN.tsv`) is build-time LLM output frozen at `0 hard / 0 soft` (`morph --check`). Because structural checks cannot detect a valid tag assigned to the wrong part of speech or lemma, downstream audits (Layer 3 `np/`, `case/`, Layer 4 `dep/`, and Layer 5 `skel/`) surfaced genuine mistags that were corrected in place.

This document classifies those corrections by pattern with representative examples. For full per-token audit diffs, see `git log -- morph/`.

---

## Summary by Pattern

| Pattern Category | Scope / Count | Trigger | Representative Examples (Old → New) |
| :--- | :--- | :--- | :--- |
| **1. Pronoun vs. function-word POS mistags** | ~120 rows | Layer 3 NP-head review, Layer 5 membership & reads | `che`/`ch'` `conjunction → relative pronoun` (24, e.g. *Inf.* 2:72); `un`/`una` `article → pronoun/numeral` (40, e.g. *Par.* 3:81); proclitic `il/la/lo/l'/el` `article → pronoun` (33, e.g. *Inf.* 1:110); `onde`/`quantunque` `conjunction → pronoun` (18, e.g. *Inf.* 23:130); `e'` `essere → egli/pronoun` (3, e.g. *Purg.* 11:137) |
| **2. Fused clitic clusters & comitatives** | ~95 rows | `case/` annex component-count check & Layer 5 reads | `sen`/`men`/`ten`/`gliel`/`cen`/`gliene` `pos` & `lemma` aligned to `pronoun+pronoun` (31, e.g. *Inf.* 10:23 `ten`, *Purg.* 19:139 `Vattene`); `nol` normalized to `non+lo` (4); comitatives `meco`/`teco`/`seco`/`nosco`/`vosco` (58 tokens, 46 edited) unified to `<pronoun>+con` / `pronoun+preposition` |
| **3. Finite agreement & archaic inflection** | 77 rows | Layer 4 subject-agreement sweep | Archaic 1sg `-a`/elided forms tagged 3sg (17, e.g. *Purg.* 1:127 `porsi` → `porgere` 1sg); `altri`/`quei` `pl. → sg.` (15); apocopated 3pl `levorsi`/`fensi`/`vider` `sg. → pl.` (10); 2sg↔3sg fixes (10, e.g. *Inf.* 10:82 `regge` → `redire` 2sg); finite `verb+enclitic` person fixed from enclitic to verb (7, e.g. `Presemi`, `parmi`) |
| **4. Archaic / context-dependent POS & lemma** | ~55 rows | Layer 3 coverage, `case/`, and Layer 5 100-canto reads | *Inf.* 6:54 `fiacco` (`adjective → verb` *fiaccare*); *Inf.* 7:38 `fuor` (`adverb → essere` 3pl); *Inf.* 12:90 `fuia` (`verb → adjective`); *Purg.* 20:85 `men` (`me+ne → meno/adverb`); *Purg.* 26:43 `Rife` (`proper noun → adjective`); *Purg.* 31:25 `fossi` (`essere → fosso/noun`); *Par.* 26:79 `mei` (`meo → meglio/adverb`); *Par.* 28:13 `tocchi` (`noun → toccare`); *Par.* 28:106 `dei saper` (modal verb); *Par.* 32:150 `dal` (`di+il → da+il`) |
| **5. Machine-readable exemption flags (`note`)** | 96 rows | Layer 3 coverage & Layer 4 agreement | `NO_NP` (25 idiom nouns like `fin che`, `inver'`, `allotta`); `CONT_NEXT` (1 enjambed split word: *Par.* 26:10 `dia`); `AD_SENSUM` (4 notional-agreement rows, e.g. *Inf.* 3:115 `seme`, *Inf.* 6:86 `colpe`); `FOREIGN` (66 non-Italian tokens: Arnaut's Occitan *Purg.* 26:140–147, Latin *Par.* 25:98, Nimrod *Inf.* 31:67) |
| **6. `impersonal` flag on `si` (2026-12-15)** | 2 rows | Layer 5 rule `D13` now reads the flag | *Purg.* 11:111 `sen` (`contraction` → `contraction, impersonal`); *Purg.* 25:38 `si rimane` flag removed (pronominal *rimanersi*) |
| **7. In-place canonicalization of `pos` / `mood` / `tense` (2026-12-15)** | 3,644 rows | Closed `pos` / `(mood, tense)` / feature checks in `morph --check` ([`PLAN.md`](PLAN.md) Phases 1–3) | See [§ In-place canonicalization](#in-place-canonicalization-2026-12-15) below |

---

## In-Place Canonicalization (2026-12-15)

`morph --check` now enforces the closed `pos` vocabulary, compound `lemma`/`pos` component count, the `(mood, tense)` matrix, and per-mood phi-features ([`README.md`](README.md), [`PLAN.md`](PLAN.md) §3). Against the new checks the frozen corpus had 3,571 soft violations; 3,644 rows changed to reach 0. A deterministic script applied the first eight patterns, then a manual override table, keyed by position and asserting the word, decided the rest after reading each line. `case/`, `np/`, and `skel/` were synced in the same change (their `CORRECTIONS.md`); `dep/` and `entity/` needed none.

| Pattern | Rows | Rule / Examples (Old → New) |
| :--- | ---: | :--- |
| **a. Legacy `(mood, tense)` pairs remapped** | 2,259 | `("", "infinitive")`, `("infinitive", "present")` → `infinitive`/`""` (814); `("", "past participle")`, `("participle", "")` → `participle`/`past` (734); `("", "gerund")`, `("gerund", "present")` → `gerund`/`""` (517); `("indicative", "conditional")`, `(*, "present conditional")` → `conditional`/`present` (118); `("imperative", "")` → `imperative`/`present` (38); `("subjunctive", "imperfect subjunctive")` → `subjunctive`/`imperfect` |
| **b. Blank verbs completed** | 1,268 | Apocopated/full infinitives matching the lemma (951: *Inf.* 1:4 `dir`, 1:8 `trattar`, *Inf.* 11:10 `esser`), past participles from form + gender (269: *Inf.* 3:16 `venuti`, 5:30 `combattuto`), gerunds in `-ando`/`-endo` (43); 5 finite forms read in context (*Purg.* 17:101 `corre`, 31:119 `strinsermi` 3 pl. remote past, 33:49 `fier` = *fieno*, `fare → essere` 3 pl. future; *Inf.* 22:47 `domandollo`; *Purg.* 13:152 `perderagli`) |
| **c. Host-head rule on fused verbs** | 96 | Enclitic person/number cleared from non-finite `verb+pronoun` (*Inf.* 1:59 `venendomi`, 2:81 `aprirmi`, 3:86 `menarvi`, 18:43 `figurarlo`); enclitic gender cleared from 24 finite ones (*Inf.* 21:6 `vidila`, *Purg.* 7:15 `abbracciòl`) |
| **d. Fused finite host features read in context** | 46 | Person/number/tense that were the enclitic's or misread (*Inf.* 1:83 `vagliami` `vagliare` 2 sg. imperative → `valere+mi` 3 sg. present subjunctive; *Inf.* 5:68 `mostrommi`/`nominommi` 3 pl. → 3 sg.; *Inf.* 27:98 `domandommi` 1 sg. present → 3 sg. remote past; *Inf.* 15:100 `vommi` `vomitare` → `andare+mi`; *Purg.* 21:98 `fummi` 1 sg. → 3 sg.; *Purg.* 31:93 `tiemmi` `temere` → `tenere`; *Purg.* 25:33 `potert'` → infinitive) |
| **e. Stray phi-features on non-finite rows** | 17 + ~30 | Non-fused gerunds/participles with a subject's person (*Inf.* 23:41 `avendo`, *Purg.* 33:67 `stati`); infinitives with a stray `sg.` (*Inf.* 8:4 `porre`); participle gender/number completed from the form |
| **f. Analytic labels on synthetic forms** | 17 | `avea` `pluperfect` → `imperfect` (4); `averien` → conditional; `fora` → `conditional` `present` with note *fora = sarebbe* (5); `fermerem`/`anderem` `subjunctive future` → indicative future; `fia` `fare` → `essere` future; Latin perfects (`Adhaesit`, `Delectasti`, `surse`) → `remote past` with note |
| **g. `pos` vocabulary closed** | 45 | Whitespace (`verb + pronoun` → `verb+pronoun`, 3); `participle`/`past participle` → `verb` + `participle` (31); `determiner`/`possessive adjective`/`demonstrative adjective` → `adjective`, `number` → `numeral`, `particle` (*Purg.* 10:44 `Ecce`) → `adverb` (11) |
| **h. `avere`-aux past participles promoted** | 32 | `adjective` → `verb` `participle` `past`, adjectival lemmas to the infinitive ([`PLAN.md`](PLAN.md) §5 Phase 1.2; *Inf.* 1:15 `compunto`, *Inf.* 8:118 `rase` `raso → radere`, *Par.* 21:92 `fisso` `→ figgere`). The ~213 `essere`-aux participles stay `adjective` until the `dep/` voice pass (Phase 4). |
| **i. `mood`/`tense` cleared on non-verbs** | 15 | Participial adjectives (*Inf.* 19:68 `corsa`, *Purg.* 12:73 `vòlto`), *Purg.* 16:35 `fummo` (noun), `e'` pronouns (*Purg.* 21:120, *Par.* 5:21); Latin *Par.* 20:105 `passuri`/`passi` became `verb` future/past participles instead |
| **j. Single-row POS / lemma fixes** | 9 | *Purg.* 3:48 `'ndarno` `andare` → `indarno`/adverb; *Purg.* 33:103 `corusco` → adjective; *Inf.* 28:122 `pesol` `pesare+lo` → `pesolo`/adjective; *Inf.* 32:100 `dischiomi` `dischiudere+me` → `dischiomare`/verb (*tu mi dischiomi*: `mi` is the preceding token); *Purg.* 32:21 `mutarsi` (blank) → `mutare+si`/`verb+pronoun` infinitive; *Purg.* 31:127 `lieta` (blank) → adjective; *Purg.* 13:148 `cheggioti` `che+ti+giovare` → `chiedere+ti`/`verb+pronoun`; *Purg.* 27:85 `allotta` `a+l'otta` → `a+la+otta`; lemma whitespace (`' mi'`, 2) |

The pronoun scope changed by three rows (`pesol`, `dischiomi` out; `mutarsi` in): see [`../case/CORRECTIONS.md`](../case/CORRECTIONS.md) pattern 7 and [`../np/CORRECTIONS.md`](../np/CORRECTIONS.md) pattern 6.

**Left as is**: 151 rows whose single-component `pos` carries a decomposed `lemma` (`scostarsi` `scostare+si` / `verb`, 96 verbs; `inver'` `in+verso` / `preposition`, 55 others). The component-count rule applies to compound `pos` only ([`PLAN.md`](PLAN.md) §3.1), and retagging the 96 verbs as `verb+pronoun` would add 96 rows to `case/`; the 151 rows are recorded here for that pass.

---

## Key Conventions & Notes

- **Precedent-grounded edits**: Every POS/lemma correction was matched against an existing unambiguous precedent row in `morph/` rather than introducing new tag labels.
- **Cross-layer propagation**: Whenever a Layer-2 edit changed a token's pronoun status or fused-clitic decomposition, corresponding rows were updated in [`../case/CORRECTIONS.md`](../case/CORRECTIONS.md), [`../np/CORRECTIONS.md`](../np/CORRECTIONS.md), and [`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md).
- **Deliberately deferred**: ~213 `essere`-aux past participles tagged `adjective` wait for the `dep/` passive/active-perfect pass ([`PLAN.md`](PLAN.md) Phase 4). ~247 relative `che`/`ch'`/`onde` tokens tagged `conjunction` while filling Layer-4 argument slots were intentionally left untouched because retagging them adds 243 rows to `case/`, which requires an independent model pass rather than circular derivation from Layer 4 (`skel` validates these forms by word form in `ItalianLanguagePack`).
