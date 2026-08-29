"""
Coordinates brush interaction with the terrain and renderer.This is MainWindows only entry point for painting
"""

from typing import Literal
from typing import Optional,Tuple
from .Brush import Brush, SOIL_TYPES
from ..rendering.Renderer import Renderer
from .RayCast import RayCast, RaycastHit
from ..core.Terrain import Terrain




class BrushManager:
    """
    Manages the currently active brush and connects painting
    operations to the terrain renderer.
    """

    def __init__(self, terrain: Terrain, renderer: Renderer) -> None:
        self.terrain = terrain
        self.renderer = renderer
        self.brush = Brush(terrain = terrain)
        self._last_cell: Optional[Tuple[int, int]] = None

    def paint(self, hit: RaycastHit) -> None:
        """
        Paint the terrain at the location returned by RayCast
        """
        cell = (hit.cell_row, hit.cell_col)
        if cell == self._last_cell:
            return
        self._last_cell = cell
        self.brush.paint(hit)
        
        # Tells the renderer that the soil data has changed:
        self.renderer.update_colours()

    def end_stroke(self) -> None:
        """Call on mouse release to reset de-duplication for the next stroke"""
        self._last_cell = None

    def set_size(self, size: int):
        """Change the current brush size."""

        self.brush.set_size(size)

    def set_soil_type(self, soilType):
        """Change the current soil type."""
        self.brush.set_soil_type(soilType)

    def get_size(self) -> int:
        """Returns the current size of the brush."""
        return self.brush.size

    def get_soil_type(self) -> SOIL_TYPES:
        """Return the currently selected soil type."""
        return self.brush.soilType