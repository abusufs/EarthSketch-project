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

        if self._last_cell is None:
            cells =[cell]
        else:
            cells = self.interpolate(cell,self._last_cell)

        for row, col in cells:

        # Create a RaycastHit for this cell
            intermediate_hit = RaycastHit(
                world_position=(0, 0, 0),
                cell_row=row,
                cell_col=col
            )

            row_min, row_max, col_min, col_max = self.brush.paint(intermediate_hit)

            self.renderer.update_colours_region(
                row_min,
                row_max,
                col_min,
                col_max
            )

        self._last_cell = cell

<<<<<<< HEAD

    def interpolate(self,cell,last_cell):
        x1,y1=cell
        x2,y2 = last_cell
        delta_x = abs(x2 - x1)
        delta_y = abs(y2 - y1)
        err = delta_y-delta_x
        cells = []

        sx = 1 if x1 < x2 else -1
        sy = 1 if y1 < y2 else -1

        x,y = x1,y1
        while True:
            cells.append((x,y))

            if x==x2 and y==y2 :
                break

            e2 = 2*err

            if e2 > -delta_y :
                err-=delta_y
                x+=sx
            if e2 < delta_x:
                err += delta_x
                
                y+=sy
        return cells
            


        
=======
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
>>>>>>> 19ac8d62302ecaabd7a8650ec62d7c7d14338913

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