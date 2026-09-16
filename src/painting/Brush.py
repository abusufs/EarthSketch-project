"""
Handles applying soil type or soil depth to terrain cells.
"""

from typing import Literal, Tuple, Optional
import numpy as np

from ..core.Terrain import Terrain
from .RayCast import RaycastHit


SOIL_TYPES = Literal["sand", "silt", "clay"]
PAINT_MODES = Literal["soil", "depth"]
DEPTH_MODES = Literal["set", "add", "subtract"]


class Brush:
    """
    Represents a painting brush that modifies soil composition or soil
    depth on a Terrain object, depending on the active paint mode.
    """

    def __init__(self, terrain: Terrain, size: int = 1, soilType: SOIL_TYPES = "sand") -> None:
        self.terrain = terrain
        self.size = size
        self.soilType = soilType

        self.paintMode: PAINT_MODES = "soil"
        self.depthMode: DEPTH_MODES = "set"
        self.depthValue: float = 1.0
        self.depthDelta: float = 0.1

        self._mask_cache: Optional[np.ndarray] = None
        self._mask_radius: Optional[int] = None

    def set_size(self, size: int) -> None:
        if size < 1:
            raise ValueError("Brush size must be at least 1.")
        self.size = size

    def set_soil_type(self, soilType: SOIL_TYPES) -> None:
        if soilType not in ("sand", "silt", "clay"):
            raise ValueError("Soil type must be either 'sand', 'silt', 'clay'.")
        self.soilType = soilType

    def set_paint_mode(self, mode: PAINT_MODES) -> None:
        if mode not in ("soil", "depth"):
            raise ValueError("Paint mode must be either 'soil' or 'depth'.")
        self.paintMode = mode

    def set_depth_mode(self, mode: DEPTH_MODES) -> None:
        if mode not in ("set", "add", "subtract"):
            raise ValueError("Depth mode must be 'set', 'add', or 'subtract'.")
        self.depthMode = mode

    def set_depth_value(self, value: float) -> None:
        self.depthValue = max(0.0, value)

    def set_depth_delta(self, delta: float) -> None:
        self.depthDelta = max(0.0, delta)

    def _get_mask(self, radius: int) -> np.ndarray:
        if self._mask_cache is None or self._mask_radius != radius:
            dr, dc = np.ogrid[-radius:radius + 1, -radius:radius + 1]
            self._mask_cache = dr * dr + dc * dc <= radius * radius
            self._mask_radius = radius
        return self._mask_cache

    def paint(self, hit: RaycastHit) -> Tuple[int, int, int, int]:
        """
        Paint the terrain in a circular area around the clicked location,
        applying whichever mode (soil / depth) is currently active.
        Returns (row_min, row_max, col_min, col_max) — row_max/col_max
        exclusive — the bounding box of the affected circle.
        """
        center_row = hit.cell_row
        center_col = hit.cell_col
        radius = self.size // 2

        row_min = center_row - radius
        row_max = center_row + radius + 1
        col_min = center_col - radius
        col_max = center_col + radius + 1

        mask = self._get_mask(radius)

        if self.paintMode == "soil":
            self._paint_soil(row_min, row_max, col_min, col_max, mask)
        else:
            self._paint_depth(row_min, row_max, col_min, col_max, mask)

        return row_min, row_max, col_min, col_max

    def _paint_soil(self, row_min, row_max, col_min, col_max, mask) -> None:
        targets = {"sand": (100.0, 0.0, 0.0), "silt": (0.0, 100.0, 0.0), "clay": (0.0, 0.0, 100.0)}
        sand_t, silt_t, clay_t = targets[self.soilType]

        for array, target in (
            (self.terrain.sand, sand_t),
            (self.terrain.silt, silt_t),
            (self.terrain.clay, clay_t),
        ):
            self.terrain.apply_mask_update(
                array, row_min, row_max, col_min, col_max, mask,
                update_fn=lambda current, t=target: np.full_like(current, t),
            )

    def _paint_depth(self, row_min, row_max, col_min, col_max, mask) -> None:
        if self.depthMode == "set":
            value = self.depthValue
            fn = lambda current: np.full_like(current, value)
        elif self.depthMode == "add":
            delta = self.depthDelta
            fn = lambda current: np.clip(current + delta, 0, None)
        else:  # "subtract"
            delta = self.depthDelta
            fn = lambda current: np.clip(current - delta, 0, None)

        self.terrain.apply_mask_update(self.terrain.depth, row_min, row_max, col_min, col_max, mask, update_fn=fn)