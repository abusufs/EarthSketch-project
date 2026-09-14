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
        cell = (hit.cell_row, hit.cell_col)
        if cell == self._last_cell:
            return
        self._last_cell = cell

        row_min, row_max, col_min, col_max = self.brush.paint(hit)
        self.renderer.update_colours_region(row_min, row_max, col_min, col_max)

    def end_stroke(self) -> None:
        """Resets the tracking variable when the mouse button is released"""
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

    def set_paint_mode(self, mode):
        self.brush.set_paint_mode(mode)

    def set_depth_mode(self, mode):
        self.brush.set_depth_mode(mode)

    def set_depth_value(self, value: float):
        self.brush.set_depth_value(value)

    def set_depth_delta(self, value: float):
        self.brush.set_depth_delta(value)

    def get_paint_mode(self):
        return self.brush.paintMode