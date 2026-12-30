# entity — Correction Patterns

This document classifies the corrections made when the committed `entity/<canticle>/NN.tsv` data was built (December 2026) from three sets: the deterministic `--bootstrap` seed and two independent LLM runs (`gemma-4-31b-it`, `Qwen3.8-Flash-Next`), merged by `entity.py --merge` ([`merge.py`](../../../tools/entity/merge.py)). The candidate classes (`B:*`, `A`, `C`, `1:<model>`) and the merge steps are described in [`ARCHITECTURE.md`](ARCHITECTURE.md) §3.2; the analysis that motivated the rules is in [`PLAN.md`](PLAN.md).

Every decision not made by a rule is a row of [`review.tsv`](../../../resources/entity/review.tsv) with a note. The review decisions were drafted by Claude and have not all been checked by a person.

Merge result: **3,011 mentions** (seed 2,171; gemma4 3,856; qwen3.8fn 3,550), **1,249** distinct canonical entities, `0 hard / 0 soft`. Non-periphrasis surfaces mapped to more than one canonical: **11**, all real homographs (gemma4 29, qwen3.8fn 31).

After the post-adoption review (§3): **2,894 mentions**, **1,239** distinct canonical entities, `0 hard / 0 soft`. Proper surfaces mapped to more than one canonical: **30**, because first names that had covered several people now name each one (`Carlo` → Carlo I d'Angiò, Carlo II d'Angiò, Carlo di Valois, Carlo Martello).

---

## 1. Rule Pass

Rules are code in `dante_corpus/entity.py` and apply to every candidate; `validate_entities()` reports the same issues as soft violations.

| Pattern | Rule | Rows | Examples |
| :--- | :--- | ---: | :--- |
| **1. Role nouns and deictic descriptions** | `mention_issues()`: a periphrasis that is one lowercase content word, or a non-`nostro` possessive with one noun (`PERSON`) | 696 model rows dropped (668 + 28 possessive) | `'l duca`, `'l maestro`, `'l poeta`, `duca mio`, `la mia donna` |
| **2. Common cosmological nouns** | model rows whose span is a bare `sole`/`luna`/`terra`/`cielo`/`mondo` and absent from the seed | 142 dropped | `il sole`, `la terra`, `del mondo` |
| **3. Composite canonicals** | `mention_issues()`: canonical joining two entities (`A e B`, `A / B`) | 16 dropped | `tre donne benedette` → `Maria, Lucia e Beatrice` |
| **4. Words that are not names here** | `is_non_name_group()`: one-word `GROUP` name tagged adverb/verb in `morph/` (also in gazetteer Pass 2) | 55 seed rows dropped | `indi` ×50 (→ Indiani), `perse` ×2, `corsi`/`Corsi`, `galli` |
| **5. Span trimming** | `trim_span()`: leading prepositions; articles too for `proper`/`demonym` | all candidates | `di Fiorenza` → `Fiorenza`; `la Chiesa` → `Chiesa` |
| **6. Canonical form** | first letter capitalized; `unify_canonicals()` gives each entity one category and one written form | 32 entities with several forms | `Geryon`/`Gerione`, `Gesù Cristo`/`Cristo`, `Maria`/`Maria Vergine`, `Ilio`/`Troia`, `Minos`/`Minosse` |
| **7. Overlapping rows of one entity** | `resolve_overlaps()`: keep the best-ranked row | 8 dropped (+3 identical spans) | `'Deus sabaòth'` under the seed row `Deus`; `casa da Calboli` under `Calboli` |

## 2. Review Table (`review.tsv`, 1,015 decisions: 566 keep, 448 drop)

| Class | Keep | Drop | Default before review |
| :--- | ---: | ---: | :--- |
| `C` (both models, disagreeing) | 176 | 25 | Qwen row |
| `1:qwen3.8fn` | 215 | 94 | — |
| `1:gemma4` | 133 | 317 | — |
| `B:*` (seed rows) | 41 | 8 | keep |
| `A` (both models agree) | 2 | 4 | keep |

### Drop reasons (by note; a note may name more than one)

