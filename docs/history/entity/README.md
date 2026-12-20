# entity — Entity Mention Layer

> **Storage update** — Accepted annotations live in `annotations/`.
> Use `make check` at the project root. The per-layer generation commands
> below describe the historical workflow at `541aca1`. See the
> [retirement record](../../../redesign/RETIREMENT.md) for current tools.

Token-addressed, multi-line capable entity mentions across all 100 cantos of Dante's *Divina Commedia*, built for downstream **translation** and **interpretation**.

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the data model, how the committed data was built (the deterministic `--bootstrap` seed from `proper_noun/` + `morph/` + `dep/` + `gazetteer.py`, two `dante_corpus.harness` LLM runs, and the `--merge` with the review table `review.tsv`), and module architecture. [`CORRECTIONS.md`](CORRECTIONS.md) summarizes the corrections made in the merge.

## Scope & Schema

Unlike plain surface proper-noun lists (which miss Dante's pervasive classical and theological epithets) and Layer-3 `np/` spans (which are restricted to single lines and over-inclusive), `entity/<canticle>/NN.tsv` captures referential entity mentions across verse line boundaries:

```
start_line	start_token	end_line	end_token	text	mention_type	category	canonical
70	3	70	3	Iulio	proper	PERSON	Giulio Cesare
71	4	71	4	Roma	proper	PLACE	Roma
71	8	71	8	Augusto	proper	PERSON	Augusto
72	5	72	8	dèi falsi e bugiardi	periphrasis	DEITY	Dèi pagani
73	6	74	3	quel giusto figliuol d'Anchise	periphrasis	PERSON	Enea
74	3	74	3	Anchise	proper	PERSON	Anchise
74	7	74	7	Troia	proper	PLACE	Troia
75	5	75	5	Ilïón	proper	PLACE	Troia
```

### Closed Vocabularies

- **`mention_type`**:
  - `proper` — Literal proper names (`Virgilio`, `Beatrice`, `Roma`, `Iulio`, `Agnus Dei`).
  - `periphrasis` — Epithets, titles, and multi-token periphrases referring to a specific entity (`quel giusto figliuol d'Anchise` → `Enea`, `il cantor de lo Spirito Santo` → `Davide`, `fi' di Pietro Bernardone` → `San Francesco`, `imperador del doloroso regno` → `Lucifero`).
  - `demonym` — Peoples, civic demonyms, religious groups, and factions (`lombardi` → `Lombardi`, `mantoani` → `Mantovani`, `Guelfi` → `Guelfi`).
- **`category`**:
  - `PERSON` (historical, biblical, literary, and mythological persons/souls)
  - `DEITY` (Triune God, Christ, Virgin Mary, angelic orders, Greco-Roman deities, Muses)
  - `CREATURE` (demons, Malebranche, mythological monsters & underworld guardians)
  - `PLACE` (cities, rivers, mountains, regions, realms/circles of the afterlife)
  - `GROUP` (peoples, demonyms, noble families, factions, religious orders/Church)
  - `ASTRONOMY` (planets, stars, constellations, celestial spheres)
  - `WORK` (books, scriptures, liturgical hymns, canzoni)
  - `OTHER` (symbolic/heraldic entities such as `Aquila imperiale`)

## Usage

```bash
make -C entity check                    # validate all 100 cantos (0 model calls)
make -C entity stats                    # validate and print category/type breakdown
make -C entity index                    # rebuild resources/entity/index.tsv canonical concordance
make -C entity bootstrap                # rebuild the seed only (replaces the adopted data)

uv run entity/entity.py inferno -c 1-5 -m ollama:qwen3.6 --force   # LLM extraction/refinement pass
```

Consumers query the frozen layer via Python (`Canto.entities()`) or CLI (`dante-corpus text entity inferno 1:68-75`).
