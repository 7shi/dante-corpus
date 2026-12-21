from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
ROOT_DIR = PACKAGE_DIR.parent
SRC_DIR = ROOT_DIR / "src"
QUOTES_DIR = ROOT_DIR / "quotes"
ANNOTATIONS_DIR = ROOT_DIR / "annotations"
GLOSSARY_DIR = ROOT_DIR / "resources" / "glossary"


def tsv_path(canticle: str, number: int, base_dir: Path) -> Path:
    """Locate one view in an explicitly selected exchange directory."""
    return base_dir / canticle / f"{number:02d}.tsv"
