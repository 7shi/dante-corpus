# Review a Dante passage

The [review adapter](driver.py) takes one verse and selects its
complete dependency unit. It sends the entire supplied guide, source verses
and token records. It checks the cited coordinates and spelling. A human
reviewer evaluates the reasoning and uses [EditSession](../../docs/EDITING.md)
for any accepted changes.

Choose [review context](../../docs/WORKFLOW.md#select-review-context) before
running the driver. See the [harness guide](../../docs/HARNESS.md) for implementation
requirements.

For coreference, [`coref.py`](coref.py) lists the rows worth reading again, without a model
(`uv run python tools/review/coref.py inferno -c 10 --list`).

## Preview offline

Run from the repository root. The default passage is Paradiso 20.105.
The [example guide](EXAMPLE.md) supplies the review notes.

```bash
make -C tools/review plan
uv run pytest -q tests/test_review_driver.py tests/test_harness_boundary.py
```

## Run with a model

The following command makes live calls when run by the operator. Paths
are relative to the repository root. Supply a configured model identifier
in `MODEL` and select only reference material intended for the provider.

```bash
make -C tools/review run MODEL="$MODEL" PASSAGE="paradiso 20 105" GUIDE=tools/review/EXAMPLE.md
```

## Checkpoints and logs

The default output is `tmp/reviews/<canticle>/NN/<start>-<end>-<digest>.json`.
Its identity includes the unit, model, prompt digest and rendered input
digest. Changing the guide or passage data creates a different checkpoint.
Use separate output directories for independent repetitions or different
sampling settings. The module CLI accepts `--out`, `--force`, `--log` and
the other harness flags. Logs can include prompts and responses.

## Compare guides

The [paired review pilot](EXPERIMENT.md) reuses this adapter
for four held-out passages with unchanged and deliberately altered inputs.
It compares empty notes with a fixed, example-free guide and supports
offline grading. A live comparison requires an operator-selected model.
