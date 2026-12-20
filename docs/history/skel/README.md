# skel — Layer 5: Predicate-Argument Skeleton

> **Storage update** — Accepted annotations live in `annotations/`.
> Use `make check` at the project root. The per-layer generation commands
> below describe the historical workflow at `541aca1`. See the
> [retirement record](../../../redesign/RETIREMENT.md) for current tools.

Canonical predicate ↔ argument tuples binding Layers 1–4 (`tokens`, `morph/`, `case/`, `np/`, `dep/`) into bare propositions citing **token positions** rather than raw strings or lemmas. This is the raw syntactic skeleton only: **no semantic frame, no discourse coreference, no lexical normalization beyond UD preposition lemmas.** Role labels are UD-derived (`subj`, `obj`, `iobj`, `attr`, `xcomp`, `ccomp`, `obl[:<preposition_lemma>]`).

**Status**: Canonicalized across all 100 cantos (**17,840 canonical tuples**) and verified offline at **0 hard / 0 soft** violations (`make -C skel check`).

## Documents

Each document in `skel/` has a single, distinct role:

- **[`ARCHITECTURE.md`](ARCHITECTURE.md)** — **Current implementation & design**: purpose, data model, cross-layer derivation/canonicalization pipeline, `dante_corpus/skel/` & `skel/` module architecture, verification gates, and portability seams.
- **[`RULES.md`](../../rules/RULES.md)** / **[`RULES-ja.md`](../../rules/RULES-ja.md)** — **Descriptive grammar specification**: all 29 active rules (`D1`–`D16`, `S1`–`S4`, `N1`–`N4`, `V1`–`V5`) with live corpus firing counts and auto-extracted verbatim *Divina Commedia* citations (English & Japanese).
- **[`HISTORY.md`](HISTORY.md)** — **Construction & restructuring history**: narrative overview of Phases 4–8 (initial LLM generation, cross-layer calibration of Layers 2–4, modular refactoring) and the December 2026 canonicalization (`76e3c8d`).
- **[`CORRECTIONS.md`](CORRECTIONS.md)** — **LLM correction log**: pattern summary of the `76e3c8d` canonicalization pass, manual Phase 7 edits, and upstream cross-layer retag records.

## Output Format

`skel/<canticle>/NN.tsv` — one tab-separated row per `(predicate, argument)` pair: `line  token  word  role  arg_line  arg_token`.
- `arg_line=0, arg_token=0` marks a pro-drop `∅` subject (`role=subj`) or an argumentless predicate (`role=""`).
- A `token=0` sentinel row (empty `word`/`role`, `0  0`) marks a line with no predicates.

Example (`skel/inferno/01.tsv` lines 67 & 73):

```tsv
line	token	word	role	arg_line	arg_token
67	1	Rispuosemi	subj	0	0
67	1	Rispuosemi	iobj	67	1
67	1	Rispuosemi	ccomp	67	6
67	6	fui	subj	0	0
67	6	fui	attr	67	4
73	2	fui	subj	0	0
73	2	fui	attr	73	1
```

## Usage

### Querying (Consumers, Zero Model Calls)

```bash
dante-corpus text skel inferno 1:1-9
dante-corpus text skel inferno 1:67-78 --format json
```

In Python, read grouped, ID-addressed `SkelTuple` objects via `Canto.skel()`. Serve-time helpers `skel.antecedent()` (relative-pronoun antecedent NP), `skel.pro_drop_features()` (person/number for `subj=(0, 0)`), `skel.arg_conjuncts()` (the other members of a coordinated argument, which the skeleton cites by its head only), and `skel.arg_entity()` (the [`entity/`](../entity/README.md) mention headed at an argument, via `skel.entity_head_index()`) are derived on demand in `dante_corpus/skel/io.py`. `dante-corpus text skel` appends `-> <canonical>` to such arguments and antecedents (`entity_id` / `canonical` in `--format json`), and lists an argument's conjuncts after it joined by ` + ` (`conjuncts` in `--format json`).

`skel.proposition()` (`dante_corpus/skel/props.py`) adds each predicate's **propositional attributes**, also derived on demand from `morph/` + `dep/` + `case/`: composite tense and mood (with the modal, if any), voice (`active` / `passive` / `impersonal` / `reflexive`), polarity with its negator tokens, and the clause's link to its governor (Layer-4 relation plus `mark`/`cc` markers). `dante-corpus text skel` prints them as `props` and `link` lines under each predicate; `--format json` adds a `props` object:

```text
3: ché la diritta via era smarrita.
    (3.1) smarrita
        props    imperfect indicative · passive
        link     advcl -> (2.1) ritrovai [ché]
        subj     [la diritta via] (3.1)
```

### Validation, Inspection & Rule Documentation

```bash
make -C skel check                    # validate all 100 cantos offline (0 hard / 0 soft)
make -C skel stats                    # validate and summarize soft counts by class
make -C skel repair                   # deterministic repairs only (no model call)

uv run tools/skel/read.py inferno 16 43     # inspect one position across all five layers
uv run tools/skel/read.py inferno 16 43 48  # inspect a line range

uv run tools/skel/census_rules.py           # run 100-canto rule census
uv run tools/skel/generate_rules_doc.py     # regenerate RULES.md & RULES-ja.md from live corpus
```

### Build / Fix Drivers (Build-Time Only)

The local LLM model is configured in [`../model.mk`](../../../model.mk) (overridable via `MODEL=...`) and is only invoked by explicit build/fix runs:

```bash
make -C skel MODEL=ollama:gpt-oss
uv run skel/skel.py inferno [-c SPEC] [-m MODEL] [--chunk 12] [--force] [--check] [--stats]
uv run skel/skel.py inferno -m ollama:gpt-oss --fix [--no-whole] [--log skel-inferno.log]
```

`-c`/`--canto` accepts canto specs such as `1`, `11-20`, `12-`, `-20`, or comma-separated mixes (`1,3-5,11-`).
