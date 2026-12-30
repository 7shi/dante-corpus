"""A title and a one-sentence summary for each scene, in English and Japanese. The scenes themselves are computed."""
from pathlib import Path

from dante_corpus.harness import load_prompts
from dante_corpus.morph import Violation

from .common import SceneAdapter, names, run


class Titles(SceneAdapter):
    fields = ("title_en", "title_ja", "summary_en", "summary_ja")
    prompts = load_prompts(Path(__file__).with_name("TITLES.md"))

    def validate(self, value, unit):
        """A name of the English line is in the Japanese one, in the same letters."""
        return [Violation(unit.line_start, "name", f"{n} is in `{kind}_en:` and has to be in `{kind}_ja:` too, in these letters: {n}")
                for kind in ("title", "summary") for n in names(unit.payload[0]) if n in value[f"{kind}_en"] and n not in value[f"{kind}_ja"]], []


if __name__ == "__main__":
    raise SystemExit(run(Titles, "titles", __doc__))
