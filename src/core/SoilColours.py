"""
SoilColours.py - Shared sand/silt/clay -> RGB colour mapping.
"""

import numpy as np

# "Pure sample" colours (0-255), picked to look like actual dry soil rather
# than primary colours.
SAND_COLOUR = (196, 164, 108)   # pale, dry sandy tan
SILT_COLOUR = (134, 107, 75)    # muted silty brown
CLAY_COLOUR = (110, 61, 46)     # deep reddish clay / terracotta

_ANCHORS_01 = np.array([SAND_COLOUR, SILT_COLOUR, CLAY_COLOUR], dtype=np.float64) / 255.0


def blend_rgb(sand: float, silt: float, clay: float) -> tuple:
    """
    Blend a single sand/silt/clay percentage triple (0-100, ~summing to 100)
    into an (r, g, b) tuple of ints in 0-255.
    """
    total = max(sand + silt + clay, 1e-9)
    weights = np.array([sand, silt, clay], dtype=np.float64) / total
    rgb = np.clip(weights @ _ANCHORS_01, 0.0, 1.0)
    return tuple(int(round(v * 255)) for v in rgb)


def blend_rgb_grid(sand: np.ndarray, silt: np.ndarray, clay: np.ndarray) -> np.ndarray:
    """
    Vectorized version for whole grids of equal shape. sand/silt/clay are
    percentages (0-100, each cell ~summing to 100). Returns a float32 array
    of shape (*sand.shape, 3) with values in [0, 1], ready to use directly
    as vertex/cell colour data.
    """
    total = np.clip(sand + silt + clay, 1e-9, None)
    a = (sand / total)[..., None]
    b = (silt / total)[..., None]
    c = (clay / total)[..., None]
    rgb = a * _ANCHORS_01[0] + b * _ANCHORS_01[1] + c * _ANCHORS_01[2]
    return np.clip(rgb, 0.0, 1.0).astype(np.float32)
