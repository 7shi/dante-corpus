# case — Pronoun Case Annex Correction Patterns

The `case/` annex (`case/<canticle>/NN.tsv`, ~13,125 pronoun tokens / ~13,189 case values across all 100 cantos) is a permanent Layer-2 sibling extension verified at **0 hard** (`case --check`). After its initial corpus pass and freeze (Steps 1–3), cross-layer audits against `dep/`, `morph/`, and `skel/` identified recurring LLM case errors that were corrected in place.

This document classifies those corrections by pattern with representative examples. For full per-token audit logs and step-by-step measurements, see `git log -- case/`.

---

## Summary by Pattern

| Pattern Category | Scope / Count | Trigger | Representative Examples (Old → New) |
| :--- | :--- | :--- | :--- |
| **1. Bare clitic `accusative` ↔ `dative` valency errors** | ~65 rows (Steps 6, 8, 10, multiple-`obj` & reads) | Valency & transitivity check against `dep` | Plain transitives & intransitive-infinitive causatives misread as dative (*m'avea 'mmonito*, *mi fa sicuro*: `dative → accusative`); dative of possession / affected person / transitive-infinitive causee misread as accusative (*Inf.* 8:93 `li` in *che li ha' iscorta sì buia contrada*, *Purg.* 33:18 `mi` in *li occhi mi percosse*: `accusative → dative`). |
| **2. Subject pronouns misread as `accusative`** | ~35 rows (Steps 7, 9, multiple-`obj`) | `accusative`-vs-`nsubj` & word-order audit | Relative/demonstrative subjects where the object slot is already filled (*Inf.* 31:116 `che`, *Inf.* 33:5 `che`), plain subjects (*Inf.* 19:52 `el`, *Inf.* 5:90 `noi`), and `si`-passive promoted subjects (*Inf.* 3:96 `ciò`, *Par.* 2:65 `li quali`): `accusative → nominative`. |
| **3. Postposed / inverted subjects & objects (`nominative` ↔ `accusative`)** | ~25 rows (Steps 7, 8, reads) | `nominative`-vs-`obj` & Layer 5 reads | Object misread as subject under poetic inversion (*Purg.* 19:144 `lei`, *Par.* 1:90 `che`, *Purg.* 31:15 `quale`: `nominative/ablative → accusative`); postposed subject misread as oblique/accusative (*Purg.* 5:135 `colui`: `→ nominative`). |
| **4. Tuscan `ne` (= *ci*) & fused enclitic values** | ~10 rows (Steps 10, multiple-`obj`, reads) | Rule-U / Phase 5r & Layer 5 reads | *Purg.* 14:12–13 `ne` (*ne consola*, *ne ditta*, *ne fai maravigliar*: `ablative → accusative/dative`); *Inf.* 29:125 `Tra'mene` (`accusative+ablative → dative+ablative`, ethical dative). |
| **5. Layer-2 scope shifts (additions, drops & chunk regen)** | ~65 rows across Steps 3, 5, membership & reads | Upstream `morph/` POS & fused-token fixes | Added rows for newly exposed pronouns/enclitics (32 from Layer-5 membership audit, e.g. `onde`, proclitic `l'`/`la`; *Inf.* 10:23 `ten`; *Par.* 5:37 `convienti`; *Par.* 10:147 `ch'`; 20-line chunk regen after `meco`/`teco`/`seco` normalization). Dropped rows retagged out of pronoun scope (*Purg.* 20:85 `men` → adverb; *Par.* 26:79 `mei`/`che`; *Par.* 9:135 `lor` `det:poss`). |
| **6. Entity span cross-check** | 1 row (2026-12-15) | Matching `dep/` re-parse | *Purg.* 3:36 `che tiene una sustanza in tre persone`: the substance is the subject, `che` (the way) the object (`nominative → accusative`) |
| **7. Layer-2 canonicalization scope sync** | 3 rows (2026-12-15) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 7j | Added *Purg.* 32:21 `mutarsi` (`mutare+si`, *prima che possa tutta in sé mutarsi*) `reflexive`; dropped *Inf.* 28:122 `pesol` (`pesolo`, adjective: *pesol con mano*) and *Inf.* 32:100 `dischiomi` (`dischiomare`, verb: *perché tu mi dischiomi*) |
| **8. Scope sync for POS fixes** | 4 rows removed (2026-12-15) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 9 | Tokens that left the pronoun class: *Purg.* 27:108 `lo`, `l'` (articles), *Par.* 2:109 `ne` (preposition), *Purg.* 13:21 `dien` (*dovere*) |
| **9. Scope sync for enclitic verbs** | 94 rows added (2026-12-15) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 10 | Verbs retagged `verb+pronoun` entered scope, valued like their existing fused counterparts: every `si` `reflexive` (incl. impersonal *Purg.* 4:25 `Vassi`/`discendesi`/`montasi`); reflexive `mi`/`ti` `reflexive` (*Par.* 14:83 `vidimi`, *Par.* 30:86 `chinandomi`, *Inf.* 31:73 `Cércati`, `Fatti`, `Ricorditi`); *Inf.* 15:12 `félli`, *Par.* 7:17 `raggiandomi`, *Par.* 23:96 `cinsela` `accusative`; *Par.* 15:90, 24:56 `femmi` `dative`; *Par.* 23:51 `ridurlasi` `accusative+dative` (like `porsila`); `portandosene`/`vassene` `reflexive+ablative` (like `Vattene`); *Purg.* 22:112 `Védeisi` `locative+reflexive` |
| **10. Scope sync for the voice pass** | 8 rows added (2026-12-15) | [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 11 | `e'` tagged `essere` became the subject pronoun: *Inf.* 25:94, *Purg.* 3:55, 3:132, 6:21, *Par.* 12:9, 13:122, 15:17, 20:36 `nominative` |

---

## Standing Structural Decisions & Verified Residue

- **No physical merge into `morph/*.tsv` (Step 5)**: `case/` remains a separately hashed Layer-2 sibling extension (matching `np/`, `dep/`, `skel/`) with one row per in-scope token and `+`-joined values for fused tokens. Two attempted full-corpus prompt regenerations were measured and rejected, and `case/case.py`'s prompt was reverted to match the frozen artifact.
- **Vocabulary (`locative` retained)**: The closed case set is `nominative`, `accusative`, `dative`, `genitive`, `ablative`, `locative`, `reflexive`, `vocative`.
- **Verified structural residue (~31 contradictions / ~26 impossible pairings against `dep`)**: Intentionally left untouched where `case` and `dep` encode different syntactic scopes rather than errors:
  - **Accusative-and-infinitive** (*Inf.* 22:32 *vidi uno aspettar*): matrix object (`accusative`) vs. infinitive `nsubj`.
  - **Fused infinitive + clitic** (*Purg.* 8:45 *vedervi*, *Par.* 29:92 *seminarla*): component-level enclitic case vs. token-level clause `deprel`.
  - **Free relatives & causative causees** (*Par.* 32:56 *quantunque vedi*, *Par.* 2:51 *altrui*): dual matrix/embedded roles.
  - **Comparative standards & Latin quotations** (*Purg.* 8:13 *'Te lucis ante'*).
