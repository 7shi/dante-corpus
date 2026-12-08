# src — Italian Source Texts & Scene Breakdowns

Italian source text of Dante's *Divina Commedia* split canto by canto (`inferno/`, `purgatorio/`, `paradiso/`), alongside `scene.py` for generating scene-by-scene summaries (`inferno.md`, `purgatorio.md`, `paradiso.md`).

## Scene Breakdowns (`scene.py`)

Each canticle summary (`<canticle>.md`) emits a `## Canto N` section with a `Lines | Scene | Summary` table divided at narrative shifts. `scene.py` generates breakdowns with an LLM (via `llm7shi`, English by default) in a two-turn planning → structured `CantoBreakdown` flow, checking line-range continuity and writing per-canto JSON checkpoints (`<canticle>/NN.json`) for resumability.

### Usage

```bash
make scenes                                        # all three canticles
make scenes MODEL=google:gemini-3-pro-preview      # override model
uv run python scene.py inferno -o inferno.md       # single canticle
uv run python scene.py inferno -o /tmp/test.md -c 1  # smoke-test one canto
```

Key options: `-o` / `--outdir`, `-m`/`--model`, `-l`/`--language`, `-c`/`--canto`, `--save`.

## Manual Corrections & Historical Notes

- **Hand-corrected summaries**: Factual and proper-noun errors in `inferno.md`, `purgatorio.md`, and `paradiso.md` (e.g. speaker/character misidentifications like Francesca, Pope Nicholas III, Justinian, Matelda, St. James; *aguglia* "eagle" misread as "needle"; setting names) were hand-corrected directly in the `.md` files against `src/<canticle>/NN.txt`. Because per-canto `NN.json` checkpoints retain raw model output, regenerating with `scene.py` overwrites these manual edits (see `git log -- src/` for the full correction list).
- **Moved reference files**: `src/ref/` (Japanese reference breakdowns and *Inferno* 1 context-lock sample) moved to `dante-analyze` in commit `859a5d9`.
