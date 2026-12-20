# case — Pronoun Case Annex (Layer-2 Extension)

> **Storage update** — Accepted annotations live in `annotations/`.
> Use `make check` at the project root. The per-layer generation commands
> below describe the historical workflow at `541aca1`. See the
> [retirement record](../../../redesign/RETIREMENT.md) for current tools.

Grammatical case for every pronoun and fused clitic component in the *Divina Commedia* — the one morphological feature omitted by [`morph/`](../morph/README.md). Kept as a permanent sibling extension rather than merged into `morph/*.tsv` so provenance stays clear and `morph/` content hashes remain untouched.

**Status**: Complete across all 100 cantos (`13,436` in-scope tokens / `13,507` case values), verified offline at **0 hard** (`make -C case check`). See [`CORRECTIONS.md`](CORRECTIONS.md) for correction patterns and verified structural residue against `dep/`.

## Scope & Vocabulary

- **Scope**: Derived mechanically from Layer 2 (`case.scope_slots`): every `pronoun`, `relative pronoun`, and fused token whose `pos` includes a pronoun component (`verb+pronoun`, `pronoun+pronoun`, `pronoun+preposition`, etc.). Fused tokens carry one `+`-joined case value per pronoun component in reading order (e.g. `gliel'` → `dative+accusative`).
- **Closed vocabulary (8 values)**: `nominative`, `accusative`, `dative`, `genitive`, `ablative`, `locative`, `vocative`, `reflexive`.
  - `reflexive` marks reflexive/impersonal clitics introducing no participant distinct from the subject (e.g. `si` in `mi si fu offerto`, while `mi` keeps `dative`).
  - `locative` disambiguates adverbial `ci`/`vi` (*here*/*there*) from personal pronouns.
  - `ablative` covers partitive/prepositional/comitative obliques (`ne`, `meco`/`teco`/`seco`); near-synonyms normalize via `canon_case`.
- **Independence**: Generated blind to `dep/` and `skel/` so `case/` serves as an independent read for cross-layer adjudication (`--stats`) and Layer-5 clitic derivation (`D10`–`D12`).

## Output Format

`case/<canticle>/NN.tsv` — sparse (only lines containing in-scope pronouns appear); `token` is 1-based over Layer-1 alpha tokens:

```tsv
line	token	word	case
2	1	mi	accusative
6	1	che	nominative
8	7	i'	nominative
8	8	vi	locative
```

## Check & Stats

- **`--check`** (offline, hard checks only): verifies exact in-scope token count/order (`count`), verbatim Layer-1 word match (`word`), component count for fused tokens (`slot`), and closed-vocabulary membership, non-empty (`vocab`).
- **`--stats`** (offline): reports vocabulary distribution and cross-checks `case` against `dep` (`obj`↔`accusative`, `iobj`↔`dative`, `nsubj`↔`nominative`, impossible pairings). Pass `--stats --full` to list all remaining positions.

## Usage

### Querying (Consumers, Zero Model Calls)

```bash
dante-corpus text case inferno 1:1-12
dante-corpus text case inferno 1:1-12 --format json
```

In Python, read via `Canto.case()` (sparse `line -> tuple[CaseRow, ...]`) or `case.case_index()`.

### Validation & Build (Build-Time Only)

```bash
make -C case check                     # validate all 100 cantos offline (0 hard)
make -C case stats                     # vocabulary census & dep cross-check
make -C case clean                     # drop chunks with violations

make -C case MODEL=google:gemma-4-31b-it
uv run case/case.py inferno [-c SPEC] [-m MODEL] [--chunk 12] [--force] [--check]
```

`-c`/`--canto` accepts specs such as `1`, `11-20`, `12-`, `-20`, or comma-separated mixes (`1,3-5,11-`). Build model defaults come from [`../model.mk`](../../../model.mk).
