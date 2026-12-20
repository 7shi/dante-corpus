# Stage 5.5 — Petrarch, RVF 1

## Source and edition choice

We transcribed [the poem](rvf01.txt) from [Francesco Petrarca, Canzoniere I,
Italian Wikisource](https://it.wikisource.org/wiki/Canzoniere_%28Rerum_vulgarium_fragmenta%29/Voi_ch%27ascoltate_in_rime_sparse_il_suono)
(revision timestamp 2026-04-24 17:40:28 UTC), preserving spelling and
punctuation and omitting page furniture and verse numbers.
The [Wikisource source record](https://it.wikisource.org/wiki/Discussione%3ACanzoniere_%28Rerum_vulgarium_fragmenta%29)
identifies LiberLiber as the electronic source and cites Francesco Petrarca,
*Canzoniere*, critical text and introduction by Gianfranco Contini, notes by
Daniele Ponchiroli (Turin, Einaudi, 1964, Nuova Universale Einaudi 41).
We used only the verse text. We excluded the introduction, notes and
Wikisource commentary.

## Rights and attribution

We retained the 1964 text after checking the Italian rules for critical
editions. Petrarch's original poem is in the public domain. Under
[Article 85-quater of Italian Law No. 633/1941](https://biblioteche.cultura.gov.it/export/sites/dgbid/it/documenti/legge_633_del_1941.pdf#page=31),
the special economic rights in a critical or scientific edition of a
public-domain work last 20 years from first lawful publication. That
period has elapsed for the 1964 edition. [Italian Wikisource's copyright
guide](https://it.wikisource.org/wiki/Aiuto:Copyright) describes the same
rule. This assessment concerns the Italian provision and the verse text
used here. We found no separate rights determination for this specific
edition on Wikisource.

The Wikisource page metadata lists [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
Creative Commons expressly exempts public-domain elements from the
license conditions. We credit Wikisource contributors above to document
the transcription's provenance. The repository's [CC0 dedication](../../LICENSE)
covers our own contributions, including the linguistic review and evaluation
code. It makes no claim over third-party rights.

## Reproduce the pilot

Run the following from the repository root to reproduce [the report](results.json).

```sh
uv run python -m experiments.petrarch.evaluate > tmp/rvf01-results.json
cmp tmp/rvf01-results.json experiments/petrarch/results.json
```

The driver uses the frozen Inferno rules from commit `e817e9f`. It generates
proposals before applying [the review](review.tsv). Coordinates start at
one and a dash represents an empty feature. The review was prepared with
the suggestions visible. Treat agreement as a description of this assisted
pass. Independent evaluation requires a separately annotated sample.

## What transferred

Both runs produced 106 tokens in 14 lines. With the source punctuation,
the tokenizer dropped the curly apostrophes from forms such as `ch’` and
`’l`. Mapping U+2019 to ASCII U+0027 for analysis preserves these elisions
under Dante's tokenizer. No other spelling changed. The two instances of
`et` remain visible as unknown forms.

| Input | Unique | Neighbor | Ambiguous | Unseen |
| --- | ---: | ---: | ---: | ---: |
| Source | 56 | 4 | 18 | 28 |
| Apostrophes normalized | 57 | 4 | 28 | 17 |

Normalization mainly expanded the alternatives available to a reviewer.
For normalized input, 56 of 57 unique preferences and all four neighbor
preferences agreed on all seven fields. Together they covered 61/106
tokens (57.5%) with 60/61 agreement (98.4%). The additional four examples
are too few to establish a general benefit.

- Line 6 pairs `vane speranze` with `van dolore`. The dictionary knows
  `van` only as a form of *andare*. The parallel adjectives support
  masculine singular *vano* modifying *dolore*. Keep unique readings
  reviewable even when they are frequent in training.
- Of 28 ambiguous tokens, 27 had the reviewed reading among their options.
  In line 14 the adjective `breve` agrees with masculine *sogno*. The
  lowercase adjective in training leaves gender blank.
- In total, 87/106 reviewed readings occurred among the options. The other
  19 comprise 17 unseen tokens and the two examples above. These counts
  describe available choices, not measured time savings.

After morphology review, the rules exposed 15 case slots, two embedded
mentions (`+me` and `+si`) and five adjacent attachments. Four link
prepositions to their complements (lines 5, 7, 9 and 14). The fifth links
the article to the nominalized infinitive `conoscer` in line 13. These
local hints leave the long-distance structure of the opening octave
unresolved. This pilot covers morphology and downstream hints only.
Full six-layer annotation, independent scoring, time and cost remain open.

The [RVF 2 benchmark](BENCHMARK.md) uses a separate passage to compare
proposal policies against a reference prepared before viewing suggestions.
