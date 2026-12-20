# dep — Layer 4: Dependency Trees (Universal Dependencies)

> **Storage update** — Accepted annotations live in `annotations/`.
> Use `make check` at the project root. The per-layer generation commands
> below describe the historical workflow at `541aca1`. See the
> [retirement record](../../../redesign/RETIREMENT.md) for current tools.

Syntactic dependency trees (Universal Dependencies v2 labels) across multi-line sentence parse units for all 100 cantos of the *Divina Commedia*. Exposes clause structure without interpretive judgments (coreference, entity roles, or semantic frames stay downstream; see [`../PLAN.md`](../../../PLAN.md)).

**Status**: Complete across all 100 cantos, verified offline at **0 hard / 0 soft** (`make -C dep check`). See [`CORRECTIONS.md`](CORRECTIONS.md) for correction patterns.

## Key Design Points

- **Multi-line sentence units (`dep.sentence_groups`)**: Lines are grouped by sentence-final punctuation (`.`, `!`, `?`), sub-splitting long sentences at `;`/`:` (`MAX_UNIT_LINES = 12`). Heads may point across lines, rejoining Layer 3's single-line NPs across enjambment.
- **Index-cited tokens**: Every row stores `(head_line, head_token)` in Layer-1 1-based token coordinates, making Layer 4 directly joinable with Layers 1–3 (`dep.np_role()` derives an NP's clause function at serve time).
- **Stacked prepositions**: Multiword prepositions use UD's opening-head `case` + `fixed` convention (e.g. *in su la cima*: `in` `case→cima`, `su` `fixed→in`).
- **Derived, never stored**: NP clause roles (`np_role`), nested phrase brackets (`dante_corpus/phrase.py`), relative-pronoun antecedents (`acl:relcl` heads), and pronoun mentions (Layer-2 `PRON` joined with `dep`) are computed at serve time rather than duplicated in TSVs.

## Output Format

`dep/<canticle>/NN.tsv` — one tab-separated row per Layer-1 alpha token (`line  token  word  deprel  head_line  head_token`). The main predicate carries `deprel=root` with `head_line=0, head_token=0`. No sentinel row is needed since every line has at least one token.

Example (*Inferno* 1:1–3):

```tsv
line	token	word	deprel	head_line	head_token
1	1	Nel	case	1	2
1	2	mezzo	obl	2	2
2	1	mi	expl	2	2
2	2	ritrovai	root	0	0
3	4	via	nsubj	3	6
3	5	era	aux	3	6
3	6	smarrita	advcl	2	2
```

## Check

`--check` validates all committed artifacts offline (`dante_corpus.dep.validate_unit`):

- **Hard**: Exact token count/order per line (`count`), word match (`word`), valid in-unit head or `(0, 0)` root (`head`), acyclicity (`cycle`), at least one root per unit (`root`), and the frozen UD `DEPRELS` vocabulary (`vocab`).
- **Soft**: Multiple roots per unit, nominal `acl:relcl` heads (or Layer-2 `RELCL_HEAD` flag), at most one `obj` per predicate, and finite subject–verb person/number agreement against Layer 2 (with structural exclusions and Layer-2 `AD_SENSUM`/`FOREIGN` flags).

## Usage

### Querying (Consumers, Zero Model Calls)

```bash
dante-corpus text dep inferno 1:1-3
dante-corpus text dep inferno 1:1-3 --format json
```

In Python, read via `Canto.dep()` (`line -> tuple[DepRow, ...]`).

Nested phrase brackets are derived from these trees at serve time (`Canto.phrases()`, `Canto.bracketed()`, `dante-corpus text phrase`; see [`../dante_corpus/README.md`](../../../dante_corpus/README.md) "Phrase Bracketing"), with local labels `{n}` joining the pieces of a discontinuous constituent.

`uv run tools/dep/bracket_census.py [--examples N]` counts bracket anomalies over all 100 cantos (cut coordinators and prepositions, splits across quote contexts, overlapping gaps): a report that points at tree errors, not a gate ([phrase bracketing](../../../ARCHITECTURE.md#phrase-bracketing)).

### Validation & Build (Build-Time Only)

```bash
make -C dep check                    # validate all 100 cantos offline (0 hard / 0 soft)
make -C dep fix-labels               # deterministic off-vocabulary respelling cleanup
make -C dep fix                      # regenerate parse units with soft violations

make -C dep MODEL=ollama:gpt-oss
uv run dep/dep.py inferno [-c SPEC] [-m MODEL] [--chunk 12] [--force] [--check] [--clean]
```

`-c`/`--canto` accepts specs such as `1`, `11-20`, `12-`, `-20`, or comma-separated mixes (`1,3-5,11-`). Build model defaults come from [`../model.mk`](../../../model.mk).
