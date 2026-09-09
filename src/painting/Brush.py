"""
Handles applying soil type to terrain cells.
"""

from typing import Literal

# Imports from our packages
from ..core.Terrain import Terrain
from .RayCast import RaycastHit


SOIL_TYPES = Literal["sand", "silt", "clay"]


class Brush:
    """
    Represents a painting brush that modifies soil composition on a Terrain object.
    """

    def __init__(self, terrain: Terrain, size: int = 1, soilType: SOIL_TYPES = "sand") -> None:
        self.terrain = terrain
        self.size = size
        self.soilType = soilType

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
        #print(f"[DEBUG] Brush.soilType is now: {self.soilType!r}")


    def paint(self, hit: RaycastHit):
        """
        Paint the terrain around the location that ws clicked.
        """
        #center of brush
        center_row = hit.cell_row
        center_col = hit.cell_col

        
        radius = self.size // 2

        for row in range(center_row - radius,center_row + radius + 1,): 
            for col in range(center_col - radius,center_col + radius + 1,):
                self._paint_cell(row, col)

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
