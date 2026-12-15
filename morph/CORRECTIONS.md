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

---

## Key Conventions & Notes

- **Precedent-grounded edits**: Every POS/lemma correction was matched against an existing unambiguous precedent row in `morph/` rather than introducing new tag labels.
- **Cross-layer propagation**: Whenever a Layer-2 edit changed a token's pronoun status or fused-clitic decomposition, corresponding rows were updated in [`../case/CORRECTIONS.md`](../case/CORRECTIONS.md), [`../np/CORRECTIONS.md`](../np/CORRECTIONS.md), and [`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md).
- **Deliberately deferred**: ~247 relative `che`/`ch'`/`onde` tokens tagged `conjunction` while filling Layer-4 argument slots were intentionally left untouched because retagging them adds 243 rows to `case/`, which requires an independent model pass rather than circular derivation from Layer 4 (`skel` validates these forms by word form in `ItalianLanguagePack`).
