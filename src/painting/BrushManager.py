"""
Coordinates brush interaction with the terrain and renderer.This is MainWindows only entry point for painting
"""

from typing import Literal, Optional, Tuple
from typing import Optional,Tuple
from .Brush import Brush, SOIL_TYPES
from ..rendering.Renderer import Renderer
from .RayCast import RaycastHit
from ..core.Terrain import Terrain
from .UndoManager import UndoManager, PaintAction

class BrushManager:
    """
    Manages the currently active brush and connects painting
    operations to the terrain renderer.
    """

    def __init__(self, terrain: Terrain, renderer: Renderer, undo_manager: Optional[UndoManager] = None) -> None:
        self.terrain = terrain
        self.renderer = renderer
        self.brush = Brush(terrain=terrain)
        self.undo_manager = undo_manager
        self._last_cell: Optional[Tuple[int, int]] = None
        self._current_action: Optional[PaintAction] = None

    def begin_stroke(self) -> None:
        """Call on mouse press, before the first paint() of a stroke."""
        self._current_action = PaintAction()    

    def paint(self, hit: RaycastHit) -> None:
        cell = (hit.cell_row, hit.cell_col)
        if cell == self._last_cell:
            return
        self._last_cell = cell

        records = self.brush.paint(hit)
        if not records:
            return

        if self._current_action is not None:
            self._current_action.add_records(records)

        rows = [r for r, _, _, _ in records]
        cols = [c for _, c, _, _ in records]
        row_min, row_max = min(rows), max(rows) + 1
        col_min, col_max = min(cols), max(cols) + 1
        self.renderer.update_colours_region(row_min, row_max, col_min, col_max)

    def end_stroke(self) -> None:
        """Call on mouse release: reset commit undo history."""
        self._last_cell = None
        if self._current_action is not None and self.undo_manager is not None:
            self.undo_manager.push(self._current_action)
        self._current_action = None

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