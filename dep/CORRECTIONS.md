# dep — Layer 4 Correction Patterns

Layer 4 (`dep/<canticle>/NN.tsv`) holds Universal Dependencies trees across all 100 cantos, verified at **0 hard / 0 soft** (`dep --check`). Beyond initial structural checks, corpus-wide sweeps (multiple `obj`, finite subject agreement, multiword prepositions, `case/` reconciliation) and Layer 5's 100-canto read series surfaced and corrected systematic LLM parsing errors.

This document classifies those corrections by pattern with representative examples. For full per-row audit logs, see `git log -- dep/`.

---

## Summary by Pattern

| Pattern Category | Scope / Count | Trigger | Representative Examples (Old → New) |
| :--- | :--- | :--- | :--- |
| **1. Multiple `obj` per predicate normalization** | 203 predicates / 316 rows | Soft check "at most one `obj` per predicate" | Flattened coordinations → `conj` (88 + 11 `cc`, e.g. *Inf.* 3:103); secondary/object complements → `attr` (63, e.g. *mi chiamaste Ciacco*); reflexive clitics → `expl` (22, e.g. *tal mi fec' io*); clitic datives → `iobj` (9); partitive/locative `ne`/`vi` → `obl` (27); gapping → `orphan` (14); inverted subjects → `nsubj` (18); quoted/indirect clauses → `ccomp` (10); compound-tense `avere` mis-assemblies (4). |
| **2. Subject–verb agreement & speech-frame sweep** | 424 rows across 66 cantos (155 positions) + 18 closed | `_subject_agreement_violations` | Mis-attached subjects under poetic inversion or cross-clause coordination (*Purg.* 14:60 `sgomenta`: `conj ← veggio` 1sg → `conj ← diventa` 3sg); 99 elided speech frames (*"Ed elli a me: «…»"*) promoted to UD ellipsis conventions. The remaining 18 positions were closed via structural exemptions and Layer-2 `AD_SENSUM`/`FOREIGN` flags. |
| **3. Multiword preposition normalization** | 161 clusters / 196 rows (74 cantos) | Stacked-preposition shape sweep | Unified flat and chained stacks onto UD's opening-head `case` + `fixed` convention (e.g. *in su la cima*: `in` `case→cima`, `su` `fixed→in`). Adverb-preps (`dentro a`, `dinanzi a`, 40 clusters) stayed flat. |
| **4. `case/` annex & clitic reconciliation** | ~200+ rows (Steps 4, 6–10 & Phase 5r) | Cross-check against `case/` | Double-`obj` clitic datives → `iobj`/`obl` (26); `obl × nominative` impossible pairings resolved; `skel`-flagged and unflagged `case`/`dep` contradictions fixed (e.g. *Purg.* 14:12 `ne ditta`: `obj → iobj`, `ne fai`: `obl → obj`). |
| **5. Relative/interrogative & complement clause tags** | ~30 rows | Phase 5n/5p & Phase 7 audits | Relative/interrogative pronouns filling argument slots mistagged `mark` → `nsubj`/`obj`/`obl` (22, e.g. `che`, `qual`, `quantunque`); true clausal complements mistagged `advcl` → `ccomp`/`xcomp` (6); *Purg.* 20:93 `portar` (`conj ← sazia` → `xcomp ← Veggio`). |
| **6. Full-corpus Layer-5 read series (19 batches + Phase 7)** | ~220 rows across all 100 cantos | Layer 5 Phases 6–7 per-position reads | Copular predicate nominals normalized to `attr` and reflexive clitics `nsubj → expl` (*Inf.* 16–20, *Purg.* 21–25); comparative standard root fixed (*Purg.* 9:97 *tinto più che perso*: `tinto` promoted to `root`); hyperbaton & correlative attachments (*Par.* 7:25 `virtù`: `obl ← freno` → `obl ← soffrire`; *Par.* 11:127 `pecore`: `nsubj ← vanno` → `nsubj ← tornano`); temporal adverbial (*Inf.* 2:60 `mondo`: `nsubj → obl`). |
| **7. Entity span cross-check** | 13 rows (10 positions) | Spans of [`../entity/`](../entity/README.md) checked for a single dependency exit (2026-12-15): multi-token `proper`/`demonym` spans (150, 1 split) and periphrases whose modifiers or prepositional phrases left the span (9 positions) | *Par.* 31:107 `Iesù Cristo`: `Cristo` `appos ← Segnor` → `flat ← Iesù`; noun modifiers on the verb → `nmod` (*Inf.* 16:108 `la lonza a la pelle dipinta`, *Inf.* 27:50 `il lïoncel dal nido bianco`); adjectives → `amod` (*Par.* 26:83 `prima`, *Par.* 27:99 `velocissimo`, *Purg.* 29:26 `sola`; *Par.* 33:2 `alta` `appos` → `conj ← umile`); *Purg.* 23:4 `lo più che padre` (`più`, `che` onto `padre`); *Purg.* 11:110 `dinanzi a me` (`obl ← sonò` → `obl ← piglia`); *Purg.* 3:36 `che tiene una sustanza in tre persone` (`che` `nsubj` → `obj`, `sustanza` `obj` → `nsubj`, `persone` `obl` → `nmod`) |
| **8. Follow-ups next to entity spans** | 4 rows (2026-12-15) | Found while fixing pattern 7 | *Purg.* 11:109–111: `Colui` `nsubj` → `dislocated` (hanging topic), `Toscana` `obl` → `nsubj` (*Toscana sonò tutta*), `sen` `obj` → `expl` (impersonal `si` + `ne`, as `case/` reads it); *Par.* 26:84 `che` `mark` → `obj` of `creasse` |
| **9. Layer-2 POS-fix sync** | 3 rows (2026-12-15) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 9 | *Purg.* 27:108 `lo`, `l'` `obj` → `det` of the nominalized infinitives `vedere`/`ovrare`; *Purg.* 13:21 `dien` `case` → `aux` of the predicate `duci` (modal *dovere* as `aux`, the majority treatment) |

---

## Standing Conventions & Notes

- **`RELCL_HEAD` substantivization flag**: Used when a headless relative or substantivized element legitimately heads a nominal slot (recorded alongside Layer-2 flags in [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md)).
- **Coordinated cross-layer edits**: When a Layer-4 re-parse depended on a Layer-2 POS/lemma error (e.g. *Purg.* 20:83 `c'`, *Par.* 28:13 `tocchi`, *Par.* 28:106 `dei saper`), matching corrections were applied in [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md), [`../np/CORRECTIONS.md`](../np/CORRECTIONS.md), and [`../case/CORRECTIONS.md`](../case/CORRECTIONS.md).
