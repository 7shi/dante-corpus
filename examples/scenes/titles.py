"""A title and a one-sentence summary for each scene, in English and Japanese. The scenes themselves are computed."""
from pathlib import Path

from dante_corpus.harness import load_prompts

from .common import SceneAdapter, run


class Titles(SceneAdapter):
    fields = ("title_en", "title_ja", "summary_en", "summary_ja")
    prompts = load_prompts(Path(__file__).with_name("TITLES.md"))


if __name__ == "__main__":
    raise SystemExit(run(Titles, "titles", __doc__))
