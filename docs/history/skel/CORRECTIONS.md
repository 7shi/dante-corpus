# skel — Layer 5 Correction Patterns

This document classifies the corrections applied to Layer 5 (`skel/<canticle>/NN.tsv`) LLM-generated predicate-argument tables: first the December 2026 deterministic canonicalization pass (`76e3c8d`), followed by the historical manual/cross-layer correction patterns from Phases 5–7.

For full per-position historical logs, see `git log -- skel/`. For the current architecture and 28-rule grammar specification, see [`ARCHITECTURE.md`](ARCHITECTURE.md) and [`RULES.md`](../../rules/RULES.md). For narrative history, see [`HISTORY.md`](HISTORY.md).

---

## 1. Canonicalization Pass (2026-12-07, Commit `76e3c8d`)

Commit `76e3c8d` regenerated all 100 `skel/<canticle>/NN.tsv` files via `dante_corpus.skel.canonicalize_unit()` (100 files changed, `+6,015 / −7,146` lines; predicate tuples `19,051 → 17,840`, non-empty argument rows `40,264 → 39,059`; verified at `0 hard / 0 soft`), replacing legacy tolerance patches with the 28-rule specification while preserving validated pro-drop and control subject resolutions (`S1`–`S3`).

| Pattern Category | Rule(s) | Corpus Impact (`76e3c8d~1` → `76e3c8d`) | Representative Examples |
| :--- | :---: | :--- | :--- |
| **1. Copular head unification & duplicate removal** | `D3`, `D4` | **886** nominal-headed predicates promoted onto overt copula verbs; **310** duplicate copular predicates removed (`82` `cop` pairs, `174` `attr` duplicates, `54` coordinated copular nominals); **502** standalone non-verbal `xcomp` predicates folded into parent `attr` (`+87` `attr`, `32` `xcomp → attr`) | *Inf.* 1:7 `amara` → `è`; *Inf.* 1:73 `Poeta` → `fui`; *Inf.* 1:4 `cosa` & *Inf.* 1:78 `cagion` dropped; *Inf.* 1:63 `fioco` folded into `parea` |
| **2. Non-predicate & auxiliary tuple removal** | `D1`, `D2` | **115** standalone `aux` predicates merged into lexical heads; **292** spurious non-predicate / modifier / appositive tuples removed (`146` `conj`, `33` `obl`, `27` `nsubj`, `26` `appos`, `19` `advmod`, `17` `amod`, `12` `obj`, `9` `cop`, `3` `nmod`) | *Inf.* 1:121 `vorrai` (`aux`), *Inf.* 1:69 `mantoani` (`conj`), *Inf.* 2:100 `nimica` (`appos`) dropped |
| **3. Fused enclitic (`verb+pronoun`) & `expl` clitic normalization** | `D10`, `D11`, `D12` | **377** omitted bound enclitic arguments restored from `case/` (`169` `obj`, `159` `iobj`, `49` `obl`); **68** reflexive-voice `expl` (`case=reflexive`) arguments removed (`56` `obj`, `9` `subj`, `3` `iobj`); **36** non-reflexive participant `expl` arguments restored (`29` `obl`, `4` `obj`, `3` `iobj`) | *Inf.* 1:67 `Rispuosemi +iobj`, *Inf.* 1:111 `dipartilla +obj`, *Inf.* 2:28 `Andovvi +obl`; *Inf.* 3:126 `volve -obj` (`si`); *Inf.* 3:118 `vanno +obl` (`ne`) |
| **4. Clausal complement (`ccomp` / `xcomp`) restoration & pruning** | `D8` | **857** omitted clausal complements restored (`734` `ccomp`, `123` `xcomp`); **187** spurious / non-complement clausal links removed (`134` `ccomp`, `53` `xcomp`) | *Inf.* 1:4 `dir +ccomp=(4,6)`, *Inf.* 1:67 `Rispuosemi +ccomp=(67,6)`, *Inf.* 1:50 `sembiava +xcomp=(50,2)` |
| **5. Preposition canonicalization & argument role realignment** | `N3`, `N4`, `D7`, `D9` | **674** `obl:<prep>` labels canonicalized (lemma and multi-word `fixed` stacks); **~760** cross-role realignments to match `dep/` and `case/` (top: `97` `iobj → obl:a`, `84` `attr → obj`, `77` `iobj → obl`, `64` `attr → xcomp`, `56` `obj → iobj`, `48` `attr → subj`, `40` `ccomp → xcomp`, `40` `subj → obj`, `38` `obl:a → iobj`, `34` `obj → subj`) | *Inf.* 1:46 `obl:contra → obl:contro`; *Inf.* 1:62 `obl:a → obl:dinanzi`; *Inf.* 1:90 `fa: obj → iobj`; *Inf.* 4:19 `elli: iobj → obl:a` |
| **6. Subject, oblique, and object slot cleanup** | `D13`, `D14`, `S1`–`S4`, `N1`, `N2` | **648** inconsistent/spurious overt `subj` rows removed (including agreement-clashing coordinate inheritance `S4`), **324** pro-drop `subj=(0,0)` added, **271** non-finite `subj=(0,0)` removed (`+57` cleared to empty role), **134** omitted overt `subj` restored; excess/duplicate `obl` (`−711 / +138`), `obj` (`−311 / +46`), `attr` (`−240`), and argumentless placeholder rows (`+66 / −35`) normalized | *Inf.* 1:51 `fé` (`−subj=(49,4)` → `+subj=(0,0)`); *Inf.* 1:101 `saranno` (`+subj=(100,4)`); *Inf.* 1:46 `venisse −obl:con` |

---

## 2. Historical Manual & Cross-Layer Corrections (Phases 5–7, `5,919 → 0`)

Before canonicalization, Phases 5–7 drove legacy soft violations from `5,919` to `0` through targeted manual edits and upstream retags:

| Pattern Category | Scope / Count | Representative Examples |
| :--- | :--- | :--- |
| **1. Missing arguments & coordinate subjects (Phase 7)** | ~45 positions (6 read censuses) | Supplied omitted locative/temporal/directional obliques (*Inf.* 10:93 `colui +obl=(91,5)`, *Purg.* 1:102 `porta +obl=(100,3)`), coordinate subjects (*Purg.* 25:49–50, *Par.* 11:92), and speech objects (*Inf.* 16:80 `rispuoser`, *Par.* 4:30 `dico`). |
| **2. Role mismatches & inverted `subj` / `obj` (Phase 7)** | ~35 positions | Fixed poetic inversion of subject and object (*Inf.* 4:27 `facevan`, *Inf.* 17:89 `fé`, *Purg.* 5:14 `crolla`), dative causees (`obj → iobj`, *Par.* 33:96 `fé`), and partitive/prepositional subjects (*Par.* 1:79 `parvemi`). |
| **3. Spurious arguments & non-complement clauses (Phase 7)** | ~25 positions | Dropped adverbial/conditional/consecutive clauses misregistered as `ccomp`/`xcomp` (*Inf.* 22:84 `fé`, *Purg.* 9:72 `maravigliar`, *Purg.* 5:48 `venian`), vocatives as `obj` (*Purg.* 27:10 `morde`), and idiom objects (`non so che`, *Purg.* 24:107). |
| **4. Structural outliers & `dual_role` contradictions (Phase 7)** | 18 positions | Resolved 3 `dual_role` contradictions (*Par.* 23:107 `dia`, *Par.* 29:105 `gridan`, *Par.* 31:124 `aspetta`), 7 structural outliers (`extra_tuple`/`missing_tuple`/non-NP args, e.g. *Inf.* 30:59 `perché`, *Purg.* 31:15 `mestier`), and 8 verbless speech frames (`io: subj=(0,0), ccomp=(...)`, e.g. *Inf.* 7:49, *Purg.* 6:49). |
| **5. Upstream cross-layer retags (Phases 5–7)** | >200 positions across 100 cantos | Surfaced and corrected upstream errors in [`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) (multiple `obj`, agreement sweep, speech frames, 19-batch read series, Phase 7 refusal/read retags), [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md), [`../np/CORRECTIONS.md`](../np/CORRECTIONS.md), and [`../case/CORRECTIONS.md`](../case/CORRECTIONS.md). |

---

## 3. Entity Span Cross-Check (2026-12-15)

Multi-token `proper`/`demonym` mentions of [`../entity/`](../entity/README.md) (150 spans) were checked against the stored arguments; one name had a stored citation of its `flat` dependent instead of its head (the only such rows in the corpus). `validate_unit()` had accepted them because `N1` normalizes a `flat` dependent onto its head; the stored rows now equal `derive_unit()`, so `N1` fires twice less (369 → 367).

| Position | Old → New |
| :--- | :--- |
| *Par.* 15:112 `Bellincion Berti` | `andar`, `cinto`: `subj=(112,2)` `Berti` → `subj=(112,1)` `Bellincion` |

A second pass required every entity mention to have one dependency head (2,894 mentions; 11 periphrases had two or three). The `dep/` fixes ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 7) changed `derive_unit()` in four units; the stored rows were brought in line with it (two of the removed obliques had been accepted by validation, not derived):

| Position | Old → New |
| :--- | :--- |
| *Inf.* 16:108 `prender` | `−obl:a=(108,6)` `pelle` (now `nmod` of `lonza`) |
| *Inf.* 27:50 `conduce` | `−obl:da=(50,5)` `nido` (now `nmod` of `lïoncel`) |
| *Purg.* 3:36 `tiene` | `subj=(36,1)` `che` → `subj=(36,4)` `sustanza`; `obj=(36,4)` → `obj=(36,1)`; `−obl:in=(36,7)` |
| *Purg.* 11:109–110 | `obl=(110,1)` `dinanzi` moves from `sonò` to `piglia` |

Follow-ups ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 8) changed rule `D13`: a conjunct with an impersonal `si` (`expl:impers`, or `expl` flagged `impersonal` in `morph/`) no longer inherits its coordinate subject (*e ora a pena in Siena sen pispiglia* has no subject; it had inherited `Toscana`). Eight stored subjects had been inherited that way and were kept only as `S1` resolutions; each was read:

| Position | Old → New |
| :--- | :--- |
| *Purg.* 11:110–111 | `sonò`: `subj=(109,1)` `Colui`, `obl=(110,4)` → `subj=(110,4)` `Toscana`; `pispiglia`: `subj=(109,1)` → `∅`, `obj=(111,7)` → `obl=(111,7)` |
| *Par.* 26:84 `creasse` | `+obj=(84,1)` `che` |
| Impersonal `si`, inherited subject dropped (6) | *Purg.* 20:116 `grida` (`Polinestòr`), *Par.* 5:48 `favella` (`ultima`), *Par.* 6:110 `creda` (`figli`), *Par.* 9:135 `studia` (`Evangelio`), *Par.* 15:95 `convien` (`Quel`), *Par.* 28:49 `puote` (`ciò`) → `∅` |
| Kept | *Purg.* 17:138 `si ragiona` (passive `si`; `amor` is the notional subject); *Purg.* 25:38 `si rimane` (pronominal, not impersonal: the `morph/` flag was removed, so `D13` derives `che` again) |

## 4. Layer-2 Canonicalization Sync (2026-12-15)

The in-place `pos`/`mood`/`tense` canonicalization of `morph/` ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 7) changed `derive_unit()` in nine units, and `canonicalize_unit()` was re-applied to each (8 rows changed, 2 added, 2 removed). Participles promoted to `verb` now take a control/adnominal subject (`S2`/`S3`) where they had a pro-drop `∅`, a non-finite infinitive no longer carries its enclitic's person, and two tokens that left the fused `verb+pronoun` class lost their self-cited enclitic argument (`D10`). Re-applying `canonicalize_unit()` to every unit of the corpus afterwards changes nothing. In the live census `D14` fires 4,205 → 4,104 and `S2` 566 → 582, because 96 non-finite fused verbs no longer carry the enclitic's `person`; no rule went to 0.

| Position | Old → New |
| :--- | :--- |
| *Inf.* 10:90 `mosso` | `subj=∅` → `subj=(89,5)` `io` |
| *Inf.* 24:94 `legate` | `subj=∅` → `subj=(92,2)` `genti` (`avere`-aux participle, now `verb`) |
| *Inf.* 33:11 `venuto` | `subj=∅` → `subj=(10,5)` `tu` |
| *Inf.* 34:90 `vidili` | `subj=∅` → `subj=(88,1)` `Io` (host now 1 sg., was the enclitic's 1 pl.) |
| *Par.* 25:55 `conceduto` | `subj=(55,5)` `che` → `subj=(52,2)` `Chiesa` |
| *Par.* 8:38 `piacerti` | `−subj=(39,6)` `poco`: an `S1` resolution grafted onto the enclitic's person; *per piacerti* is an infinitive whose subject (*noi*) is outside the `S2` chain |
| *Purg.* 7:92 `negletto` | `+obj=(92,4)` `ciò` (*d'aver negletto ciò*, `avere`-aux participle, now `verb`) |
| *Inf.* 28:122 `pesol`, *Inf.* 32:100 `dischiomi` | `−obj` self-citation (no longer `verb+pronoun`) |
| *Purg.* 27:108 `vedere`, `ovrare` | `−subj=∅`, `−obj=(108,2)`/`(108,6)`: `lo`/`l'` became articles ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 9), so the nominalized infinitives are no longer predicates; they remain the subjects of `appaga` |
| *Inf.* 15:12 `félli`, *Par.* 7:17 `raggiandomi`, *Par.* 23:96 `cinsela`; *Par.* 15:90, 24:56 `femmi`; *Par.* 23:51 `ridurlasi`; *Purg.* 4:9 `vassene`, *Purg.* 22:112 `Védeisi` | `+obj`; `+iobj`; `+obj`+`iobj`; `+obl` self-citations (`D10`): the tokens became `verb+pronoun` ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 10) |

