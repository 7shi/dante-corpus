"""A retelling of each scene in a few sentences, in English and Japanese, that names nobody whom the scene does not hold."""
import re
from pathlib import Path

from dante_corpus.harness import load_prompts
from dante_corpus.morph import Violation

from .common import SceneAdapter, names, run

NAME = re.compile(r"\[([^\]]*)\]")


class Digest(SceneAdapter):
    fields = ("en", "ja")
    prompts = load_prompts(Path(__file__).with_name("DIGEST.md"))

    def validate(self, value, unit):
        allowed = names(unit.payload[0])
        wrong = {n: f for f in self.fields for n in NAME.findall(value[f]) if n not in allowed}
        hard = [Violation(unit.line_start, "name", f"[{n}] in `{f}:` is not among the names. Copy a name from the list, in the same letters.") for n, f in wrong.items()]
        hard += [Violation(unit.line_start, "name", f"`{f}:` marks no name with brackets.") for f in self.fields if not NAME.search(value[f])]
        return hard, []


if __name__ == "__main__":
    raise SystemExit(run(Digest, "digest", __doc__))
