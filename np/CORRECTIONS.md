# np — Layer 3 Correction Patterns

Layer 3 (`np/<canticle>/NN.tsv`) was frozen at **418 soft violations** across all 100 cantos and driven to **0 hard / 0 soft** (`np --check`) through deterministic repairs, targeted `--fix` passes, and cross-layer alignment with Layers 2, 4, and 5.

This document classifies those corrections by pattern with representative examples. For full per-span audit diffs, see `git log -- np/`.

---

## Summary by Pattern

| Pattern Category | Scope / Count | Trigger | Representative Examples |
| :--- | :--- | :--- | :--- |
| **1. Repeat-word alignment deduplication (`--fix-repeats`)** | 204 duplicate spans (−80 soft) | Initial freeze audit | `align_chunk` collapsed repeated words in one line (e.g. `a poco a poco`) onto the first occurrence; fixed alignment to track claimed runs and deterministically reassigned existing duplicate spans. |
| **2. Function-word-head cleanup & POS-aware hints** | ~35 spans removed + `Osanna` fixed | Function-word-head reviews | Dropped redundant single-token NPs on genuine conjunctions (`che`, 12 lines) and duplicate single-token spans (20 lines, e.g. `verso di quella...`). Adding Layer-2 non-content hints to `_try_align` resolved *Par.* 7:1 `Osanna` (nesting `sabaòth` instead of heading on `Osanna`). |
| **3. Eclipsed-head nouns & coverage exemptions** | 41 spans added; 26 exempted via Layer 2 | Noun-coverage-gap pass | Non-head nouns inside 2-token title/name spans (`ser Brunetto`, `Carlo Magno`, `Michele Scotto`) received nested single-token spans (4 via `--fix`, 37 via deterministic script). Idiom nouns (`fin che`, `allotta`, 25) and split-word *Par.* 26:10 `dia` (1) were exempted via Layer-2 `NO_NP` / `CONT_NEXT` flags (see [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md)). |
| **4. Fused clitic mention sync (`--fix-clitics`)** | 94 added, 6 removed (43 cantos) + 7 follow-up rows | `case/` & Layer 5 Layer-2 retags | Symmetric `--fix-clitics` added missing `+lemma` spans and dropped stale non-pronoun ones (e.g. `+con` on `meco`) after Layer-2 fused-token fixes (`sen`, `meco`, `nol`, `ten` *Inf.* 10:23, `convienti` *Par.* 5:37, `parlonne` *Purg.* 19:47). |
| **5. Cross-layer span splits, drops & boundary fixes** | ~15 spans | Layer 4 agreement & Layer 5 100-canto reads | Dropped non-NP spans after POS/dep fixes (*Par.* 28:13 `[tocchi]`, *Par.* 21:28 `[che raggio]`, *Purg.* 20:83 `[c']`, *Inf.* 18:30 `[la gente modo colto]`); split/rewrote mis-bounded spans (*Inf.* 34:105 `[il sol tragitto]` → `[il sol]` + `[tragitto]`, *Purg.* 18:117 `[villania nostra]` → `[nostra giustizia]`, *Par.* 33:21 `[quantunque ...]` expanded); added newly exposed nouns (*Purg.* 14:90 `[reda]`, *Purg.* 31:25 `[quai fossi]`). |
| **6. Layer-2 canonicalization clitic sync** | 3 added, 4 removed (2026-12-15) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 7 | `--fix-clitics` after the lemma whitespace fix rewrote `+ mi` → `+mi` (*Purg.* 24:103 `parvermi`, *Par.* 22:152 `volgendom'`) and added `+si` for *Purg.* 32:21 `mutarsi`; the stale `+lo` on *Inf.* 28:122 `pesol` and `+me` on *Inf.* 32:100 `dischiomi` (no longer fused) were dropped by hand. |
| **7. Clitic-form lemma sync** | 40 mention texts (2026-12-15) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 8 | `+lemma` texts follow the new Layer-2 pronoun lemmas: 32 on fused tokens rewritten by `--fix-clitics` (`+me` → `+mi` on `dimmi`/`Dissemi`, `+se` → `+si` on `sen`, `+loro` → `+li` on *Inf.* 22:85 `lasciolli`); 8 legacy mentions on standalone pronouns (*Inf.* 18:64 `il` `+egli` → `+lo`, *Inf.* 23:86 `mi` `+me` → `+mi`, *Inf.* 23:128 `vi` `+voi` → `+vi`) rewritten by hand, since `--fix-clitics` only reconciles compound tokens. |
| **8. POS-fix sync** | 2 removed (2026-12-15) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 9 | Dropped the single-token span on the article `lo` in *Purg.* 27:108 (`[lo vedere]` stays) and the `+loro` mention on *Purg.* 13:21 `dien` (now *dovere*, no longer fused) |
| **9. Enclitic-verb clitic sync** | 98 added (2026-12-15) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 10 | `--fix-clitics` added the `+lemma` mentions of the 94 verbs retagged `verb+pronoun` (`+si` on `scostarsi`, `+mi` on `femmi`; two each on `portandosene`, `vassene`, `ridurlasi`, `Védeisi`) |
| **10. Voice-pass sync** | 1 added (2026-12-15) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 11 | *Inf.* 19:129 `[tragetto]`, now a noun (*è tragetto*, *is a crossing*) |
| **11. Relative `che`/`onde` unification sync** | 11 removed, 1 rewritten (2026-12-16) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 13 | Dropped the spans headed by a `che` now tagged `conjunction`, as in pattern 2: single-token `[che]` (9), *Inf.* 3:44 `[lor che lamentar li fa sì forte]` (consecutive, not a relative clause), *Purg.* 28:118 `[saper dei che la campagna santa]` (completive). *Purg.* 25:5 `[che che li appaia]` → `[che li appaia]`, headed by the indefinite second `che`. |
| **12. Bracket census sync** | 14 added (2026-12-16) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 17 | *Par.* 26:120 `[sol]`, now a noun; `+ti`/`+ne` mentions for the six `ten` and `+ti` for *Merrenti* (`--fix-clitics`) |
| **13. Bracket census sync, second round** | 1 removed, 1 narrowed (2026-12-16) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 18 | *Par.* 19:63 `[èli]` removed (a verb); *Par.* 22:109 `[tanto tratto]` → `[tanto]` (*tratto* a participle) |
| **14. *se'* a verb** | 2 removed (2026-12-16) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 19 | *Inf.* 32:66 `[tosco se']` and `[se']` removed: *se tosco se'* is "if you are Tuscan", *se'* = *sei*. |
| **15. *atar* a verb** | 1 narrowed (2026-12-16) | [`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 24 | *Purg.* 11:34 `[loro atar]` → `[loro]`: *atar* is the infinitive *aitare*, *loro* its dative object. |

---

## Standing Convention Note

- **Inferno 18 & 23 single-token `+lemma` spans (160 rows)**: Two cantos carry synthetic `+lemma` mentions on ordinary single-token pronouns (`che`/`io`/`si`) alongside regular NPs. Because they pass all checks and reflect a canto-local build convention rather than a Layer-2 mismatch, `--fix-clitics` only drops stale mentions on compound-POS hosts and leaves these untouched.