## 5. Voice Pass Sync (2026-12-15)

The `dep/` voice pass ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 10) and its Layer-2 fixes ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 11) changed `derive_unit()` in 25 units, and `canonicalize_unit()` was re-applied to each. `aux:pass`, `nsubj:pass` and `obl:agent` derive exactly as `aux`, `nsubj` and `obl` did, so the changes come from three sources:

- **New copulas (`D3`, 973 → 989)**: under real adjectives and the nouns that were mis-tagged verbs, the predicate moves from the adjective to `essere`, which takes the adjective as `attr` (*Inf.* 10:112 *fui muto*, *Inf.* 34:129 *è noto*, *Par.* 17:18 *son presenti*, *Par.* 7:127 *furon creature*, *Inf.* 22:139 *fu ... sparvier*, *Inf.* 33:7 *esser dien seme*).
- **Participles promoted to `verb`**: they now head their own predicate where they have arguments (*Inf.* 10:111 *è co' vivi ancor congiunto*, *Inf.* 22:124 *ciascun di colpa fu compunto*).
- **`e'` as a subject pronoun**: the pro-drop `∅` resolves to `e'` (*Inf.* 25:94, *Purg.* 3:55, 3:132, 6:21, *Par.* 13:122, 15:17); *Purg.* 9:43 *Dallato m'era*: the arguments move to `era`.

## 6. Relative `che`/`onde` Sync (2026-12-16)

The relative pass ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 12) changes no derivation for the 232 retagged tokens, because `ItalianLanguagePack` already recognizes `che`/`onde` by word form. Only the 12 conjunctions whose `dep/` attachment was fixed ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 11) changed `derive_unit()`, in 5 units, and `canonicalize_unit()` was re-applied to each: *Inf.* 34:60 `rimanea` takes `schiena` as `subj`; *Purg.* 2:68 `era` becomes the `ccomp` of `accorte`; the `obl`/`subj` that the conjunction filled is dropped in *Purg.* 31:73, *Par.* 9:24 and *Par.* 10:80.

## 7. Relative `che`/`onde` Unification Sync (2026-12-16)

The unification ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 13) left 32 soft violations, all from the `dep/` fixes that came with it ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 12). `canonicalize_unit()` was re-applied to the 26 units involved (32 files). Conjunctions no longer fill a slot (*Inf.* 2:117, *Purg.* 7:107, 13:99, 14:122, 24:125, *Par.* 4:7, 27:6) or become a pro-drop subject (*Inf.* 20:37); relatives now filed as `obl` gain that argument (*Purg.* 9:13, 22:13, *Par.* 16:36, 16:146, 23:5, 23:6, 33:135); subject, object and oblique swap where the relation was fixed (*Inf.* 10:100, 19:96, *Purg.* 20:82, 23:126 with `torti` `attr`, 32:124, *Par.* 2:87, 12:9, 22:36, 28:81); *Purg.* 25:4 drops the predicate minted on `per che`.

Rule BT (`_free_relative_matrix_head` in `dante_corpus/skel/rules.py`) recognized a relative by the note `relative`, which pattern 13 drops. It now also reads `pos` `relative pronoun` (`_marked_relative`), with a test; the census is unchanged by this.

## 8. Relative `cui`/`quale` Sync (2026-12-16)

The retagging ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 14) changes no unit's violations: rule BT reads a `relative pronoun` `pos` as relative (§7), and the free-relative `chi` it accepts stays `pronoun`. Two units follow the `dep/` fixes ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 13): *Inf.* 1:117 `grida` takes `ch'` as `subj` in place of `ciascun`, dropping the `obj`; *Par.* 11:46 `sente` gains `onde` as `obl`. Census: no rule drops to zero (`S1` 872 → 867 units, `D7` −1, `D8` +1).

## 9. Distributive Subject Sync (2026-12-16)

The two `appos` fixes ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 14) each drop a second `subj` row: *Inf.* 13:107 `appesi` keeps `corpi`, *Inf.* 22:119 `volse` keeps `ciascun`. `canonicalize_unit()` on both units gives the same rows. Census: `D7` −2, no other rule changes.

## 10. Flat Coordination Sync (2026-12-16)

Flattening chained coordination ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 15) moved each later conjunct from its predecessor to the first conjunct. Rule `D13` walked `conj` ancestors and stopped at an earlier sibling conjunct that had its own subject, which on a chain had been the head and the donor: 137 inheritances fell to `D14` pro-drop and survived only as `S1` resolutions. `D13` now searches the earlier sibling conjuncts nearest first, then the first conjunct, then outward through a nested coordination, stopping at a `mark`-bearing conjunct (`dante_corpus/skel/derive.py`, registry text, tests). That recovers the chains and also covers the coordinations that were flat already.

Four units then diverged. Two were `dep/` errors, fixed there (pattern 15); `canonicalize_unit()` was re-applied to the three units still in violation:

| Position | Old → New |
| :--- | :--- |
| *Inf.* 23:107 `fummo` | `subj=(103,1)` `Frati` (the predicate of *Frati godenti fummo*) → `subj=(104,1)` `io` (*io Catalano e questi Loderingo*) |
| *Inf.* 30:99 `gittan` | `subj=(97,2)` `una` → `∅` (3pl: *l'una … l'altr'*) |
| *Par.* 29:35 `strinse` | `subj=∅`, `obl=(35,4)` → `subj=(35,4)` `potenza` |

*Par.* 17:92 `disse`, now `parataxis`, derives `∅` again; its stored `subj=(88,3)` `t'` stays as an `S1` resolution and is not the speaker. Census against §9: `D13` 1139 → 1173, `D14` 4100 → 4067, `S1` 492 → 472, `S4` 101 → 119, `S2` 581 → 590, `N1` 367 → 365, `D1` +1, `D6` −1, `D7` +1, `D8` −1, `V2`/`V3` −1.

## 11. Coordinator Sync (2026-12-16)

