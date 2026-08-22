"""
Coordinates brush interaction with the terrain and renderer.
"""

from typing import Literal

from .Brush import Brush, SoilType
from ..rendering.Renderer import Renderer
from ..rendering.RayCast import RaycastHit
from ..core.Terrain import Terrain



class BrushManager:
    """
    Manages the currently active brush and connects painting
    operations to the terrain renderer.
    """

    def __init__(self, terrain: Terrain, renderer: Renderer) -> None:
        self.terrain = terrain
        self.brush = Brush(terrain)
        self.renderer = renderer

        self.brush = Brush(
            terrain = terrain,
            size = 1,
            soilType = "sand"
        )

    def paint(self, hit: RaycastHit) -> None:
        """
        Paint the terrain at the location returned by RayCast
        """
        self.brush.paint(hit)

        # Tells the renderer that the soil data has changed:
        self.renderer.update_colours()

    def set_size(self, size):
        """Change the current brush size."""

        self.brush.size(size)

    def set_soil_type(self, soilType):
        """Change the current soil type."""
        self.brush.set_soil_type(soilType)

    def get_size(self) -> int:
        """Returns the current size of the brush."""
        return self.brush.size

    def get_soil_type(self) -> SoilType:
        """Return the currently selected soil type."""
        return self.brush.soilType