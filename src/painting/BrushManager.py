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
<<<<<<< HEAD
        """
        Paint the terrain at the location returned by RayCast
        """
        if hit is None:
                    return

        cell = (hit.cell_row, hit.cell_col) #gets grid coord from hit object
        if cell == self._last_cell: #exits of mouse is hovering over same spot
            return
        self._last_cell = cell #update last cell
        self.brush.paint(hit)
        
        # Tells the renderer that the soil data has changed:
        self.renderer.update_colours()
=======
        cell = (hit.cell_row, hit.cell_col)
        if cell == self._last_cell:
            return
        self._last_cell = cell

        row_min, row_max, col_min, col_max = self.brush.paint(hit)
        self.renderer.update_colours_region(row_min, row_max, col_min, col_max)
>>>>>>> 2dbb516b565186a833af1e439a984a69f3d974e2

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