[`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 16 turned 392 same-relation sisters joined by a `cc` into coordinations. Where the stored skeleton held one argument per sister, the later ones now cite a conjunct of an argument already present; `canonicalize_unit()` was re-applied to the ten units that `skel --check` then flagged (a role mismatch on the conjunct, or an `xcomp` now reached through its first conjunct):

| Position | Old → New |
| :--- | :--- |
| *Inf.* 2:62 `impedito` | `obl=(62,4)` dropped (conjunct of `ventura`) |
| *Inf.* 28:9 `fu`, 28:15 `accoglie` | `obl:per=(10,8)`, `obl=(17,4)` dropped |
| *Purg.* 10:31 `esser`, 14:141 `feci`, 30:20 `gittando` | `obl` on the second conjunct dropped |
| *Purg.* 26:32 `basciarsi` | `xcomp` of `veggio` dropped; `subj=(32,2)` added |
| *Purg.* 32:17 `tornarsi` | `xcomp` of `vidi` and `obl:con=(18,7)` dropped; `subj=(17,3)` added |
| *Par.* 13:8 `basta` | `obl=(8,6)`, `obl=(8,8)` dropped (conjuncts of `cielo`) |
| *Par.* 14:2 `movesi`, 14:7 `nacque`, 14:10 `dice` | `obl:da=(1,8)`, `obl:di=(8,6)`, `obl=(11,6)` dropped |
| *Par.* 20:55 `segue` | `obl=(55,9)` dropped |

The other units keep their stored citations of the later conjuncts, which `N1` now folds onto the coordination head. Census against §10: `N1` 365 → 607 firings (removal violations 5 → 239), `D7` 20856 → 20763, `D8` 9408 → 9251, `N4` 1418 → 1399, `D1` 14332 → 14317, `D6` 3034 → 3049, `D4` 512 → 509, `D13` 1173 → 1175, `D2` removal 36 → 40, `S1`/`S2` removal +2, `V2` −11, `V3` −13.

## 12. Gapped Remnant Sync (2026-12-16)

[`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 17 made the remnants of gapped conjuncts `orphan` of the conjunct, where they had hung on the first clause's predicate. The stored arguments that cited them on that predicate became `extra_arg` and were deleted, one row each, without re-canonicalizing the unit (which would also drop validated conjunct arguments such as *Par.* 16:59 `benigna`):

| Position | Dropped |
| :--- | :--- |
| *Inf.* 11:35 `danno` | `obl:in=(35,8)` *avere* |
| *Inf.* 12:1 `Era` | `obl:per=(2,5)` *quel* (now on *tal*) |
| *Inf.* 25:146 `fossero` | `subj=(146,5)` *animo* |
| *Inf.* 31:46 `scorgeva` | `obl:per=(48,4)` *coste* |
| *Purg.* 22:149 `fé` | `obl:con=(150,4)` *sete* |
| *Purg.* 29:142 `vidi` | `xcomp=(144,1)` *venir* |
| *Par.* 16:65 `sarieno` | `obl:in=(66,4)` *Valdigrieve* |
| *Par.* 27:82 `vedea` | `obl:di=(83,6)` *qua* |

The elided clause has no predicate in the skeleton, so its remnants are not arguments; the conjunct itself keeps its citation through the coordination. Full UD promotion (remnant as `conj` of the first predicate) was rejected because `D15` pairs remnants with slots by position; §17 has `D15` read the conjunct on its anchor instead. Census against §11: `D15` 13 → 14 (*Purg.* 33:117, whose stored tuple is kept), `D7` 20763 → 20760, `D8` 9251 → 9244, `D1` 14317 → 14315, `D2` 295 → 297, `D6` 3049 → 3048, `S2` 590 → 592, `S3` 155 → 152, `N4` 1399 → 1398, `V2` −7, `V3` −8.

## 13. First-Conjunct Sync (2026-12-16)

[`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) patterns 18–20 moved prepositions, made the first conjunct head its coordination, and re-read `ten` as a clitic. Four derivation changes came with them:

- **`D15` reads backward gapping.** When the gapped clause comes first it heads the coordination, and the full predicate is its `conj`; that predicate's slots are now filled a second time from its head's remnants (*Inf.* 25:91 *Elli 'l serpente e quei lui riguardava*, *Inf.* 19:114, *Purg.* 27:108).
- **`D13` skips an impersonal predicate** (`convenire`, `bisognare`, `occorrere`) with a clausal complement: *e però … convien che … si penta* (*Inf.* 11:42) no longer takes *omo*.
- **`D13` stops at a nominal donor across asyndeton.** A verbal conjunct without its own `cc` does not inherit from a non-verbal (copular, adjectival) conjunct: *l'altra era d'argento; … fece a la porta* (*Purg.* 9:120). Censused: 28 inheritances blocked, about 20 of them wrong (*Inf.* 17:41 *parlerò* ← *ragionamenti*, *Purg.* 1:81 *piega* ← *editti*, *Purg.* 21:97 *dico* ← *faville*) and about 7 right (*Inf.* 18:26, 26:110, *Purg.* 19:21, 31:108); the stored tuples keep their subjects either way.
- **Rule V reads a copular host through its copula.** The control walk looked up the host's derived tuple, which sits on the copula (*Noi siam di voglia a muoverci sì pieni*, *Purg.* 18:115).

Stored tuples were then synced row by row from `skel --check`, never by re-canonicalizing a unit: subjects the inversion now inherits (*Par.* 3:35 *cominciai* ← *io*, *Par.* 21:5 *cominciò* ← *quella*); roles a moved preposition qualifies (*Inf.* 31:10 `obl:che` ×2, *Par.* 10:65 `obl:di` ×2, *Par.* 23:6 `obl:in`); *Purg.* 6:102 `aggia` `obl=(102,7)`; *Purg.* 31:25 `attraversati` `obl:per=(22,9)`; *Purg.* 31:109 `Merrenti` `obj` (its fused `ti`); the `ten` clitics as arguments of their hosts (6) and the two `ten` tuples dropped (*Inf.* 20:128, *Par.* 10:101); dropped *Purg.* 14:63 `priva` `obl:di=(63,7)` (now an orphan) and *Purg.* 29:85 `cantavan` `ccomp=(87,1)` (the second conjunct). Census against §12: `D13` 1175 → 1140, `D14` 4067 → 4102, `D6` 3048 → 3062, `D15` 14 → 16, `D16` 8 → 9, `D5` 7 → 9, `D11` 59 → 63, `S1` 472 → 505, `S2` 592 → 588, `S4` 119 → 110, `N1` 607 → 623.

## 14. Census Attachment Sync (2026-12-16)

[`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 21 re-attached the census residue one position at a time; no derivation rule changed. Stored tuples were synced row by row from `skel --check`: *Inf.* 16:31 `pieghi` `obl` and *Inf.* 29:86 `cominciò` `ccomp=(87,3)` dropped (a subject of *rende*, a conjunct of the relative); *Purg.* 10:60 `faceva` `subj` *gente* → *tutta*, and *partita*'s subject dropped; *Par.* 16:54 `aver` takes `obl:a` *Galluzzo*, *Trespiano* from *vicine*; *Par.* 19:63 `èli` a predicate with `∅`, and *vede* loses `subj=èli`; *Par.* 22:95 the copula *fu* takes *mirabile*'s tuple (`subj` *Iordan*, `attr`, `xcomp`), *vòlto* `attr` *retrorso*; *Par.* 22:109 `tratto` takes *messo*'s `obj` and `obl:in`; *Purg.* 6:147 `rinovate` a predicate (`subj` *tu*, `obj` *membre*); *Inf.* 5:121 `quella` `obj` → `ccomp`, its `subj=dottore` dropped, and the verbless quote head *dolore* gets an empty tuple so the `ccomp` cites a predicate. Census against §13: `D13` 1140 → 1137, `D14` 4102 → 4108, `D4` 509 → 511, `D6` 3062 → 3063, `S1` 505 → 509, `S2` 588 → 586, `N1` 623 → 626.

## 15. Quote-Edge Root Sync (2026-12-16)

[`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 22 made the narration after a quote a root of its own instead of a `conj`/`parataxis` of the quote's predicate; no derivation rule changed. `D13` had given 7 of those narration verbs a subject from inside the quote through the wrong coordination, and with the coordination gone derive gives `∅`; the stored subjects were set to match, row by row: *Inf.* 6:57 `fé` (*io*), *Inf.* 9:48 `tacque` (*Tesifón*), *Purg.* 23:121 `mostrai` (*costui*), 23:131 `addita'` (*Virgilio*), *Purg.* 24:63 `tacette` (*Io*), 24:89 `drizzò` (*ruote*), *Par.* 17:92 `disse` (*t'*). *Purg.* 3:44–45 `chinò`, `disse`, `rimase` already stored `∅` and now agree with derive. `skel --check` tolerated the inherited subjects (an overt subject where derive gives `∅` is a licensed resolution), so they surfaced only by diffing derive on the old and new trees. Census against §14: `D13` 1137 → 1128, `D14` 4108 → 4117, `D1` 14315 → 14326, `D6` 3063 → 3052, `S1` 509 → 508, `S4` 110 → 107.

## 16. Subjects on Reflexive Clitics (2026-12-16)

Pattern 3 excludes reflexive `expl` clitics from argument slots, but `skel --check` tolerates an overt subject where derive gives `∅` (a licensed `S1` resolution), so 64 stored subjects still cited a clitic `dep/` files as `expl`: 62 reflexives the predicate's own referent had been pinned to (*Purg.* 15:92 *si tacque*, *Inf.* 26:7 *si sogna*, *Purg.* 27:138 *seder ti puoi e puoi andar* ×4, *Par.* 17:11–12 *t'ausi a dir*), and two that were not reflexive clitics at all. The 62 and *Purg.* 1:90 *me n'usci'* (a reflexive `case/` had as `nominative`, [`../case/CORRECTIONS.md`](../case/CORRECTIONS.md) pattern 16) → `subj = ∅` (the infinitives too, as every other infinitive under a pro-drop controller). *Purg.* 22:121 *Io credo* keeps *Io*: the `expl` was the error ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 23). A scan over `case/` `reflexive` values found two more: *Inf.* 32:66 *se tosco se'* (*sei*: `tosco`'s tuple `subj=se'` → the copula's `se'(subj=∅, attr=tosco)`) and *Purg.* 6:117 *a vergognar ti vien* (`vien` drops `iobj=ti`, `vergognar` `subj=ti` → `∅`). Four subjects on a `reflexive` `case/` value remain and are right: infinitive clauses with a fused clitic as the clausal subject (*Inf.* 16:90 *parve di partirsi*, *Purg.* 16:143, *Par.* 3:80, 33:101). Census against §15: `S1` 508 → 446 (each was an `S1` resolution onto the clitic). The check now catches the form: rule `V5` (`reflexive_clitic_subject_gate`) flags a soft violation when a stored `subj` cites a token that `dep/` has as `expl*` and `case/` as `reflexive*` (`subj on reflexive clitic: …`), so the four fused-infinitive subjects (`nsubj`) pass; 0 in the corpus.

## 17. Gapped Conjuncts on Their Parallel Argument (2026-12-16)

[`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 17 hung the gapped conjunct on the argument it parallels, not on the first clause's predicate (*Purg.* 22:150 *e nettare con sete ogne ruscello*: `ruscello` `conj ← ghiande`, the object of *fé*). `D15` looked for gapped conjuncts only among the predicate's own children, so 11 elided clauses had no arguments in the skeleton: `N1` folded the conjunct into its anchor's coordination and the orphans were dropped. The UD promotion of the remnant to `conj` of the predicate was rejected under §12 because `D15` then pairs every remnant by position (*calando* `obj`, *ruscello* `subj`). The dependency shape already names the parallel, so `D15` now reads it:

- **Anchored conjunct**: a gapped conjunct whose head is an argument of the predicate takes that argument's role; its orphans are paired on the remaining slots, never onto the subject (the anchor or the shared subject holds it), unless their `case/` value claims it (`D16`). An anchor that is itself a predicate (a clausal argument) is left to the plain path (*Par.* 27:119).
- **Remnant kinds** (every gapped conjunct): a prepositional remnant with no parallel slot becomes an oblique of its own instead of taking the next slot by position (*Inf.* 31:48 *per le coste* `obl:per`; *Purg.* 9:69 *di rietro* `obl:per` → `obl:di`, *inver' l'altura* `obl:in`); a verbal remnant pairs only with a clausal slot whose filler has its mood (*Purg.* 5:39 *sol calando*, *Purg.* 29:144 *venir* fill none), unless an article makes it nominal (*Purg.* 27:108 *lo vedere* stays `subj`); an adverbial remnant fills no slot (*Inf.* 14:26 *men*, *Par.* 16:66 *forse*).

Rows added (20) and changed (1): *Inf.* 11:35 *danno* `obj=ruine`, `obl:in=avere`; *Inf.* 14:25 *era* `subj=quella`; *Inf.* 31:46 *scorgeva* `obj=braccia`, `obl:per=coste`; *Purg.* 5:37 *vid'* `obj=nuvole`; *Purg.* 9:69 *mosse* `obl:di=rietro` (was `obl:per`), `obl:in=altura`; *Purg.* 10:60 *dir* `subj=altro`; *Purg.* 14:63 *priva* `obl:di=pregio`; *Purg.* 22:149 *fé* `obj=ruscello`, `attr=nettare`, `obl:con=sete`; *Purg.* 29:142 *vidi* `obj=vecchio`; *Par.* 16:65 *sarieno* `obl:in=Valdigrieve`; *Par.* 27:82 *vedea* `obj=lito`, `obl:di=qua` (*Inf.* 25:146 *fossero* `attr=smagato`, *Purg.* 14:63 `obj=sé` and *Par.* 16:66 `subj=Buondelmonti` were already stored). Left open: *Purg.* 10:60 *l'altro 'Sì, canta'*, whose finite *canta* has no clausal slot to pair with. Census against §16: `D15` 16 → 27, `N1` 626 → 645, `N4` 1399 → 1400, `V2` +15, `V3` +16, `V5` +2.

## 18. Non-Finite Verbs as Clauses Sync (2026-12-16)

