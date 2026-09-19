import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Brush -> RayCast does `import pyvista as pv` at module load time just to
# annotate a parameter type (`plotter: pv.plotter`). We don't need real
# PyVista/VTK to test Brush, so stub it out before importing, the same way
# test_brush_manager.py stubs pyvistaqt.
sys.modules.setdefault("pyvista", MagicMock())

from src.painting.Brush import Brush
from src.painting.RayCast import RaycastHit
from src.core.Terrain import Terrain
from src.core.Exceptions import TerrainValidationError


class TestBrush(unittest.TestCase):
    def setUp(self):
        # Flat terrain: slope is 0 everywhere, so the gradient-aware soil
        # init in Terrain._initialize_soil_from_terrain collapses to the
        # flat defaults (sand=50, silt=30, clay=20, depth=0.6), which keeps
        # the arithmetic in these tests easy to check by hand.
        self.terrain = Terrain(
            width=5, height=5, spacing=1.0, latitude=0.0,
            elevations=[[0.0] * 5 for _ in range(5)],
        )
        self.brush = Brush(terrain=self.terrain, size=1)

    # -- initialization ------------------------------------------------

    def test_initialization_defaults(self):
        self.assertEqual(self.brush.size, 1)
        self.assertEqual(self.brush.paintMode, "soil")
        self.assertEqual(self.brush.effectType, "constant")
        self.assertEqual(self.brush.depthEditMode, "add")
        self.assertAlmostEqual(self.brush.depthValue, 1.0)
        self.assertAlmostEqual(self.brush.depthDelta, 0.1)
        # soilTarget seeded from the terrain's own cell (0,0)
        sand, silt, clay = self.brush.soilTarget
        self.assertAlmostEqual(sand, 50.0)
        self.assertAlmostEqual(silt, 30.0)
        self.assertAlmostEqual(clay, 20.0)

    # -- simple setters --------------------------------------------------

    def test_set_size_valid_and_invalid(self):
        self.brush.set_size(3)
        self.assertEqual(self.brush.size, 3)

        with self.assertRaises(ValueError):
            self.brush.set_size(0)

    def test_set_custom_soil_valid(self):
        self.brush.set_custom_soil(60.0, 25.0, 15.0)
        self.assertEqual(self.brush.soilTarget, (60.0, 25.0, 15.0))

    def test_set_custom_soil_rejects_non_numeric(self):
        with self.assertRaises(TerrainValidationError):
            self.brush.set_custom_soil("a lot", 25.0, 15.0)

    def test_set_custom_soil_rejects_bad_sum(self):
        # Doesn't sum to 100 -> SoilValidator should reject it.
        with self.assertRaises(TerrainValidationError):
            self.brush.set_custom_soil(50.0, 50.0, 50.0)

    def test_set_custom_soil_rejects_out_of_range(self):
        with self.assertRaises(TerrainValidationError):
            self.brush.set_custom_soil(-10.0, 60.0, 50.0)

    def test_set_effect_type_valid_and_invalid(self):
        for effect in ("constant", "gaussian", "intelligent"):
            self.brush.set_effect_type(effect)
            self.assertEqual(self.brush.effectType, effect)

        with self.assertRaises(ValueError):
            self.brush.set_effect_type("sparkle")

    def test_set_depth_mode_valid_and_invalid(self):
        for mode in ("set", "add", "subtract"):
            self.brush.set_depth_mode(mode)
            self.assertEqual(self.brush.depthEditMode, mode)

        with self.assertRaises(ValueError):
            self.brush.set_depth_mode("erase")

    def test_set_depth_value_clamps_negative_to_zero(self):
        self.brush.set_depth_value(-5.0)
        self.assertEqual(self.brush.depthValue, 0.0)

    def test_set_depth_delta_clamps_negative_to_zero(self):
        self.brush.set_depth_delta(-2.0)
        self.assertEqual(self.brush.depthDelta, 0.0)

    # -- circular footprint ----------------------------------------------

    def test_circle_mask_is_a_real_circle_not_a_square(self):
        # radius=1: centre + 4 orthogonal neighbours (a "plus"), corners
        # excluded. This is the fix for the A2-reported square-brush bug.
        mask = self.brush._get_circle_mask(1)
        self.assertEqual(mask.shape, (3, 3))
        self.assertEqual(int(mask.sum()), 5)
        self.assertFalse(mask[0, 0])   # corner excluded
        self.assertFalse(mask[0, 2])
        self.assertFalse(mask[2, 0])
        self.assertFalse(mask[2, 2])
        self.assertTrue(mask[1, 1])    # centre included
        self.assertTrue(mask[0, 1])    # orthogonal neighbour included

    def test_circle_mask_radius_two_cell_count(self):
        # Standard midpoint-circle cell count for radius 2 is 13.
        mask = self.brush._get_circle_mask(2)
        self.assertEqual(int(mask.sum()), 13)

    # -- painting: soil, single cell / radius --------------------------

    def test_paint_single_cell(self):
        self.brush.set_custom_soil(0.0, 0.0, 100.0)
        hit = RaycastHit(world_position=(2.0, 2.0, 0.0), cell_row=2, cell_col=2)
        result = self.brush.paint(hit)

        self.assertEqual(result, (2, 3, 2, 3))
        sand, silt, clay = self.terrain.get_soil_texture(2, 2)
        self.assertAlmostEqual(sand, 0.0)
        self.assertAlmostEqual(silt, 0.0)
        self.assertAlmostEqual(clay, 100.0)
        self.assertTrue(self.terrain.is_soil_modified)

    def test_paint_radius_brush_only_touches_circle_cells(self):
        # size=3 -> radius=1 -> plus-shaped footprint around (2,2).
        self.brush.set_size(3)
        self.brush.set_custom_soil(0.0, 100.0, 0.0)
        hit = RaycastHit(world_position=(2.0, 2.0, 0.0), cell_row=2, cell_col=2)
        self.brush.paint(hit)

        plus_cells = [(2, 2), (1, 2), (3, 2), (2, 1), (2, 3)]
        for r, c in plus_cells:
            _, silt, _ = self.terrain.get_soil_texture(r, c)
            self.assertAlmostEqual(silt, 100.0, msg=f"cell {(r, c)} should be painted")

        corner_cells = [(1, 1), (1, 3), (3, 1), (3, 3)]
        for r, c in corner_cells:
            _, silt, _ = self.terrain.get_soil_texture(r, c)
            self.assertAlmostEqual(silt, 30.0, msg=f"corner {(r, c)} should be untouched")

    def test_paint_boundary_protection(self):
        # Centre at a corner; bounds-checking should skip invalid cells silently.
        self.brush.set_size(3)
        hit = RaycastHit(world_position=(0.0, 0.0, 0.0), cell_row=0, cell_col=0)
        try:
            result = self.brush.paint(hit)
        except IndexError:
            self.fail("paint() raised IndexError on boundary cells!")
        self.assertIsNotNone(result)

    def test_paint_returns_none_when_entirely_out_of_bounds(self):
        hit = RaycastHit(world_position=(0.0, 0.0, 0.0), cell_row=-10, cell_col=-10)
        result = self.brush.paint(hit)
        self.assertIsNone(result)

    def test_paint_sequential_texture_overwrites(self):
        hit = RaycastHit(world_position=(2.0, 2.0, 0.0), cell_row=2, cell_col=2)

        self.brush.set_custom_soil(100.0, 0.0, 0.0)
        self.brush.paint(hit)
        self.brush.set_custom_soil(0.0, 100.0, 0.0)
        self.brush.paint(hit)

        sand, silt, clay = self.terrain.get_soil_texture(2, 2)
        self.assertAlmostEqual(sand, 0.0)
        self.assertAlmostEqual(silt, 100.0)
        self.assertAlmostEqual(clay, 0.0)

    # -- painting: depth modes -------------------------------------------

    def test_paint_depth_add(self):
        self.brush.set_paint_mode("depth")
        self.brush.set_depth_mode("add")
        self.brush.set_depth_delta(0.5)
        before = float(self.terrain.depth[2, 2])

        hit = RaycastHit(world_position=(2.0, 2.0, 0.0), cell_row=2, cell_col=2)
        self.brush.paint(hit)

        self.assertAlmostEqual(float(self.terrain.depth[2, 2]), before + 0.5, places=5)

    def test_paint_depth_set(self):
        self.brush.set_paint_mode("depth")
        self.brush.set_depth_mode("set")
        self.brush.set_depth_value(2.0)

        hit = RaycastHit(world_position=(2.0, 2.0, 0.0), cell_row=2, cell_col=2)
        self.brush.paint(hit)

        # size=1 -> full weight -> the cell is set exactly to depthValue.
        self.assertAlmostEqual(float(self.terrain.depth[2, 2]), 2.0, places=5)

    def test_paint_depth_subtract_clamps_at_zero(self):
        self.brush.set_paint_mode("depth")
        self.brush.set_depth_mode("subtract")
        self.brush.set_depth_delta(1000.0)  # far more than any starting depth

        hit = RaycastHit(world_position=(2.0, 2.0, 0.0), cell_row=2, cell_col=2)
        self.brush.paint(hit)

        self.assertGreaterEqual(float(self.terrain.depth[2, 2]), 0.0)
        self.assertAlmostEqual(float(self.terrain.depth[2, 2]), 0.0, places=5)

    def test_paint_soil_mode_does_not_touch_depth(self):
        before = self.terrain.depth.copy()
        self.brush.set_paint_mode("soil")
        self.brush.set_custom_soil(0.0, 0.0, 100.0)
        hit = RaycastHit(world_position=(2.0, 2.0, 0.0), cell_row=2, cell_col=2)
        self.brush.paint(hit)

        self.assertTrue((self.terrain.depth == before).all())

    # -- falloff effects ---------------------------------------------------

    def test_gaussian_effect_fades_towards_edge(self):
        self.brush.set_size(5)  # radius=2
        self.brush.set_effect_type("gaussian")
        weights = self.brush._get_weights(2, 2, 2)

        centre = weights[2, 2]
        edge = weights[0, 2]  # top of the circle, radius away from centre
        self.assertAlmostEqual(centre, 1.0, places=5)
        self.assertLess(edge, centre)
        self.assertGreaterEqual(edge, 0.0)

    def test_constant_effect_is_binary(self):
        self.brush.set_size(5)
        self.brush.set_effect_type("constant")
        weights = self.brush._get_weights(2, 2, 2)
        unique_values = set(weights.round(6).flatten().tolist())
        self.assertTrue(unique_values.issubset({0.0, 1.0}))

    def test_intelligent_effect_softens_on_steep_slope(self):
        # A terrain with a real slope so the intelligent-mode gradient
        # lookup has something to bite on: a ramp along the rows.
        ramp = [[float(row) * 3.0 for _ in range(5)] for row in range(5)]
        sloped_terrain = Terrain(width=5, height=5, spacing=1.0, latitude=0.0, elevations=ramp)
        brush = Brush(terrain=sloped_terrain, size=5)
        brush.set_effect_type("intelligent")

        weights = brush._get_weights(2, 2, 2)
        # Should stay a valid weight field: same shape as the circle,
        # bounded in [0, 1], with the centre still weighted highest.
        self.assertEqual(weights.shape, (5, 5))
        self.assertTrue((weights >= 0.0).all())
        self.assertTrue((weights <= 1.0 + 1e-6).all())
        self.assertGreaterEqual(weights[2, 2], weights[0, 2])


if __name__ == "__main__":
    unittest.main()
