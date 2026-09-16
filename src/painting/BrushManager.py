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

            #paints cell
            row_min, row_max, col_min, col_max = self.brush.paint(intermediate_hit)

            #update region
            self.renderer.update_colours_region(
                row_min,
                row_max,
                col_min,
                col_max
            )
        self.renderer.request_render()

        self._last_cell = cell


    def interpolate(self,cell,last_cell):
        x1,y1=cell
        x2,y2 = last_cell
        delta_x = abs(x2 - x1)
        delta_y = abs(y2 - y1)
        err = delta_x-delta_y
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