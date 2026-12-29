"""Every relative Markdown link in the repository resolves to a file that exists.

The documents are the project's memory: plans, phase retrospectives, per-layer
CORRECTIONS records and the stage documents all cite each other, and a citation
that no longer resolves is how a record quietly stops being checkable. Commit
`ee47f34` repaired 23 such links at once — documents retired into successors,
sections dropped before their document was, and a directory moved to another
repository — and that only surfaced because the harness stage files were being
renamed at the time. This test is the sweep that ran then, kept so the next
rename or retirement fails here instead of years later.

The repository sweep checks relative paths. A separate check verifies section
links in guides and experiment reports with plain Markdown headings.
External URLs are skipped so both checks work offline.
"""

import os
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

# `](target)` — the only link form the repository's documents use.
LINK_RE = re.compile(r"\]\(([^)\s]+)\)")

SKIP_PREFIXES = ("http://", "https://", "mailto:", "#")
SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__"}


def markdown_files(root: Path) -> list[Path]:
    """Every tracked-looking `.md` file under `root`, tooling directories excluded."""
    files = []
    for directory, subdirs, names in os.walk(root):
        current = Path(directory)
        subdirs[:] = [
            name for name in subdirs
            if name not in SKIP_DIRS and not name.startswith(".")
            and not (current == root and name == "tmp")
        ]
        files.extend(current / name for name in names if name.endswith(".md"))
    return sorted(files)


def test_only_root_scratch_directory_is_excluded(tmp_path):
    for directory in ("tmp/cache", "docs/tmp"):
        folder = tmp_path / directory
        folder.mkdir(parents=True)
        (folder / "README.md").write_text("[missing](missing.md)", encoding="utf-8")
    assert markdown_files(tmp_path) == [tmp_path / "docs/tmp/README.md"]


def broken_links(root: Path) -> list[str]:
    """`file -> target` for every relative link whose target is missing."""
    broken = []
    for md in markdown_files(root):
        for target in LINK_RE.findall(md.read_text(encoding="utf-8")):
            if target.startswith(SKIP_PREFIXES):
                continue
            path = (md.parent / target.split("#", 1)[0]).resolve()
            if not path.exists():
                broken.append(f"{md.relative_to(root)} -> {target}")
    return broken


def test_repository_markdown_links_resolve():
    broken = broken_links(REPO_ROOT)
    assert not broken, "broken Markdown links:\n  " + "\n  ".join(broken)


def test_every_layer_and_stage_document_is_swept():
    """The sweep must actually reach the documents that cite each other the most."""
    swept = {path.relative_to(REPO_ROOT).as_posix() for path in markdown_files(REPO_ROOT)}
    for expected in (
        "PLAN.md",
        "docs/EDITING.md",
        "docs/PHRASE_BRACKETING.md",
        "docs/COREFERENCE.md",
        "docs/WORKFLOW.md",
        "docs/TOKEN_STORAGE.md",
        "docs/history/migration/MIGRATION.md",
        "experiments/README.md",
        "docs/history/entity/README.md",
        "docs/rules/RULES.md",
        "docs/rules/RULES-ja.md",
        "docs/history/skel/ARCHITECTURE.md",
        "docs/history/skel/HISTORY.md",
        "docs/history/dep/CORRECTIONS.md",
        "docs/history/case/CORRECTIONS.md",
        "src/README.md",
    ):
        assert expected in swept, f"{expected} was not swept"


def test_checker_reports_a_missing_target(tmp_path):
    """Pins the check itself: a dead relative link must be reported, a live one must not."""
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "present.md").write_text("ok\n", encoding="utf-8")
    (tmp_path / "doc.md").write_text(
        "[live](sub/present.md) [dead](sub/missing.md)\n", encoding="utf-8"
    )

    assert broken_links(tmp_path) == ["doc.md -> sub/missing.md"]


def test_checker_strips_anchors_and_skips_external_targets(tmp_path):
    """An anchor is not a path, and an external URL is not ours to resolve."""
    (tmp_path / "present.md").write_text("ok\n", encoding="utf-8")
    (tmp_path / "doc.md").write_text(
        "[anchored](present.md#a-heading) [web](https://example.invalid/x)\n"
        "[anchor only](#local) [dead anchor](gone.md#h)\n",
        encoding="utf-8",
    )

    assert broken_links(tmp_path) == ["doc.md -> gone.md#h"]


def test_knowledge_section_links():
    """The knowledge guides use unique, plain-text ATX headings for local links."""
    guides = [
        *REPO_ROOT.glob("*.md"),
        REPO_ROOT / "dante_corpus/README.md",
        REPO_ROOT / "tools/review/README.md",
        *(REPO_ROOT / "docs").rglob("*.md"),
        *(REPO_ROOT / "experiments").rglob("*.md"),
    ]
    for guide in guides:
        for target in LINK_RE.findall(guide.read_text(encoding="utf-8")):
            path, _, anchor = target.partition("#")
            if not anchor or target.startswith(("http://", "https://", "mailto:")):
                continue
            document = guide.parent / path if path else guide
            headings = re.findall(r"^#+ (.+)$", document.read_text(encoding="utf-8"), re.M)
            slugs = [re.sub(r"[^\w -]", "", title.lower()).replace(" ", "-") for title in headings]
            assert slugs.count(anchor) == 1, f"{guide.name} -> {target}"