| Pattern | Rows | Examples |
| :--- | ---: | :--- |
| **Common nouns, abstractions, metaphors** | 55 / 35 / 28 | `cherci`, `dolce mondo`; `la divina vendetta`, `voler divino`; `la navicella del mio ingegno` |
| **Plural referents** not caught by rule 3 | 49 | `li antichi spiriti dolenti`, `la perduta gente`, `angeli neri` |
| **Vocatives and deictic descriptions** | 25 / 17 | `anima viva`, `spirito incarcerato`; `colui ch'attende là`, `Quell' anima gentil` |
| **Variants of a kept row** (other span, same referent) | 31 | `il buono accoglitor`, `quella nobil patrïa natio` |
| **Compass points, the heavens** | 11 / 7 | `l'occidente`, `settentrïon`; `superne rote`, `l'etterne rote` |
| **Attributes of God, heraldic emblems, quotations** | 9 / 5 / 3 | `La divina bontà`, `il proveder divino`; `i gigli gialli`, `le palle de l'oro`; `Beati pacifici` |
| **Spans with a verb or an adverbial clause** | 4 / 5 | `Donna è gentil nel ciel`; `là dove 'l sol tace` |

### Keep with corrections

| Pattern | Examples |
| :--- | :--- |
| **Wrong referent from missing scene context** (PLAN §2.5c) | *Inf.* 7:91 `colei ch'è tanto posta in croce` → Fortuna; *Inf.* 12:38 `colui che la gran preda levò a Dite` → Gesù Cristo; *Purg.* 7:86 `'l Mantoan` → Sordello; *Par.* 6:86 `terzo Cesare` → Tiberio; *Par.* 9:92 `la terra ond' io fui` → Marsiglia; *Par.* 17:71 `gran Lombardo` → Bartolomeo della Scala |
| **Seed rows with the wrong entity** | `Dite` as Lucifer (×5); `Costanza` d'Altavilla vs. di Svevia; `Adamo` → Maestro Adamo in *Inf.* 30; `Agusta` (*Par.* 32:119) → Maria Vergine; `Pera` → Peruzzi; `Bernardo` in *Par.* 11:79 → Bernardo di Quintavalle; bare first names → full names where an overlapping model row named the person (`Federico` → Federico II, `Ugo` → Ugo da San Vittore, `Giovanni` → San Giovanni Battista, `Simon` → Simon mago) |
| **Seed demonyms naming a person** | `'l Mantoan` → Sordello, `quel Greco` → Omero, `il Guasco` → Clemente V (`periphrasis` / `PERSON`) |
| **Seed rows that are not entities** | `tòsco` (poison) ×2, `latino`/`latin` as language ×3, seed tokens inside a longer periphrasis (`terzo Cesare`, `gran Lombardo`) |
| **Signs and spheres named by a common word** | `Montone` → Ariete (`ASTRONOMY`); `spera ottava` → Stelle fisse; `la spera supprema` → Empireo |
| **`A` rows both models got wrong** | *Par.* 11:69 → Giulio Cesare; `Danar` (money) and `cesare` (common noun) dropped |

## 3. Post-Adoption Review (December 2026)

Claude checked the 566 `keep` rows of `review.tsv`, the 408 periphrases kept by default (seed and `A`), a 10% sample of the 448 `drop` rows, and every one-word `PERSON` canonical. `--merge` cannot be rerun (the comparison sets are gone), so the fixes are direct edits of the TSVs: 121 rows relabeled and 117 dropped. `review.tsv` is unchanged and records the merge only.

