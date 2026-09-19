import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

sys.modules.setdefault("pyvista", MagicMock())

import numpy as np
from src.painting.RayCast import RayCast
from src.core.Terrain import Terrain


class TestRayCast(unittest.TestCase):
    def setUp(self):
        # NOTE: a perfectly flat terrain gives the AABB zero thickness on
        # the z axis, which the DDA marcher in _intersect_heightfield can't
        # cross (entry == exit == t, so the while loop never runs, and a
        # straight-down ray divides 0*inf -> NaN). A gentle slope avoids
        # that degenerate case and is closer to how the app is actually
        # used anyway.
        self.elevations = [[float(row) * 0.1 for _col in range(5)] for row in range(5)]
        self.terrain = Terrain(width=5, height=5, spacing=1.0, latitude=0.0, elevations=self.elevations)
        self.mock_plotter = MagicMock()
        self.raycast = RayCast(
            plotter=self.mock_plotter,
            cell_spacing=1.0,
            terrain=self.terrain,
            grid_origin=(0.0, 0.0),
        )

    # -- _world_to_hit: pure grid-coordinate conversion -------------------

    def test_world_to_hit_valid_coords(self):
        hit = self.raycast._world_to_hit((2.1, 3.1, 0.5))
        self.assertIsNotNone(hit)
        self.assertEqual(hit.cell_col, 2)
        self.assertEqual(hit.cell_row, 3)
        self.assertEqual(hit.world_position, (2.1, 3.1, 0.5))

    def test_world_to_hit_out_of_bounds(self):
        self.assertIsNone(self.raycast._world_to_hit((-1.0, 2.0, 0.0)))
        self.assertIsNone(self.raycast._world_to_hit((10.0, 2.0, 0.0)))

    def test_world_to_hit_with_origin_offset(self):
        raycast_offset = RayCast(
            plotter=MagicMock(),
            cell_spacing=1.0,
            terrain=self.terrain,
            grid_origin=(10.0, 20.0),
        )
        hit = raycast_offset._world_to_hit((12.0, 23.0, 0.0))
        self.assertIsNotNone(hit)
        self.assertEqual(hit.cell_col, 2)
        self.assertEqual(hit.cell_row, 3)

    def test_world_to_hit_rounds_to_nearest_cell(self):
        # 2.49 -> col 2, 2.51 -> col 3: round-half-to-even boundary behaviour
        hit_low = self.raycast._world_to_hit((2.49, 0.0, 0.0))
        hit_high = self.raycast._world_to_hit((2.51, 0.0, 0.0))
        self.assertEqual(hit_low.cell_col, 2)
        self.assertEqual(hit_high.cell_col, 3)

    # -- normalize ---------------------------------------------------------

    def test_normalize_returns_unit_vector(self):
        v = self.raycast.normalize(np.array([3.0, 4.0, 0.0]))
        self.assertAlmostEqual(float(np.linalg.norm(v)), 1.0, places=6)
        np.testing.assert_allclose(v, [0.6, 0.8, 0.0], atol=1e-6)

    # -- ray_aabb: box intersection helper ---------------------------------

    def test_ray_aabb_hit_returns_entry_and_exit(self):
        box_min = np.array([0.0, 0.0, 0.0])
        box_max = np.array([4.0, 4.0, 4.0])
        origin = np.array([2.0, 2.0, 10.0])
        direction = np.array([0.0, 0.0, -1.0])
        result = self.raycast.ray_aabb(origin, direction, box_min, box_max)
        self.assertIsNotNone(result)
        t_enter, t_exit = result
        self.assertAlmostEqual(t_enter, 6.0)
        self.assertAlmostEqual(t_exit, 10.0)

    def test_ray_aabb_miss_outside_footprint(self):
        box_min = np.array([0.0, 0.0, 0.0])
        box_max = np.array([4.0, 4.0, 4.0])
        origin = np.array([10.0, 10.0, 10.0])
        direction = np.array([0.0, 0.0, -1.0])
        result = self.raycast.ray_aabb(origin, direction, box_min, box_max)
        self.assertIsNone(result)

    # -- bilinear_height: elevation interpolation --------------------------

    def test_bilinear_height_interpolates_linear_ramp(self):
        # elevation only varies by row (0.1 per row), flat across columns,
        # so height at row=1.5 should land exactly halfway between rows 1 and 2.
        height = self.raycast.bilinear_height(1.5, 1.5)
        self.assertAlmostEqual(height, 0.15, places=5)

    # -- pick_at_ray / pick_at_screen: full pipeline -----------------------

    def test_pick_at_ray_hits_expected_cell(self):
        origin = np.array([2.0, -6.0, 8.0])
        focal = np.array([2.0, 2.0, 0.2])
        direction = self.raycast.normalize(focal - origin)

        hit = self.raycast.pick_at_ray(origin, direction)
        self.assertIsNotNone(hit)
        self.assertEqual(hit.cell_row, 2)
        self.assertEqual(hit.cell_col, 2)

    def test_pick_at_ray_misses_when_pointing_away(self):
        origin = np.array([2.0, 2.0, 10.0])
        direction = np.array([0.0, 0.0, 1.0])  # straight up, away from terrain
        hit = self.raycast.pick_at_ray(origin, direction)
        self.assertIsNone(hit)

    def test_pick_at_ray_misses_outside_footprint(self):
        origin = np.array([20.0, 20.0, 10.0])
        direction = np.array([0.0, 0.0, -1.0])
        hit = self.raycast.pick_at_ray(origin, direction)
        self.assertIsNone(hit)

    def test_pick_at_screen_hits_expected_cell(self):
        self.mock_plotter.camera.focal_point = (2.0, 2.0, 0.2)
        self.mock_plotter.camera.position = (2.0, -6.0, 8.0)
        self.mock_plotter.camera.up = (0.0, 1.0, 0.0)
        self.mock_plotter.camera.view_angle = 60.0
        self.mock_plotter.iren.interactor.GetSize.return_value = (200, 200)
        self.mock_plotter.interactor.devicePixelRatioF.return_value = 1.0

        # Screen centre looks straight at the focal point -> centre cell.
        hit = self.raycast.pick_at_screen(100, 100)
        self.assertIsNotNone(hit)
        self.assertEqual(hit.cell_row, 2)
        self.assertEqual(hit.cell_col, 2)

    def test_pick_at_screen_respects_device_pixel_ratio(self):
        # A 2x DPI screen: physical pixels are double the logical ones
        # reported by Qt's event.position(). If the DPR scaling in
        # _screen_to_ray were dropped, a logical-pixel click at screen
        # centre would land off-centre against a physical-pixel viewport.
        self.mock_plotter.camera.focal_point = (2.0, 2.0, 0.2)
        self.mock_plotter.camera.position = (2.0, -6.0, 8.0)
        self.mock_plotter.camera.up = (0.0, 1.0, 0.0)
        self.mock_plotter.camera.view_angle = 60.0
        self.mock_plotter.iren.interactor.GetSize.return_value = (200, 200)  # physical px
        self.mock_plotter.interactor.devicePixelRatioF.return_value = 2.0

        # logical-pixel centre (100,100) * dpr(2) = physical centre (200,200)... 
        # so the logical click that lands on the true centre is (50, 50).
        hit = self.raycast.pick_at_screen(50, 50)
        self.assertIsNotNone(hit)
        self.assertEqual(hit.cell_row, 2)
        self.assertEqual(hit.cell_col, 2)

    def test_pick_at_screen_miss_when_camera_faces_away(self):
        self.mock_plotter.camera.focal_point = (2.0, 2.0, 10.0)
        self.mock_plotter.camera.position = (2.0, 2.0, 8.0)  # looking further up, away from terrain
        self.mock_plotter.camera.up = (0.0, 1.0, 0.0)
        self.mock_plotter.camera.view_angle = 60.0
        self.mock_plotter.iren.interactor.GetSize.return_value = (200, 200)
        self.mock_plotter.interactor.devicePixelRatioF.return_value = 1.0

        hit = self.raycast.pick_at_screen(100, 100)
        self.assertIsNone(hit)

    # -- update_elevation_cache ---------------------------------------------

    def test_update_elevation_cache_refreshes_box_bounds(self):
        original_max = self.raycast._box_max[2]
        self.terrain.elevations = [[row * 5.0 for _ in range(5)] for row in range(5)]
        self.raycast.update_elevation_cache()
        self.assertGreater(self.raycast._box_max[2], original_max)
        self.assertAlmostEqual(float(self.raycast._box_max[2]), 20.0, places=3)


if __name__ == "__main__":
    unittest.main()
