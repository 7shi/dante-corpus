"""Where the travellers are, who comes and goes, and the scenes this makes (`docs/SCENES.md`).

Rules over the events, with a reader's exceptions from `resources/scenes/`. No model is asked and no result is stored.
"""
from .journey import Journey, Move, Scene, Stay
from .tables import Override, Region, exceptions, region_at, regions
from .view import SceneView

__all__ = ["Journey", "Move", "Override", "Region", "Scene", "SceneView", "Stay", "exceptions", "region_at", "regions"]
