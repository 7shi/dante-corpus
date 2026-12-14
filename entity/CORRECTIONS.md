# entity — Correction Patterns

This document classifies the corrections made when the committed `entity/<canticle>/NN.tsv` data was built (December 2026) from three sets: the deterministic `--bootstrap` seed and two independent LLM runs (`gemma-4-31b-it`, `Qwen3.8-Flash-Next`), merged by `entity.py --merge` ([`merge.py`](merge.py)). The candidate classes (`B:*`, `A`, `C`, `1:<model>`) and the merge steps are described in [`ARCHITECTURE.md`](ARCHITECTURE.md) §3.2; the analysis that motivated the rules is in [`PLAN.md`](PLAN.md).

Every decision not made by a rule is a row of [`review.tsv`](review.tsv) with a note. The review decisions were drafted by Claude and have not all been checked by a person.

Result: **3,011 mentions** (seed 2,171; gemma4 3,856; qwen3.8fn 3,550), **1,249** distinct canonical entities, `0 hard / 0 soft`. Non-periphrasis surfaces mapped to more than one canonical: **11**, all real homographs (gemma4 29, qwen3.8fn 31).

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

## 3. Known Residue

- First-name canonicals from the seed (`Carlo`, `Pietro`, `Giovanni`, `Federico`) are not disambiguated where no model row named the person.
- Generic canonicals (`Papa`, `Angelo`) remain where the span names an office or an unnamed angel.
- The review decisions were drafted by Claude; a person's spot check is pending.
