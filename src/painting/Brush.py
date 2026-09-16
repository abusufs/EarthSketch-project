"""
Handles applying soil type to terrain cells.
"""

from typing import Literal, Tuple,Optional, List

# Imports from our packages
from ..core.Terrain import Terrain
from .RayCast import RaycastHit
import numpy as np


SOIL_TYPES = Literal["sand", "silt", "clay"]
PAINT_MODES = Literal["soil","depth"]
DEPTH_MODES = Literal["set", "add", "subtract"]

class Brush:
    """
    Represents a painting brush that modifies soil composition on a Terrain object.
    """

    def __init__(self, terrain: Terrain, size: int = 1, soilType: SOIL_TYPES = "sand") -> None:
        self.terrain = terrain
        self.size = size
        self.soilType = soilType

        self.paintMode: PAINT_MODES  = "soil"
        self.depthMode: DEPTH_MODES = "set"
        self.depthValue: float = 1.0
        self.depthDelta: float = 0.1

        self._mask_cache: Optional[np.ndarray] =None
        self._mask_radius: Optional[int] =None

    def set_size(self, size: int)-> None:
        """Sets the brush size."""

        #check size
        if size < 1:
            raise ValueError("Brush size must be at least 1.")

        self.size = size

    def set_soil_type(self, soilType: SOIL_TYPES) -> None:
        """Set the soil type that the brush paints."""

        if soilType not in ("sand", "silt", "clay"):
            raise ValueError("Soil type must be either 'sand', 'silt', 'clay'.")

        self.soilType = soilType
        
    def set_depth(self, depth: float) -> None:


        self.depthValue = max(depth,0.0)

    def set_paint_mode(self,mode: PAINT_MODES) -> None:
        self.paintMode = mode

    def set_depth_mode(self,mode: DEPTH_MODES) -> None:
        self.depthMode = mode

    def set_depth_delta(self, delta: float) ->None:
        self.depthDelta =max(0.0,delta)

    def _get_mask(self, radius: float) -> None:
        if self._mask_cache is None or self._mask_radius != radius:
            dr,dc = np.ogrid[-radius:radius+1,-radius:radius+1]
            self._mask_cache = dr*dr + dc*dc <= radius*radius
            self._mask_radius = radius
        return self._mask_cache
    def paint(self, hit: RaycastHit) -> List[Tuple[int, int, Tuple[float, float, float], Tuple[float, float, float]]]:
        """
        Paint the terrain in a circular area around the clicked location.
        Returns a list of (row, col, before_soil, after_soil) for every cell
        actually painted, so callers can build undo history.
        """
        center_row = hit.cell_row
        center_col = hit.cell_col
        radius = self.size // 2
        radius_sq = radius * radius

        records = []
        for row in range(center_row - radius, center_row + radius + 1):
            dr = row - center_row
            for col in range(center_col - radius, center_col + radius + 1):
                dc = col - center_col
                if dr * dr + dc * dc <= radius_sq and self._is_valid_cell(row, col):
                    before = self.terrain.get_soil_texture(row, col)
                    self._paint_cell(row, col)
                    after = self.terrain.get_soil_texture(row, col)
                    records.append((row, col, before, after))
        return records
    
    def _paint_soil(self,row_min,row_max,col_min,col_max,mask)->None:
        targets = {"sand": (100.0,0.0,0.0),"silt": (0.0,100.0,0.0),"clay": (0.0,0.0,100.0),}
        sand_t,silt_t,clay_t = targets[self.soilType]

        for array,target in (
            (self.terrain.sand, sand_t),
            (self.terrain.silt, silt_t),
            (self.terrain.clay, clay_t),
        ):
            
            self.terrain.apply_mask_update(array, row_min,row_max,col_min,col_max,mask,update_fn = lambda current, t=target: np.full_like(current,t),)

    def _paint_depth(self,row_min,row_max,col_min,col_max,mask)->None:
        if self.depthMode == "set":
            value = self.depthValue
            fn = lambda current: np.full_like(current,value)
        elif self.depthMode == "add":
            delta = self.depthDelta
            fn = lambda current: np.clip(current+delta,0,None)
        else:
            delta =self.depthDelta
            fn = lambda current: np.clip(current-delta,0,None)
        self.terrain.apply_mask_update(self.terrain.depth, row_min,row_max,col_min,col_max,mask,update_fn = fn)


    def _paint_cell(self, row: int, col: int) -> None:
        """Paint a single terrain cell."""

        # Checks if cell is inside the terrain.
        if not self._is_valid_cell(row, col):
            return
        #print(f"[DEBUG] _paint_cell using self.soilType={self.soilType!r} at ({row},{col})")

        #change the soil being changed depending on the soiltype of the object
        if self.soilType == "sand":
            self.terrain.set_soil_texture(row, col, sand=100.0, silt=0.0, clay=0.0)

        elif self.soilType == "silt":
            self.terrain.set_soil_texture(row, col, sand=0.0, silt=100.0, clay=0.0)

        elif self.soilType == "clay":
            self.terrain.set_soil_texture(row, col, sand=0.0, silt=0.0, clay=100.0)

    def _is_valid_cell(self, row: int, col: int) -> bool:
        """Check whether a grid cell exists."""

        return ( 0 <= row < self.terrain.height and 0 <= col < self.terrain.width)