[`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 24 relabels 27 gerunds and participles `advmod` → `advcl` and re-reads seven attachments. The new `advcl` predicates derive no arguments of their own and stay unstored, as other argumentless predicates (the check does not require them). Rows synced from derive where the predicate moved (9 soft violations): *Inf.* 7:37–38 *se tutti fuor cherci*: the copula is the predicate (`D3`), so *dimostra* `ccomp=fuor`, *fuor* `attr=cherci`, `subj=questi`, `obl:a=sinistra` (from *cherci*); *Par.* 1:76 *sempiterni* `subj=tu`, `obj=che` (from *desiderato*); *Purg.* 11:34 *de'* `subj=∅` (impersonal *si*, was `note`), `xcomp=atar` (was `lavar`), *atar* `iobj=loro`, `xcomp=lavar`, *lavar* `obj=note` (was `subj`); *Purg.* 33:26 `obl=dinanzi` from *sono* to *parlando*.

## 19. Clausal Subjects Sync (2026-12-16)

[`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 25 relabels 135 verbs `nsubj` → `csubj`, so each is now a clause head (`D1`; `D2` 291 → 186). 102 were already stored as predicates; the other 33 derive no arguments and stay unstored, as other argumentless predicates. Rows synced from derive where `--check` asked (17 soft violations): *Inf.* 11:66 *trade* `subj=∅`; *Inf.* 26:30 *vendemmia*, *ara* `subj=e'` (the *e'* predicate gone); *Purg.* 8:45 *vedervi* `obj=vedervi` (the fused *-vi*, `D10`); *Purg.* 11:124–125 *Ito* `subj=∅`, *va* and *rende* `subj=∅` (was *Ito*), the auxiliary *è* no predicate; *Purg.* 24:54 *ditta* `subj=e'`, `obj=ch'` (was `subj=ch'`); *Par.* 3:79–80 *è* loses `obl:a=beato` and *tenersi* `subj=esse`; *Par.* 14:125 *Resurgi*, *Vinci* `subj=∅`; *Par.* 19:91 *rigira* `obl:sovrasalire` → `obl:sopra`.

## 20. Verbs in Nominal Slots Sync (2026-12-16)

[`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 26 relabels 271 verbs in `obj`, `obl` or `nmod` slots (and infinitive `xcomp` under nouns) as clauses, so each is a clause head (`D1` 14,492 → 14,739; `D2` 186 → 32). Rows synced from derive where `--check` asked (133 soft, then 20 hard): 91 roles follow the new labels (`obj` → `xcomp`/`ccomp`, `obl:di`/`obl:a` → `xcomp`, e.g. *Inf.* 5:103 *perdona* `xcomp=amar`, *Inf.* 29:112 *dissi* `ccomp=levar`, *Purg.* 19:91 *matura* `subj=pianger`); `obl:<prep>` arguments on an argumentless `advcl` infinitive dropped (*Inf.* 1:36 *vòlto* `obl:per=ritornar`, *Purg.* 10:15, *Par.* 25:120), as other argumentless predicates; 18 argumentless `xcomp`/`ccomp` targets stored as empty predicates (*amar*, *mirare*, *scendere*, *Trasumanar*), since a clausal argument must be a predicate. Re-read: *Inf.* 13:11–12 *cacciar* `obl:con=annunzio`, the predicate *danno* gone; *Inf.* 28:22–23 *perdere* `obj=mezzul`, *pertugia* `subj=veggia`, the predicate *veggia* gone; *Inf.* 13:89 *dinne* `subj=∅` (an imperative; derive passed it *dirne* through the coordination), `ccomp=spiega`, `iobj` its fused *-ne*; *Purg.* 32:129 *se'* `subj=∅`, `attr=carca` (`D3`), the predicate *carca* gone; *Inf.* 26:67 the predicate *niego* gone (a noun).

## 21. Verbs as Appositives and Adnominals Sync (2026-12-16)

[`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 27 relabels the verbs that `D2` alone made predicates (`appos`, `attr`, `amod` with an argument) as clauses, so each is a clause head (`D1` 14,739 → 14,758; `D2` 32 → 13, the rest `orphan` remnants and verbs coordinated with a nominal). The stored tuples already held these predicates, so only two rows changed where `--check` asked: *Inf.* 13:134 *giovato* `subj=fare` (the clausal subject) and `obl=che`, once `subj=che`; *Purg.* 11:3 *hai* `obl:a=primi` (*ai* the preposition + article, once `avere`).

## 22. NP-Head Census Sync and Stray Sentinels (2026-12-16)

The Layer-2 and Layer-4 fixes of [`../np/CORRECTIONS.md`](../np/CORRECTIONS.md) pattern 18 changed five predicates, synced where `--check` asked: *Purg.* 33:36 *teme* `subj=vendetta`, `obj=suppe` (once `subj=suppe`, with *suppe* a predicate of its own); *Purg.* 30:6 *gira* `obj=temon` (*temon* no longer a predicate); *Purg.* 27:142 *mitrio* `subj=io`, `obj=te` (the object shared with *corono*, added by hand: `D6` passes down the subject only); *Inf.* 29:73, 75 *poggiati* `obl:a=sé`, *macolati* `obl:da=capo`, `obl:a=piè`. Line 75 kept its zero-predicate sentinel beside the new rows, as *Par.* 1:76 had since the pattern-24 sync (§18): `load_skel` drops sentinels as it reads, so `validate_unit`'s check that a sentinel stands alone never saw a stored artifact. Both sentinels are removed, and `skel.py --check` now reads the raw file (`stray_sentinels`) and reports the conflict as hard (0).

## 23. Bare-Infinitive Census Sync (2026-12-16)

[`../np/CORRECTIONS.md`](../np/CORRECTIONS.md) pattern 19 removes the noun phrases headed by a bare infinitive. Stored rows still cited 22 of those infinitives as prepositional arguments of the verb they modify (*Purg.* 26:100 *andai* `obl:senza=udire`, *Inf.* 13:71 *fuggir* `obl:con=morir`, *Purg.* 19:79 *venite* `obl:da=giacer`), admitted only because the infinitive headed an NP. Each is an `advcl` clause, which `derive` does not cite as an argument, so `--check` flagged the 22 and the sync removed them; *Inf.* 2:48 *veder* `obl:quando=ombra` became the predicate *ombra* (no arguments). *Par.* 5:41 *fa* `subj=avere` stays: the argument on the auxiliary reaches *inteso*, now `csubj` ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 29).

## 24. Stored Rows Against `derive` (2026-12-16)

An audit of the stored skeleton against `derive`, past what `--check` reports. Predicates: `derive` proposes 157 that are not stored, all argumentless (`advcl` 62, `csubj` 35, `acl` 21, `xcomp` 21, `conj` 13, `root` 5) and so unstored by convention (§18, §19); four are stored that `derive` does not propose, admitted by the exemptions for elided copulas and double-listed complements. *Purg.* 33:76 *e se non scritto, almen dipinto* `dipinto` `subj='l` stays (an elided-copula predicative). *Purg.* 33:117 *e sé da sé lontana* is the verb *lontanare* ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 26): *lontana* gains `obj=sé`. *Par.* 20:136 *ènne dolce così fatto scemo*: `subj` *fatto* → *scemo*, and the predicate *fatto* `attr=scemo` goes (an adnominal participle without arguments, [`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 25). *Par.* 16:52 *fora meglio esser vicine quelle genti*: *esser* `xcomp` → `attr=vicine` and the predicate *vicine* goes (`D4`: a bare non-verbal complement is no predicate).

Roles: for predicates in both, 31 stored roles differ from the derived role but pass `--check`, which accepts a marked clause or a case-marked relative under either label. Synced to `derive` (29): 20 infinitives with *di*/*a* `obl:di`/`obl:a` → `xcomp`, as pattern 26 did for 91 (*Purg.* 1:19 *d'amar conforta*, *Par.* 2:2 *desiderosi d'ascoltar*), with the 14 argumentless ones stored as empty predicates, since a clausal argument must be a predicate; seven relative pronouns under a preposition or without one (*Inf.* 7:68 *di che tu mi tocche* `obj` → `obl:di`, *Inf.* 10:114 *che m'avete soluto* `obl` → `obj`, *Inf.* 29:14, *Purg.* 21:78, 26:88, *Par.* 15:63, 31:96); *ten* `obl:a` → `iobj` (*Inf.* 31:122, *Purg.* 18:75). Kept: *Inf.* 1:67 *Non omo, omo già fui* (`attr` the second *omo*, which the sentence asserts), *Par.* 8:44 *'Deh, chi siete?' fue* (`attr`), *Par.* 11:21 *onde cagioni* (`obl:onde`).

## 25. Prepositions on Infinitives Sync (2026-12-16)

[`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 31 relabels 450 prepositions on bare infinitives `case` → `mark`. `derive` changed one row: *Par.* 4:38 *non perché sortita sia questa spera lor, ma per far segno*, where `D6` had passed the passive subject *spera* to the conjunct *far*; with *per* a `mark`, the conjunct is a clause of its own and gets no subject. Those who make the sign are the souls, not the sphere, so the stored `far` `subj=spera` is removed (`--check` did not flag the leftover row).

## 26. Divergence Exemption Inventory (2026-12-16)

`--check` compares the stored skeleton with `derive` through `_classify_divergence`, which besides the registered rules carried about 60 unregistered exemptions, added in July–August 2026 and kept through the December restructuring. Each was evaluated for every divergence, without short-circuiting, to count the divergences it alone accepts.

- **Removed, accepting nothing** (about 45): exemptions for copular, depictive, comparative, relative, auxiliary and clitic readings, the adverb-cluster, floating-quantifier and `nmod` merges, and the double-listing and argument-slot predicate exemptions. After the canonicalization (§1) and the syncs since, no stored row needed them.
- **Removed, stored rows synced to `derive`:**
  - Rule T: 57 `obl:<prep>` arguments citing an `advcl` (*Inf.* 2:68 *ha mestieri al suo campare*, *Purg.* 11:56–57 *per veder … e per farlo*), removed as §19 and np pattern 19 already did for 22; four of the infinitives left argumentless are stored as empty predicates, since `xcomp` cites them.
  - Rule CQ: 7 *di*/*a* infinitives `obl:di`/`obl:a` → `xcomp`, the remainder of §24.
  - 2 `xcomp` on a copula citing an `acl` of its complement (*Inf.* 22:139 *sparvier … ad artigliar*, *Purg.* 12:85); 4 non-subject arguments on predicates `derive` leaves argumentless, three of them `advcl` (*Inf.* 31:86, *Par.* 14:110, *Par.* 18:37) and *Purg.* 24:21 *trapunta* `obj=altre`, an `obl` comparison term; 3 objects and obliques restated on a second conjunct (*Purg.* 27:142 *corono e mitrio*, *Purg.* 31:26, *Purg.* 33:116), since `D6` shares only the subject; 5 omitted clausal arguments (*Par.* 13:90, *Par.* 18:118, *Purg.* 29:85 `ccomp`, *Inf.* 30:108 `xcomp`, *Purg.* 27:77 `attr`); *Inf.* 23:50 *portandosene* `obl` its fused *-ne*; rule U, which accepted a pronoun role only when `case/` contradicted the stored one (*Par.* 12:48 *di che* `obj` → `obl:di`, *Purg.* 6:11); and conjuncts cited with their own role beside the head (*Purg.* 6:11 *qua*, *là*; *Purg.* 6:47 *felice*, *Purg.* 20:55 *pieno* `attr` beside the head's `xcomp`).
- **Kept:** argumentless derived predicates go unstored (§18, §19); the gapped-clause exemptions (`_gapped_first_term_argument`, `_gapped_second_term_argument`, `_undecided_subject_slot`, nine divergences), where `derive`'s `D15` reading is itself wrong (*Inf.* 25:93 *serpente* `obl:per`, *Purg.* 18:109 *questi* subject of *bugio*) and the fix belongs in `derive`; and the three stored readings kept in §24 (`_elided_copula_nominal` *Purg.* 33:76, `_oblique_lemma_refinement` *Par.* 11:21, `_clausal_complement_flavor` *Par.* 8:44).

Still open after this inventory: `_ROLE_CANON`, the auxiliary-citation merge, the conjunct listing and the gapped-clause exemptions, taken up in §27.

## 27. Last Divergence Exemptions (2026-12-16)

§26 left seven places where `--check` accepted a stored row that `derive` does not produce, and a normalization or exemption for each. Each was read against the text: two were `derive` errors, four were Layer-4 parse errors, and the rest stored readings that disagreed with Layer 4. All are now resolved in the data or in `derive`, so `_classify_divergence` keeps only the convention that argumentless derived predicates go unstored (§18, §19).

- **`derive` (`D15`):** a gapped first conjunct gave its remnants to every predicate coordinated with it, not only to the one supplying its verb. *Inf.* 25:91–93 *Elli 'l serpente e quei lui riguardava; … fummavan forte, e 'l fummo si scontrava*: *fummavan* and *scontrava*, coordinated with the gapped *Elli*, received *Elli* as subject and *serpente* as `obl:per`. *Purg.* 27:108 *lei lo vedere, e me l'ovrare appaga*: the gapped *lei* hangs on *è*, so its remnants were paired as a forward gap onto *è*'s `subj` and `attr` instead of onto *appaga*. Now only the nearest full predicate among a gapped conjunct's `conj` children takes its remnants, and a gapped conjunct with such a predicate is not read as a forward gap of its own head.
- **Layer 4** ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 32), where two `nsubj` gave a predicate two subjects: *Par.* 20:36 *sommi* `attr`, 20:51 *morte* `obj` (the stored row had *morte* as subject too), 32:35 *Benedetto* `conj`, *Purg.* 18:109 *questi* the subject of *vuole*. Stored rows synced: *son* `subj=e'`, `attr=sommi`; *indugiò* `subj=quel`, `obj=morte`; *sortiro* `xcomp=cerner`, with *cerner* an empty predicate.
- **Normalizations removed:** `_ROLE_CANON` (`attr` ≡ `xcomp`, `iobj` ≡ `obl:a`) and the merge of an argument cited on an auxiliary onto its lexical head; `_canonicalize_role` now normalizes only preposition spellings (`obl:de` → `obl:di`). Synced: *Par.* 8:44 *'Deh, chi siete?' fue* `attr` → `ccomp` (Layer 4's `ccomp`), *Par.* 5:41 *fa* `subj` from the auxiliary *avere* to *inteso*. `N2` (NP-head equivalence) accepted only *Par.* 20:24 *vento che penètra* `subj=vento`, now the relative *che* as for every other relative (dep pattern 12); `N2` and `N3` stay registered with no firing.
- **Exemptions removed:** the gapped-clause trio (`_undecided_subject_slot`, `_gapped_first_term_argument`, `_gapped_second_term_argument`), `_clausal_complement_flavor`, and with their rows synced `_elided_copula_nominal` (*Purg.* 33:76 *dipinto* `subj='l` removed: its conjunct *scritto* had no row, and `derive` leaves both argumentless) and `_oblique_lemma_refinement` (*Par.* 11:21 *li tuoi pensieri onde cagioni apprendo* `obl:onde` → `obl`: *onde* is not a preposition of *pensieri*, which has no `case`).

Still open: stored rows list conjuncts in 242 places that `N1` collapses onto the head. *Par.* 11:21 keeps Layer 2's noun *cagioni*; read as the verb *cagionare* ("whence you draw your thoughts"), *pensieri* would be its object.

## 28. Coordinated Arguments Cited by the Head (2026-12-16)

`derive` cites a coordinated argument by its head, the first conjunct (dep pattern 15); the stored rows did so in 1120 places but listed the other conjuncts too in about 200, and `N1` (`_collapse_coordination`) merged the two forms in `--check`. With `N1` and `N2` switched off, `--check` reported 241 divergences, all synced to `derive`:

- **Dropped (231):** a conjunct cited beside its head, with the head's role or its own (*Inf.* 12:5 *percosse* `obl:in`/`obl:per` on *dal capo … per le piante*: the conjunct's own preposition stays in Layer 4's `case`).
- **Re-keyed onto the head (6):** a conjunct cited instead of its head (*Inf.* 7:59 *Mal dare e mal tener … ha tolto* `subj` *tener* → *dare*, *Inf.* 20:77, *Purg.* 20:119, 24:2, *Par.* 4:117), *Purg.* 31:26 after the reparse below.
- **Reparsed** ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 33): *Inf.* 1:67 *Non omo, omo già fui*, where Layer 4 made the denied *omo* the `attr`, and *Purg.* 31:25 *quai fossi attraversati o quai catene trovasti*, where *fossi* was an auxiliary. *attraversati* now has *fossi* as its subject.

Serving loses nothing: `skel.arg_conjuncts()` returns the other members from Layer 4, and `dante-corpus text skel` shows them after the argument (`conjuncts` in JSON). `N1` and `N2` stay registered for proposals that list conjuncts; on the stored rows neither changes anything.

Found on the way and still open: `S1` accepts any concrete subject where `derive` has `∅`, with no agreement test, and 231 stored subjects disagree with their finite verb in person or number by `dep.subject_agreement` (*Inf.* 2:64 *temo* `subj=amico`, *Inf.* 3:136 *caddi* `subj=terra`, *Purg.* 31:26 *trovasti* `subj=ella`; many are vocatives on imperatives, *Inf.* 12:98 *Torna* `subj=Nesso`).

## 29. Subjects That Disagree with Their Verb (2026-12-16)

§28 found that `S1` accepted any concrete stored subject where `derive` has `∅`, with no agreement test. Three more paths accepted a stored subject on the same terms: `S4` dropped an inherited subject that clashes with its verb only when the stored row differed from `derive`, so a row repeating the clash passed; the control resolution `S4` falls back on accepts anything where the candidate set is unresolved, which on a finite verb it always is; and a stored subject equal to the coordination head's was accepted outright. All four now require that `dep.subject_agreement` not say `disagree` against the verb carrying person (`_finite_head_of`). A clausal subject is not tested, as in `dep`'s own check, and `S4` lets the stored row keep the inherited subject when only the donor clashes (*Purg.* 17:67 *io con lui volgemmo … senti' mi presso*).

- **Refused under `∅` (41):** vocative addressees taken as the subject of an imperative or a 2nd-person verb (*Inf.* 3:94 *Caron, non ti crucciare*, 12:98 *disse a Nesso: «Torna»*, 13:118 *accorri, morte*, *Par.* 16:140 *o Buondelmonte, quanto mal fuggisti*), the speaker of a quoted imperative (*Inf.* 22:64 *Lo duca dunque: «Or dì»*, *Purg.* 31:26 *Ond' ella a me: … trovasti*), and other nouns of the sentence (*Inf.* 2:64 *temo* `subj=amico`). The addressee stays a `vocative` in Layer 4 and is not the subject: the 2nd-person subject is `∅`, as `derive` has it. 38 synced to `∅`; the other three were Layer-2 or Layer-4 errors, fixed there (*Purg.* 31:48 *dovieti*, *Par.* 3:83 *sem* a clausal subject, *Purg.* 30:19 *Benedictus qui venis*, where the Latin relative *qui*, like *che*, takes its person from its antecedent and joins `_ANTECEDENT_PERSON_LEMMAS`).
- **Inherited onto a verb of another person (129 refused by `S4`):** the first conjunct's subject repeated on a coordinated verb (*Inf.* 3:51 *misericordia e giustizia li sdegna: non ragioniam di lor, ma guarda e passa*, *Inf.* 5:138 *Galeotto fu 'l libro … quel giorno più non vi leggemmo*). 127 synced to `∅`; two were Layer-2 number errors (*Inf.* 33:59–61 *ei … levorsi … disser*, the sons; *Par.* 8:38 *sem*). *Purg.* 19:24 *appago* `subj=qual`, which `S4` let through as undecidable, was synced by hand. The coordination-head match refused two more, synced to the subject `derive` names (*Purg.* 20:19 *udi'* and *Purg.* 26:9 *vidi* `subj=io`).
- **Exposed elsewhere:** the 28 disagreements left on stored subjects that `derive` also names were Layer-2 person or number errors ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 27: archaic 1sg *era*/*potea*/*dovea* tagged 3sg, *Purg.* 4:15–16 two *era* swapped, *Inf.* 34:119 *questi* singular) or objects parsed as subjects ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 34: *Purg.* 22:36 *questa dismisura migliaia di lunari hanno punita*, *Purg.* 31:58 *Non ti dovea gravar le penne … o pargoletta*), with their stored rows synced to `derive`.

Left as they are (20): 17 clausal subjects; the remnant *io* of a gapped clause on the predicate that supplies its verb (`D15`, *Purg.* 9:69, *Par.* 4:113); and *Par.* 19:134 *la sua scrittura fian lettere mozze*, a copula agreeing with its plural predicate nominal.

## 30. Roles Read Against `case/` and Prepositions (2026-12-16)

§29 tested stored subjects for agreement only, so a subject that agrees, and any object or oblique, still passed wherever the stored row and `derive` read the same wrong Layer-4 parse. Two independent reads exposed such rows: the `case/` value of the cited pronoun (`vocative` cited as `subj`, `locative` *ci* as `iobj`, `genitive` *di cui* as `obj` or `subj`), and a preposition (`case`) on a token Layer 4 parsed as `nsubj`, `obj` or `iobj`. The parses were fixed in Layer 4 ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 35) and Layer 2 ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 28), and the stored rows synced to `derive` (48 cantos):

- **Vocative addressees (11 subjects → `∅`):** pronouns that agree with their 2nd-person verb, so §29 did not refuse them (*Inf.* 28:73–74 *O tu … rimembriti … se mai torni a veder*, *Par.* 2:4–5 *O voi … tornate … non vi mettete*), the convention §29 set.
- **Locative *ci* (5):** `iobj`/`obj` → `obl` (*Inf.* 33:125 *l'anima ci cade*).
- **Prepositional complements cited as objects (36):** → `obl:di` or `obl:a` (*Purg.* 5:133 *ricorditi di me*, *Purg.* 33:59 *offende a Dio*); three objects added where the parse found one (*Purg.* 7:108 *letto*, *Par.* 21:17 *specchi*, *Inf.* 20:76 *co*).
- **Prepositional phrases cited as subjects (6):** → `obl:*`, or `attr` on a locative copula whose noun is now the subject (*Par.* 6:119 *nel commensurar … è parte*, *Par.* 29:84 *ne l'uno è più colpa*); *Par.* 19:145 *creder de' ciascun* gains *ciascun* as its subject with *de'* a verb.

`case/` and Layer 4 still disagree where they read different scopes (free relatives, comparison standards, *a* + pronoun as `ablative`); those are listed by `case.py --stats` and stay. A soft check for a preposition on `nsubj`/`obj` was not added: the partitive *di* is a legitimate object, *a* + noun stays `iobj` where Layer 4 reads it so, and the four other prepositions left on an object open quoted fragments (*Purg.* 32:14 *dico 'al poco'*, *Inf.* 8:61 *«A Filippo Argenti!»*, *Purg.* 8:89, *Purg.* 2:46 *In exitu*).

## 31. Subjects Whose `case/` Value Is Dative or Ablative (2026-12-16)

§30 cross-read `case/` against every role but left the 37 stored subjects whose cited pronoun `case/` reads as `dative` (18) or `ablative` (19) unread, because most are legitimate: the free relative *a chi* (`case/` values the preposition, the subject is *chi* inside the relative clause, 12), a clitic on a clausal subject (*piaccia … dirne*, 7), a dative causee or controller (*fate i saper*, *venir li convenia*, *ti farò vedere*, 7), an agent controlling a gerund (*Inf.* 7:93 *da color … dandole biasmo*), the addressee of *ti priego* (*Par.* 33:34–35), the pleonastic *m'era … accolto* (*Par.* 11:11), and *ne* with impersonal *calere* (*Purg.* 30:135), parsed as its subject like *di saper … ti cal* (*Inf.* 19:67). Read one by one, the rest were errors:

- **Layer 4** ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 36): *Inf.* 8:105 *da tal n'è dato* takes *'l nostro passo* as its subject and *n'* as `iobj`; *Purg.* 8:111 *da me guardare* takes *me* as its object and the shade as its subject; *Inf.* 1:90 *mi fa tremar le vene* has *vene* as the subject of *tremar*, not *mi*.
- **Stored row only:** *Purg.* 13:36 *Amate da cui male aveste* cited the relative *cui* as the subject of *aveste*; it is `∅` (2nd plural), *cui* its source.
- **`case/`** ([`../case/CORRECTIONS.md`](../case/CORRECTIONS.md) pattern 25): six values, three of them subjects read as if after a preposition.
- **`D16`:** *Par.* 18:83–84 *rendili longevi, / ed essi teco le cittadi e ' regni* gave the gapped clause *teco* as its subject, *essi* as its object and *cittadi* as `attr`. With *essi* `nominative`, `D16` now also takes a remnant whose `case/` value is `ablative` or `locative` (a prepositional pronoun with no `case` child, *teco*) as an `obl`, never a core slot, so the clause reads *essi* `subj`, *teco* `obl`, *cittadi* `obj`; no other remnant changes. Its subject *essi* (3rd plural) disagrees with *rendili* (2nd singular) as a gapped clause's subject may.

`skel.arg_conjuncts()` no longer serves the `conj` dependents of a predicate's own token as conjuncts of a clitic fused into it: *rendili*'s object *li* had *essi* (the gapped clause) listed beside it.

## 32. Subjects Whose `case/` Value Is Accusative (2026-12-16)

§31's reading continued with the 111 stored subjects whose cited argument `case/` reads as `accusative`. Most are legitimate: the subject of an infinitive under a causative or perception verb (*mi fa parlare*, *li vidi venir*, *vedrai te somigliante*), a controlling object (*m'invïasti … a ber*), the subject of a participle predicated of an object (*vidi un, fatto a guisa di lëuto*), a free relative or relative pronoun that is an object outside and a subject inside (*batte … qualunque s'adagia*, *ciò ch'io veggio muovere*), and *si*-passives (*che … s'aspetti*). *Purg.* 28:89 *ciò ch'ammirar ti face* reads either way and stays. The rest were errors:

- **Layer 4** ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 37, with [`../case/CORRECTIONS.md`](../case/CORRECTIONS.md) pattern 26 and [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 29): four subject pronouns parsed as objects, a dislocation or an auxiliary (*Quel ch'era dritto, il trasse*; *ed el prese*; *ed el compiési*; *ch'e' sostenea*), where the stored subject of *compiési* was *tremar* and *prese* had none; the object of a transitive infinitive hung on the causative or perception verb above it and stored as the infinitive's subject (*mi fé mettere al foco*, *mi fece / ardere a tal*, *che legar vidi*, *vedervi … colui potei*); *a partirsi* (*Inf.* 28:63) an `advcl`, its subject Muhammad rather than the foot *lo*.
- **Causative with a transitive infinitive:** the clitic is the infinitive's `obj` and its subject is `∅` (*mettere*) or stays the `obl:a` agent (*ardere a tal*): `derive` does not promote an *a*-phrase to subject, unlike the dative causee of §31.
- **Stored rows only:** *Purg.* 11:36 *possano uscire* cited the relative *che* (the debts) as its subject; it is `∅`, the souls of *loro*. *Par.* 11:41 *si dice l'un pregiando* cited *l'un*, the gerund's object, as the subject of impersonal *si dice*; it is `∅`.

## 33. Minority-Case Roles (2026-12-16)

§32 left the 14 stored subjects whose cited argument `case/` reads as `vocative` (5), `genitive` (5) or `reflexive` (4); §30's cross-read of the other roles had listed, but not read, the objects whose value is `nominative`, the obliques whose value is `nominative` or `accusative`, and the `attr` whose value is not `nominative`. Read one by one:

- **Kept:** the 4 `reflexive` subjects are clausal subjects whose infinitive carries a fused reflexive (*partirsi*, *tenersi*); *Purg.* 26:73 *Beato te* stays a `vocative` subject (the addressee is the predicand); the free relatives (*attende chi*, *quantunque vedi*), *a* + pronoun as `ablative` (*disse a me*), comparison standards (*come colui che*), *vosco*/*nosco* as `attr`, and *Purg.* 8:13 *Te lucis ante*, a quoted Latin title.
- **`case/`** ([`../case/CORRECTIONS.md`](../case/CORRECTIONS.md) pattern 27): verbless predications read as addresses, substantivized possessives valued `genitive` where they are subjects (*'l tuo non è stato*, *il mio si fece*), and 15 more values.
- **Layer 4** ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 38, with [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 30 and [`../np/CORRECTIONS.md`](../np/CORRECTIONS.md) pattern 23): *Inf.* 30:144 *ti disgrava*, an imperative coordinated with the quoted statement, had inherited *'l tuo* as its subject (now `∅`), and *disse* lost the comparative clause *che 'l tuo non è stato* as a `ccomp`; *Purg.* 27:90 *di lor solere* is a substantivized infinitive with a possessive, no longer a predicate with *lor* its subject; *Inf.* 23:15 *nòi* is the verb *noiare* and gains *lor* as its `iobj`; *Par.* 16:137 *v'ha morti* moves from *ha* (with *v'* `obl` and *morti* `obj`) to the participle *morti* with *v'* its `obj`.
- **Comparative markers:** the census of *che*/*come* found 77 `mark` on a compared phrase with no verb, where Layer 4 otherwise has `case`; relabelled, they give 60 stored obliques an `obl:come` or `obl:che` (synced; for *come a sito decreto* the first marker names the role, as it already did for *che di colpa*). *Par.* 16:18 *son più ch'io* gains `obl:che`.
- **Copular clauses:** a predicate with a `cop` in a nominal slot was cited by the predicate nominal; as a clause it is cited by its copula, as other clausal arguments are (*sia* `subj` *son presto*, *parëa* `subj` *s'era laico*, *fu* `subj` *esser villano*, *apparer* `subj` *è nascosa*; *rechiti*/*Pensa* `obj` → `ccomp`); *Caccianli* loses *per non esser men belli* as an `obl:per`.
- **Stored roles synced:** *Inf.* 19:33 *cui … succia* and *Par.* 32:12 *Miserere mei* `iobj` → `obj` with their `case/` values.

Two Layer-4 soft checks guard the new conventions, and unit tests now cover §31's `D16` oblique remnant and `arg_conjuncts`' `pred`. The 22 subject-agreement disagreements left (`dep.subject_agreement` on stored subjects) are clausal subjects (18), gapped conjuncts (3) and *Par.* 19:134 *la sua scrittura fian lettere mozze*, a copula agreeing with its plural predicate; none is an error. The 17 `case/`–Layer-4 contradictions left are free relatives (8), causees and perception subjects of an infinitive parsed as its `nsubj` where `case/` reads the matrix object (8), and the Latin title; whether such a subject is the infinitive's `nsubj` or the matrix verb's `obj` is an open Layer-4 convention.

## 34. Causees of Infinitives (2026-12-16)

§33 left 8 `case/`–Layer-4 contradictions on the semantic subjects of infinitives under causative and perception verbs: Layer 4 had the infinitive's `nsubj` where `case/` reads the matrix verb's object (*uno aspettar*, *lui parlare*, *lei far*, *costoro*, *dir lor*, *me sormontar*, *lor compatire*, and the dative *fa credere altrui*). A census under *fare*, *lasciare*, *vedere*, *udire* and *sentire* found the matrix `obj`/`iobj` 168 times and the infinitive's `nsubj` 78 times, the latter mostly full nominals after the infinitive (*vidi venire un possente*).

- **Convention** ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 39, with a soft check): the causee is the matrix verb's `obj` (`iobj` when `case/` reads it dative), the infinitive its `xcomp`, as UD's raising to object; under a passive or *si*-passive matrix it is the matrix subject (*fu viso … cantare essa sustanza*, *veder si può cadere foco*). The same holds for an accusative-with-infinitive under *intendere*, *comprendere*, *credere* and *trovare*. This reverses §31's *mi fa tremar le vene* (*vene* the `nsubj` of *tremar*) and its note that the causee of an intransitive infinitive is the infinitive's subject in Layer 4; §32's convention for a transitive infinitive (its clitic object stays on it, its subject `∅` or the `obl:a` agent) is unchanged.
- **Skeleton:** the stored rows already kept the causee as the infinitive's `subj` (§32), which `derive`'s control resolution accepts from the matrix `obj`/`iobj`; the matrix verb gains it as `obj` (81 rows synced, six `ccomp` → `xcomp`). *veder si può cadere foco* now cites *foco* as *veder*'s subject; *Toschi o Lombardi, io ne farò venire* cites *ne*, not the dislocated *Toschi*, as *venire*'s subject; the objects *si* (*si lasciò cascar*), *ne* (*ne farò venir sette*) and *li* (*grattar li fece*, now *fece*'s `iobj`) are dropped from the predicates they no longer depend on.
- **`case/`** ([`../case/CORRECTIONS.md`](../case/CORRECTIONS.md) pattern 28): *lui* `accusative`, the possessive dative *li* `dative`.

The `case/`–Layer-4 contradictions fall from 17 to 10: free relatives (9, now including *vidi specchiarsi … quanto di noi … fatto ha ritorno*) and *Te lucis ante*. Subject agreement is unchanged (22 disagreements, none an error). The 20 new phrase discontinuities are the order *vidi venire un possente … per*: the `obj` between the infinitive and its own dependents.

## 35. Subjects of Infinitives Under Other Verbs (2026-12-16)

§34 left the infinitives carrying an `nsubj` of their own under verbs other than causative and perception verbs (about 260, most of them correct: an infinitive whose modal is its `aux`, *può l'omo usare*; impersonal *convenire* with a clausal subject; conjunct infinitives; historical infinitives). Read by head:

- **Modal and raising heads** ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 40, with a soft check): where *dovere*, *potere*, *volere*, *solere*, *parere* or *sembrare* heads its infinitive as `xcomp`, the majority puts the subject on the head; 11 that hung it on the infinitive moved. The stored rows mostly cited it on the head already; *Inf.* 2:18 *dovea* and *Par.* 4:23 *parer* gain their subject for `∅`, and *Par.* 8:109 *ciò esser non può* had cited *il ciel* three lines up as *può*'s subject. *Inf.* 16:9 *ne sembri / esser alcun* takes *alcun* as *esser*'s `attr`, its subject `∅` (*tu*); the impersonal *parvemi* and *par* take their infinitive clause as `subj` (it was `xcomp`/`ccomp`, with a `∅` subject beside it).
- **Truncated perfects** ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 31): 14 apocopated 3rd plural remote pasts were tagged infinitives (*li piedi suoi lasciar la fretta*, *i pastor che prima udir quel canto*); found among infinitives with a subject or heading a relative clause. *Purg.* 3:10 then had subject and object swapped (*lasciar* `subj` *piedi*, `obj` *fretta*). *lece* is the verb *licere* in all three places; *Inf.* 13:54 *dove tornar li lece* is re-headed on *lece*, which takes *tornar* as `subj` and *li* as `iobj` (*tornar*'s `subj` *li*, the controller, not *lece*).
- **Stored roles synced:** *Purg.* 2:16 *apparve* gains *venir* as `xcomp` (it was an `acl:relcl` of *lume*).

Subject agreement on stored subjects rises from 7457 to 7464 agreements, the 22 disagreements unchanged; the `case/`–Layer-4 contradictions stay at 10.

## 36. Stored Subjects on Function Words (2026-12-17)

Rule `S1` licensed any stored concrete subject where `derive` has `∅`, unless Layer 2 says it disagrees with the verb. A conjunction *che*, a comparative *tal* or a determiner has no person or number, so it never disagreed, and 76 stored subjects named a `mark`, `advmod`, `det` or `aux` token. `S1` now also refuses a subject that Layer 4 attaches as a function word (`_non_nominal` in `dante_corpus/skel/rules.py`, registry text, test); `RULES.md`/`RULES-ja.md` regenerated. A copula stays acceptable, since a copular clause is cited by it. Read one by one:

- **Relatives parsed as conjunctions** ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 41, [`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 32, [`../case/CORRECTIONS.md`](../case/CORRECTIONS.md) pattern 30): 13 *che* are relative subjects, so the stored row stands and the other layers change (*Inf.* 28:12 *Livïo …, che non erra*). *Par.* 8:145 *torcete* gains `obj` *tal*; *Par.* 30:142 *fia* takes *tal* as `subj` (was `attr`, with `∅`); *Par.* 20:114 *credette* loses `ccomp` *potëa*, now a relative. *Inf.* 24:11 *faccia* `subj` → `∅`, `obj` *che*. *Par.* 32:92–93 *sospese*, *mostrò* `subj` → the clause *visto*, which gains `obj` *quantunque*. *Par.* 13:118 *piega* `subj` *oppinïon* (was its `obj`); *Purg.* 4:19 *impruna* `subj` *uom*, `obj` *aperta*. *Purg.* 16:26 *parli* inherits *che* from *fendi*.
- **Clausal subjects** (8): an impersonal verb whose clause is already its `ccomp` had the `mark` as `subj`; → `∅` (*Inf.* 9:22 and *Par.* 1:127 *Vero è che*, *Inf.* 21:83 *nel cielo è voluto / ch'i' mostri*, *Par.* 21:40 and *Purg.* 32:130 *parve … che*, *Par.* 26:109, 32:147 *conven che*, *Purg.* 17:112 *Resta … che*).
- **Impersonal or unexpressed** (12) → `∅`: *Inf.* 22:24 *in men che non balena*, 25:129 *quanto convenne*, 26:11 *da che pur esser dee*, *Par.* 26:132 *secondo che v'abbella*, 30:81, *Purg.* 6:54, 10:137, 15:27 *pare … esser mosso* (was its `aux`), 18:94 *cotal … falca*, 24:97 *tal si partì*, 28:19 *tal qual … si raccoglie*.
- **Consecutive, causal and temporal clauses** (35) → the subject named in the unit: *Inf.* 7:79 *ministra … che permutasse*, 13:117 *fuggendo sì forte, / che … rompieno* (*due*), 22:21 (*marinar*), 30:135 (*vergogna*), *Par.* 7:81–83 *per che … s'imbianca* (*la*, human nature), 10:86 (*raggio*), 13:6 (*sereno*), 14:99 (*Galassia*), *Purg.* 7:33 *avante che fosser* (*pargoli*), 33:39 *per che divenne mostro* (*carro*), and the like; *Par.* 7:36 *qual fu creata* (*natura*), 19:91 *Quale … si rigira* (*cicogna*); *Par.* 31:33 *rotante* `subj` *Elice*.
- **Also synced:** *Inf.* 8:4 *porre* `subj` *i* (*ivi*, an adverb) → `∅`; *Inf.* 16:87 *sembiar* `obj` → `attr` *ali*.

## 37. Arguments on `expl` Clitics (2026-12-17)

Rules `D10`/`D11` turn a clitic Layer 4 attaches as `expl` into an argument when `case/` reads it as a participant, so 66 stored `obl`/`iobj`/`obj` rows named an `expl` token. The 41 `obl` on *sen*/*ten*/*ci*/*vi*/*ne* are the design (*sen va*, *c'è*). The others were read one by one:

- **Dative experiencers** ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 42): 15 `iobj` were right and Layer 4 had `expl` where the same verbs take `iobj` elsewhere (*mi parve*, *ti piace*, *ti rimembra*, *l'è tolto*); the stored rows stand. Ethical datives and pronominal verbs stay `expl` (*m'andava*, *m'era … accolto*).
- **Reflexives stored as objects** ([`../case/CORRECTIONS.md`](../case/CORRECTIONS.md) pattern 31): *Inf.* 2:40 *fec'*, 6:54 *fiacco*, 33:64 *Queta'*, *Par.* 9:110 *porti* lose `obj` on the clitic (*porti* had two objects).
- **Datives stored as objects**: *Inf.* 26:110 *lasciai* (`obj` *Sibilia*), *Purg.* 20:55 *trova'* (`obj` *freno*), *Inf.* 33:130 *tolto* (a passive) `obj` → `iobj`.
- ***se'* is *sei*** ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 33): *Purg.* 27:132 *fuor* ×2 had `obl` on the verb; the predicates are now the copulas, `subj` `∅`, `attr` *fuor*, `obl:di` *vie*/*arte*. *Inf.* 19:55 *Se'* (`attr` *sazio*), *Purg.* 31:68 *se'* (`subj` `∅`, `attr` *dolente*; *udir* loses its `obj`), *Purg.* 33:128 *usa* loses `obj` *se'*. *Inf.* 34:114 *consunto* replaces *fu* as the predicate.

## 38. Arguments on Adverbs (2026-12-17)

51 stored `subj`/`obj`/`iobj`/`attr` rows named a token Layer 2 tags adverb, preposition or interjection. Most stand: quantity words used as pronouns (*poco è più morte*, *Cotanto è giusto*, *hanno molto*), *far sì che*, quoted words (*Pape*, *Ecco*, *'mo' e 'issa'*), adverbial predicates of copulas (*fora meglio*, *è tosto*, *Quant' è*), and elliptical *come* (*non sa como*). The rest were read one by one:

- **Nominals** ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 34): *ali* (*Inf.* 16:87), *via* (21:111), *bene* (*Purg.* 22:95), *mal* (15:104) are nouns, *sùbito* (*Par.* 14:77) an adjective; the stored rows stand.
- **Adverbs as arguments** ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 43): *Purg.* 20:85 *paia* loses `iobj` *men*; *Inf.* 2:36 *intendi* loses `obj` *me'* and `ccomp` *ragiono* (a comparative clause); *Par.* 19:133 *è* `subj` *quanto* → `∅`; *Purg.* 22:61 *Se così è* `subj` *così* → `∅` with `attr` *così*.
- **A relative**: *Purg.* 26:134 *avea* `obj` *presso* → *che* (*altrui secondo / che presso avea*).

## 39. Infinitives With a Subject of Their Own (2026-12-17)

Infinitives with an `nsubj` that are neither `xcomp`/`ccomp` nor under a causative or perception verb, and carry no finite `aux` (the modal `aux` cases wait on the modal decision), were read one by one (34; [`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 44 lists what stands):

- *Inf.* 13:114 *ode* gains `xcomp` *stormire* (its causee *frasche* conjoined to the object *bestie*).
- *Purg.* 12:83 *sì che i diletti lo 'nvïarci in suso* ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 35): *diletti* is the predicate (`subj` *'nvïarci*, `iobj` *i*); *'nvïarci* loses `subj` *diletti* and `obj` *lo*, and its clitic is `obj`, not `iobj`.
- *Inf.* 25:31 *cessar* (a perfect) and *Purg.* 27:4 *rïarse* (a participle): the stored rows stand.

## 40. Modals as `aux` (2026-12-17)

With the modals the `aux` of their infinitive ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 45), the infinitive (or, over a copula, the copula, rule `D3`) is the predicate of 267 clauses that had cited the modal. The stored rows were moved mechanically: the modal's `xcomp` row dropped, its other arguments merged into the infinitive's (a concrete `subj` replacing `∅`, duplicates dropped), and arguments that cited the modal (a `ccomp`, a `conj`) redirected to the new predicate. Then, read one by one:

- **Lines left without a predicate** (12 lines in 10 cantos, e.g. *Inf.* 14:16, *Par.* 1:32, 1:49, 6:55, 6:122): an empty row, as for any line with no predicate.
- **Conjoined infinitives** now take the subject of the infinitive they are conjoined to (rule `S1`): *Inf.* 22:97 *volete vedere o udire*, 27:81 *calar … e raccoglier*, 27:103 *serrare e diserrare*, *Purg.* 5:32 *andarne / e ritrarre*, *Par.* 1:50 *uscir … e risalire*, 29:17 *dir … comprender*.
- **Clitics fused on the modal** (*Purg.* 25:33 *potert' … far nego*, 31:48 *mover dovieti*): an `aux` carries no arguments in the derivation, as for the clitics already fused on an `aux` (*averlo visto*, *Sieti raccomandato*), so the `iobj`/`obj` rows were dropped. This is a gap in the derivation, not a reading: a clitic fused on any `aux` is lost to the skeleton (18 tokens).
- *Par.* 5:51 *saver dei* `subj` (the modal) → `∅`; *Par.* 12:25 *a voler quetarsi* (a conjunct of a noun) is no predicate; *Par.* 4:80 *fero* ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 36) is the predicate of *queste*, the subject of *rifuggir*.

`tests/test_skel_fix.py` patched the Layer-4 loaders on the `skel.py` module only, while `_fix_canto` in `driver_fix.py` had imported them by name, so its fixture read live `dep/` for *Purg.* 1:104 *puote aver*; the stub now patches both modules. [`RULES.md`](../../rules/RULES.md) and [`RULES-ja.md`](../../rules/RULES-ja.md) regenerated.

## 41. Clitics fused on an auxiliary (2026-12-17)

An `aux`/`aux:pass` carries no row of its own, so a clitic fused on one (*averlo visto*, *Sieti raccomandato*, and since §40 *potert' … far*, *mover dovieti*) was lost to the skeleton. Rule `D10` now also reads a distinct-participant clitic fused on an `aux`, `aux:pass` or a `cop` that `D3` did not promote as an argument of the lexical predicate, by its `case/` value. Of the 18 such tokens, 2 `cop` (*fummi*, *ènne*) were already predicates under `D3` and 5 are reflexive voice markers (*potrebbesi* twice, *puommi*, *potiersi*, *dovessiti*); the other 11 are new rows: *Inf.* 15:119 *Sieti*, 19:127 *avermi*, 23:36 *volerne*, *Purg.* 3:110 *averlo*, 22:3 *avendomi*, 25:33 *potert'*, 31:48 *dovieti*, *Par.* 13:33 *fumi*, 17:69 *averti*, 24:103 *fummi*, 26:103 *essermi*. Read one by one, two `case/` values were wrong ([`../case/CORRECTIONS.md`](../case/CORRECTIONS.md) pattern 34): *volerne* is `obj` ("to seize us"), *avendomi* `iobj`. Test: `test_derive_unit_d10_reads_a_clitic_fused_onto_an_aux`. [`RULES.md`](../../rules/RULES.md) and [`RULES-ja.md`](../../rules/RULES-ja.md) regenerated.

## 42. The §38 and §39 audits as checks; subject agreement in one place (2026-12-17)

The arguments on adverbs (§38) and the infinitives with a subject of their own (§39) had been read with ad hoc scripts, so a new error of either kind would pass. Both are now soft checks in `dep.py` ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 46), together with one for the convention split they exposed: the infinitive of an impersonal *convenire*/*bisognare*, `csubj` or `xcomp` about equally, is now `csubj`, so the stored `xcomp` rows of 26 predicates became `subj` (the clause replacing `∅`, and *Par.* 32:80 *convenne* the inherited *fede*). The census §39 skipped (`xcomp`/`ccomp`) and the `case/` residue gave 8 and 3 more reparses, and *Par.* 5:38–39 (*richiede* had inherited `∅` for *cibo*); the stored rows were synced from `--check` and the touched predicates re-sorted by role.

`dep.subject_agreement` now decides alone what has no person to agree: a clausal subject (a verb, by its first `pos` component), the remnant heading a gapped conjunct's `orphan` dependents (*si mosse, e io di rietro*), and, as for an `attr`, a copula that agrees with its host nominal (*la sua scrittura fian lettere mozze*). `skel/rules.py` had its own clausal-subject test (`"verb" in pos`, which also matched `adverb`); it now relies on the shared function. The agreement audit of stored subjects went from 23 disagreements to 0: 18 were clausal subjects, 3 gapped remnants, 1 a copula and 1 the verb *nòi* tagged a pronoun ([`../morph/CORRECTIONS.md`](../morph/CORRECTIONS.md) pattern 37). Tests: `test_subject_agreement_*`, `test_adverb_argument_violations_*`, `test_infinitive_subject_violations_*`, `test_impersonal_infinitive_violations_*`.

## 43. Census of split conventions (2026-12-17)

The convention splits fixed so far (modals, impersonal *convenire*, *ecco*, comparative markers) were found by accident. A census of `deprel` distributions per (head POS or lemma, dependent POS and mood, `case`/`mark` lemma) lists every key whose minority share passes 10%; most are role differences (`nsubj` against `obj`), and the conventional ones were unified ([`../dep/CORRECTIONS.md`](../dep/CORRECTIONS.md) pattern 47): *essere* heading its predicate as `attr`/`xcomp` (469) against its `cop` (980), now `cop` throughout; `nmod` against `obl` on adjectives (96 of 261), now `obl`; agents without an auxiliary always `obl`, now `obl:agent` where they are agents; and the copulas other than *essere*, now `xcomp`.

`derive` already read a copular clause from its host (rule D3), so the copula change is mostly invisible here, but not wholly: a predicate adjective that was the copula's `xcomp` used to be a predicate of its own, and its obliques now go to the copula (*Inf.* 3:39 *né fur fedeli a Dio*: *fur* `obl:a`, the tuple of *fedeli* gone); a coordinated predicate with an oblique of its own is a tuple (*Inf.* 9:29 *'l più lontan dal ciel*); and an adjective with an `obl` complement, now that the complement is an argument, is a predicate when it is a secondary predicate (*Purg.* 5:21 *che fa l'uom di perdon talvolta degno*, *Par.* 15:87 *mi facci del tuo nome sazio*). 137 stored rows in 59 cantos were synced: `--check`'s role_mismatch lines name a conjunct's argument by its coordination head, so each flagged predicate was replaced whole by `derive`'s rows rather than patched by argument, and the touched predicates re-sorted by role. *Purg.* 33:67 kept a stored `attr` the coordination match accepted while *Piramo* had become a predicate of its own, which `test_all_100_cantos_skel_zero_violations_and_no_duplicate_copula_pairs` caught; the row was dropped. Tests: `test_copula_head_violations_*`, `test_adjective_nmod_violations_*`, `test_agent_violations_*`.

Left by the census, smaller and not yet read: an adverbial quantity on a noun as `amod` 25 times against `advmod` 44 (*più fame*, *più volte*); a title before a name as `appos`, `amod`, `nmod` or `flat` (*ser Brunetto*, *frate Alberigo*); a participle without arguments on a noun as `acl` 18 times against `amod` 8, against pattern 27; and 67 `obl` on nouns that carry no `cop`.

## 44. Nominal modifiers and apparent noun heads (2026-12-19)

The follow-up to section 43 ([dep pattern 48](../dep/CORRECTIONS.md)) covered 27 quantity adverbs including *assai* and 16 changed personal titles including titles on names tagged as common nouns. Neither change creates a predicate. Eight participles became simple modifiers, removing their predicate rows and the coordinated *vinti* at *Purg.* 32:77. A comparison nested under an adverb still licenses a clause (*Purg.* 24:21 *più che l'altre trapunta*, pattern 27). The two participles with their own articles and case markers at *Par.* 20:105 (*quel d'i passuri e quel d'i passi piedi*) share a noun and require a separate analysis of ellipsis.

The review of nouns with an oblique and no copula recovered verbal forms ([morph pattern 39](../morph/CORRECTIONS.md)), including *fuor* as the predicate in *Purg.* 21:94 and 24:99. At *Purg.* 14:90 *del suo valore* modifies *reda*, so *fatto* takes *reda* as an attribute and the separate predicate disappears. Obliques on nominal predicates in elliptical speech (*Lo buon maestro a me*) and on nominalized infinitives (*l'andare al cupo*) do not support a blanket conversion to `nmod`. The stored predicates were synchronized with `derive_unit` in 18 cantos. Regression coverage includes `test_nominal_modifier_violations` and the all-canto skeleton test.

## 45. Elliptical subjects and the head-lemma census (2026-12-19)

At *Par.* 20:103–105 the two occurrences of *quel* refer to the two believers. The participles describe Christ's feet ([Treccani](https://www.treccani.it/vocabolario/passuro/)). Only the second phrase supplies *piedi*. The stored subject of *uscir* moved from 105.10 to 105.1, the head of the coordination with 105.6. The previous attachment passed the coordination-aware check, so a regression test now verifies the exact subject as well as the dependencies and tenses.

The census grouped non-root edges by head lemma and POS, dependent POS and mood, and the ordered list of the dependent's case and clause markers (first lemma component). Of 32,485 groups, 4,467 had over 10% of their rows outside the most frequent relation. These include ordinary role differences. The review focused on the 73 remaining dependency `attr` rows and the infinitive groups mixing `xcomp` and `ccomp`. Before correction the unmarked adjective groups for *fare* and *vedere* contained 149 and 22 `xcomp` against 23 and 3 `attr`. After correction the corresponding counts are 174 and 25 `xcomp`, including two newly recognized adjectives under *fare*. No dependency `attr` remains.

[Dep pattern 49](../dep/CORRECTIONS.md) preserves the skeleton distinction. A nonverbal complement without a predicate tuple still yields `attr`. A secondary predicate with its own oblique can now yield `xcomp` and a tuple of its own (*Inf.* 2:33 *degno a ciò*, *Purg.* 10:63 *discordi*, *Par.* 30:140 *simili al fantolino*). Nine cantos needed stored changes. Tests cover legacy label handling, promotion of a participle under ellipsis and the exact analysis at *Par.* 20:105.

## 46. The two senses and the bracket census

At *Purg.* 10:58–60 the carved crowd makes Dante's sight and hearing
give opposite answers. *L'un* and *l'altro* are the speakers. The
singular subject understood inside *Sì, canta* is the crowd.
Attach the finite quote to *dir* as `ccomp` and retain *No* as a
one-word reply. Preserve the speakers in the skeleton by citing the
head of their coordination. The current annotation records both
replies on the shared speech predicate.
The mismatch of quote shapes needs no change to D15's remnant pairing.
[Princeton Dante Project, Purg. 10](https://dante.princeton.edu/cgi-bin/dante/campuscgi/mpb/GetCantoSection.pl?INP_LEN=200&INP_POEM=Purg&INP_SECT=10&INP_START=1&LANG=2)

The [bracket census](../../../tools/dep/bracket_census.py) flagged 80
lines with overlapping gaps at `1d4bd77`. The flags were screened against
the verses and selected dependency units were inspected in context.
Two clear attachments changed.

- *Purg.* 10:26 *or dal sinistro e or dal destro fianco*. Read each
  *dal* with its own conjunct. *Sinistro* heads the first phrase
  with *fianco* understood. The second conjunct retains its overt noun.
- *Inf.* 21:139 *del cul fatto trombetta*. Attach *del cul* to
  *fatto* as the material from which the trumpet is made. The
  skeleton records `obl:di`.
  [Princeton Dante Project, Inf. 21:123–139](https://dante.princeton.edu/cgi-bin/dante/campuscgi/mpb/GetCantoSection.pl?INP_LEN=17&INP_POEM=Inf&INP_SECT=21&INP_START=123&LANG=2)

The rerun reports 78 flagged lines, with zero cut coordinators and
zero cut prepositions. The flag at *Purg.* 10:60 remains because the
two sense names intervene around the quoted material. *Purg.* 6:103
also keeps its flag. Its coordinated subject comes between the
auxiliary and participle.

A full triage of the 78 flagged lines identified seven further attachment
errors affecting predicate arguments or referents, reducing the overlapping-gap
count to 70 (with zero cut coordinators and zero cut prepositions):

- *Par.* 14:100–101 *facean nel profondo Marte quei raggi il venerabil segno*:
  attach *nel* and adjectival *profondo* to *Marte* (`obl`), and promote
  *il venerabil segno* from `appos` to `obj` of *facean*.
- *Par.* 27:43–45 *ma per acquisto d'esto viver lieto ... sparser lo sangue*:
  attach *ma* and *acquisto* to *sparser* (`cc`, `obl`) rather than *sangue*
  on line 41.
- *Inf.* 28:58–59 *che stretta di neve non rechi*: tag *stretta* as a noun
  subject (`nsubj`) of *rechi* with *neve* as `nmod`.
- *Purg.* 3:37–40 *State contenti ... e disïar vedeste*: coordinate *vedeste*
  with the main clause *State* rather than *veder* inside the *se* clause.
- *Purg.* 14:89–90 *ove nullo fatto s'è reda*: attach *ove* to *fatto* rather
  than *reda*.
- *Par.* 2:91–92 *ch'el si dimostra tetro ivi lo raggio*: treat anticipatory
  *el* as `expl` and postverbal *lo raggio* as `nsubj` of *dimostra*.
- *Par.* 23:16–18 *tra uno e altro quando ... del vedere lo ciel venir più e
  più rischiarando*: treat substantivized *quando* as the head of the *tra*
  oblique and attach *rischiarando* to *vedere* (`acl`).

The remaining 70 flagged lines reflect legitimate hyperbaton and quoted
speech.