| Pattern | Rows | Examples |
| :--- | ---: | :--- |
| **One first name for several people** | 73 | `Pietro`/`Pier`/`Piero` → San Pietro, except *Purg.* 7:125 Pietro III d'Aragona and *Par.* 10:107 Pietro Lombardo; `Carlo` → Carlo I d'Angiò, Carlo II d'Angiò, Carlo di Valois, Carlo Martello; `Guido` → Cavalcanti, Guinizzelli, del Cassero, II da Romena, Guerra il Vecchio; `Federigo` → Federico II / Federico III d'Aragona; `Alberto`, `Bruto`, `Alessandro`, `Silvestro`, `Tolomeo`, `Nino`, `Giovanna`, `Guiglielmo`; `Bernardo` → San Bernardo (vs. Bernardo di Quintavalle); `Lin` → Papa Lino (vs. the poet `Lino`); *Par.* 16:25 `San Giovanni` → San Giovanni Battista |
| **Two written forms of one entity** | 19 | `Scipione` → Scipione l'Africano; `Catalan`/`Catalano` → Catalano dei Malavolti; `Ridolfo`/`Rodolfo` → Rodolfo I d'Asburgo; `Rinier` → Rinieri da Calboli; `Narcisso` → Narciso; `Pasife` → Pasifae; `Povertà` → Madonna Povertà; `Venceslao II` → Venceslao II di Boemia; `Battistero di Firenze` → Battistero di San Giovanni; `Gabriele` → Arcangelo Gabriele (×3, `CREATURE` → `DEITY`); `Alberigo` → Frate Alberigo (×2); *Par.* 32:35 `Benedetto` → San Benedetto |
| **Places filed as saints** | 4 | *Inf.* 19:17 `mio bel San Giovanni` → Battistero di San Giovanni; *Inf.* 16:100 `San Benedetto` → San Benedetto dell'Alpe; *Inf.* 18:32, 31:59 `San Pietro` → Basilica di San Pietro (`PLACE`) |
| **Wrong referent** | 12 | *Inf.* 13:68 `Augusto` → Federico II; *Purg.* 7:128 `Beatrice` → Beatrice di Provenza; *Inf.* 15:112 `servo de' servi` → Bonifacio VIII; *Inf.* 6:96 `la nimica podesta`, *Inf.* 19:91 `Nostro Segnore`, *Purg.* 6:118 `sommo Giove` → Gesù Cristo; *Purg.* 33:134 `la bella donna` → Matelda; `Clemente` → Clemente IV, `Innocenzio` → Innocenzo III, `Onorio` → Onorio III, `Anastasio` → Anastasio II |
| **Planet, not god** | 9 | *Par.* 18:95, 22:145, 27:14 `Giove`/`Iove`; *Purg.* 2:14, *Par.* 14:101, 27:14 `Marte`; *Purg.* 19:3 `Saturno`; *Purg.* 27:95 `Citerea` (`DEITY` → `ASTRONOMY`); *Par.* 5:93 `secondo regno` → Mercurio |
| **Other category fixes** | 2 | `Raffaele` → Arcangelo Raffaele (`CREATURE` → `DEITY`, as `Arcangelo Michele`); `Fede` (`PERSON` → `DEITY`, as Fortuna) |
| **Role nouns (rule 1 extended)** | 94 dropped | `is_role_noun_phrase()`: a `PERSON` periphrasis of one role noun (`maestro`, `poeta`, `padre`, `donna`, `duca`, `anima`, `luce`, `fiamma` …) and adjectives, in any case, without `nostro` or `primo`. Rule 1 missed these because the word was capitalized (`Maestro` ×20, `Poeta` ×3) or had an adjective (`Lo buon maestro` ×7, `dolce padre`, `la bella donna` ×6, `santo padre`, `la benedetta fiamma`, `l'anima santa`). Also applied in gazetteer Pass 2 (`altissimo poeta`) |
| **Lone demonyms (rule 1 extended)** | 4 dropped | `is_role_noun_phrase()` also reports a `PERSON` periphrasis whose only content word is a demonym (`_GENTILIC_LEMMAS`, the gazetteer's demonyms in the singular): *Inf.* 30:122 `Greco` (Sinone), *Purg.* 7:86 `'l Mantoan` (Sordello), *Purg.* 22:101 `Greco` (Omero), *Par.* 17:82 `il Guasco` (Clemente V). With an adjective it stays (`gran Lombardo` → Bartolomeo della Scala) |
| **Title as predicate** | 1 dropped | *Par.* 6:10 `Cesare fui` (Giustiniano): the title is predicated, not used to refer; not a rule, since `Cesare` is also Julius Caesar's name |
| **Demonstrative + one word** | 14 dropped | `is_role_noun_phrase()` also reports a `PERSON` periphrasis of a demonstrative and one content word: `quel` stands for a noun of the scene (`pastore e quel di Brescia` is the bishop; `quel di Spagna`, `quel di Boemme`, `quel di Portogallo`, `quel di Rascia` are kings). Also `quel di Gallura`, `quel da Duera`, `quel di Beccheria`, `quel da Esti`, `quel da Pisa`, `quel da Lucca`, `quel di Lemosì`, `quel d'Alagna`, `quella Rodopëa`. The place or family name inside stays a mention; ten people mentioned only this way (Azzo VIII d'Este, Buoso da Duera, Fillide …) leave `index.tsv` |
| **Family names filed as persons** | 2 | *Inf.* 32:116 `Duera`, 32:119 `Beccheria` (`PERSON` → `GROUP`) |
| **Not an entity** | 2 dropped | *Inf.* 31:92 `sommo Giove` (the `Giove` row covers it); *Par.* 30:9 `la più bella` (the brightest fading star) |
| **Common words read as names** | 2 dropped | *Inf.* 27:21 `Istra` (Lombard adverb "now", not Istria); *Purg.* 3:25 `Vespero` (the evening hour, not Venus). Both came from the `proper_noun/` seed and were found when that layer was re-adjudicated |
| **Span cut short** | 2 extended | Found by requiring one dependency head per mention: *Inf.* 10:26 `quella nobil patrïa` → `quella nobil patrïa natio` (`natio` is the head in `dep/` and `morph/`; `review.tsv` records the longer span as a dropped variant); *Par.* 13:40 `quel che, forato da la lancia` → through `sodisfece` (41:6), the end of the relative clause |
| **Found in the coreference tables of *Purgatorio* (2026-12-28)** | 4 corrected, 2 dropped | *Purg.* 1:91 `donna del ciel` → Beatrice (1:53), not Maria Vergine; 2:95 `quei che leva quando e cui li piace` → Angelo nocchiero, not Dio; 6:114 `Cesare` → Alberto I d'Asburgo (6:97), 20:91 `Pilato` → Filippo IV di Francia. Dropped: 6:92 `Cesare`, the emperor whoever he is; 33:77 `quello che si reca 'l bordon`, where *per quello che* is "for the reason that" and not Dante |
| **Found in the coreference tables of *Paradiso* (2026-12-29)** | 3 dropped | *Par.* 16:59 `Cesare`, the emperor whoever he is, as in *Purg.* 6:92, not Giulio Cesare; 20:65 `giusto rege`, a just king in general, not Dio; 27:57 `difesa di Dio`, which is called on to rise, not Chiesa (*Dio* in it stays) |
| **Found by comparing with the v1 passes of `../dante-analyze` (2026-12-30)** | 1 dropped | *Par.* 3:18 `quel ch'accese amor tra l'omo e 'l fonte` is the error of Narciso and not the man; *l'omo* names him in the coreference |
| **Found by listing who comes on stage (2026-12-30)** | 1 renamed | *Inf.* 9:38 `tre furïe infernal` `Furie` → `Erinni`, as in 9:45 *le feroci Erine*: the same three, who were two figures in the graph |

The `keep` rows had one wrong referent (*Inf.* 6:96). In the `drop` sample, no real entity had been dropped; the vocative and deictic drops agree with the extended rule.

## 4. Known Residue

- Three one-name canonicals stay bare because the referent is disputed: `Carlo` at *Par.* 8:72 (Carlo I or II d'Angiò), `Giovanni` at *Par.* 4:29 (the Baptist or the Evangelist), `Arrigo` at *Inf.* 6:80 (unidentified).
- Unique one-word names (`Folco`, `Pia`, `Romeo`, `Sordello`) are kept as they are; only names shared by several people were expanded.
- `'l Cardinale` (*Inf.* 10:120 → Ottaviano degli Ubaldini) stays: in Dante's time the title alone named him (antonomasia). Titles are judged row by row, not by rule.
- Generic canonicals (`Papa`, `Angelo`) remain where the span names an office or an unnamed angel.
- The review decisions and the post-adoption review were made by Claude; a person's spot check is pending.
