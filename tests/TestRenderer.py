"""
Unit tests for Renderer.py - 3D mesh rendering and colour mapping
Run with: python -m unittest tests.TestRenderer -v

Extended to cover the bed-of-nails soil-depth visualization
(_build_nails, compute_depth_range, set_depth_visible,
set_depth_exaggeration) and the "depth" colour mode.
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock

# 1. Add project root to sys.path
project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# 2. Mock pyvistaqt before importing Renderer or BrushManager
sys.modules["pyvistaqt"] = MagicMock()

import unittest
import numpy as np
from src.core.Terrain import Terrain
from src.rendering.Renderer import Renderer


class TestRenderer(unittest.TestCase):
    """Test suite for the Renderer class."""

    def setUp(self):
        """Create a test terrain and renderer before each test."""
        self.width = 5
        self.height = 5
        self.spacing = 1.0
        self.latitude = 0.0
        self.elevations = [
            [1.0, 2.0, 3.0, 4.0, 5.0],
            [2.0, 3.0, 4.0, 5.0, 6.0],
            [3.0, 4.0, 5.0, 6.0, 7.0],
            [4.0, 5.0, 6.0, 7.0, 8.0],
            [5.0, 6.0, 7.0, 8.0, 9.0],
        ]
        self.terrain = Terrain(
            self.width,
            self.height,
            self.spacing,
            self.latitude,
            self.elevations,
        )
        self.renderer = Renderer()

    def test_set_terrain_builds_mesh(self):
        """Test that set_terrain builds a mesh."""
        self.renderer.set_terrain(self.terrain)
        self.assertIsNotNone(self.renderer.mesh)
        self.assertIsNotNone(self.renderer.base_mesh)

    def test_build_mesh_creates_correct_number_of_points(self):
        """Test that the mesh has the correct number of points (width * height)."""
        self.renderer.set_terrain(self.terrain)
        expected_points = self.width * self.height
        self.assertEqual(self.renderer.mesh.n_points, expected_points)

    def test_build_mesh_creates_correct_number_of_cells(self):
        """Test that the mesh has the correct number of cells ((width-1) * (height-1))."""
        self.renderer.set_terrain(self.terrain)
        expected_cells = (self.width - 1) * (self.height - 1)
        self.assertEqual(self.renderer.mesh.n_cells, expected_cells)

    def test_build_mesh_with_terrain_spacing(self):
        """Test that the mesh points are correctly scaled by spacing."""
        # Create terrain with different spacing
        terrain_spacing = Terrain(3, 3, 2.0, 0.0, [
            [1.0, 1.0, 1.0],
            [1.0, 1.0, 1.0],
            [1.0, 1.0, 1.0],
        ])
        self.renderer.set_terrain(terrain_spacing)
        # Points should be at x=0,2,4 and y=0,2,4
        points = self.renderer.mesh.points
        # Check that x coordinates are multiples of spacing
        x_coords = points[:, 0]
        unique_x = np.unique(x_coords)
        self.assertIn(0.0, unique_x)
        self.assertIn(2.0, unique_x)
        self.assertIn(4.0, unique_x)

    def test_build_base_creates_base_mesh(self):
        """Test that the base mesh is created when set_terrain is called."""
        self.renderer.set_terrain(self.terrain)
        self.assertIsNotNone(self.renderer.base_mesh)

    def test_build_base_extrudes_downward(self):
        """Test that the base block extends below the terrain."""
        self.renderer.set_terrain(self.terrain)
        base_points = self.renderer.base_mesh.points
        # Some points should have lower z-values than the minimum elevation
        min_elevation = min([val for row in self.elevations for val in row])
        z_coords = base_points[:, 2]
        self.assertTrue(np.min(z_coords) < min_elevation)

    def test_compute_face_colours_returns_correct_shape(self):
        """Test that face colours array has the correct shape."""
        self.renderer.set_terrain(self.terrain)
        colours = self.renderer._compute_face_colours()
        expected_cells = (self.width - 1) * (self.height - 1)
        self.assertEqual(colours.shape, (expected_cells, 3))

    def test_compute_face_colours_values_in_range(self):
        """Test that face colour values are in the range [0, 1]."""
        self.renderer.set_terrain(self.terrain)
        colours = self.renderer._compute_face_colours()
        self.assertTrue(np.all(colours >= 0.0))
        self.assertTrue(np.all(colours <= 1.0))

    def test_compute_face_colours_reflects_soil_data(self):
        """Test that face colours reflect soil composition."""
        # Change soil data for a specific cell
        self.terrain.set_soil_texture(0, 0, 100.0, 0.0, 0.0)  # Pure sand
        self.renderer.set_terrain(self.terrain)
        colours = self.renderer._compute_face_colours()
        # The first cell should be red (sand=1.0)
        self.assertAlmostEqual(colours[0][0], 1.0)  # Red channel
        self.assertAlmostEqual(colours[0][1], 0.0)  # Green channel
        self.assertAlmostEqual(colours[0][2], 0.0)  # Blue channel

    def test_update_colours_updates_mesh_data(self):
        """Test that update_colours updates the mesh's cell_data."""
        self.renderer.set_terrain(self.terrain)
        self.assertIn('RGB', self.renderer.mesh.cell_data)

        # Change soil and update
        self.terrain.set_soil_texture(0, 0, 100.0, 0.0, 0.0)
        self.renderer.update_colours()
        # Should still have RGB data
        self.assertIn('RGB', self.renderer.mesh.cell_data)

    def test_update_colours_preserves_other_cell_data(self):
        """Test that update_colours doesn't remove other cell data."""
        self.renderer.set_terrain(self.terrain)
        # Add some dummy data
        self.renderer.mesh.cell_data['dummy'] = np.zeros(self.renderer.mesh.n_cells)
        self.renderer.update_colours()
        self.assertIn('dummy', self.renderer.mesh.cell_data)

    def test_update_elevations_rebuilds_mesh(self):
        """Test that update_elevations rebuilds the mesh."""
        self.renderer.set_terrain(self.terrain)
        old_mesh = self.renderer.mesh
        old_base_mesh = self.renderer.base_mesh

        # Change elevations
        self.terrain.set_elevation(0, 0, 99.0)
        self.renderer.update_elevations()

        # New mesh should be different
        self.assertIsNotNone(self.renderer.mesh)
        self.assertIsNotNone(self.renderer.base_mesh)
        self.assertNotEqual(id(old_mesh), id(self.renderer.mesh))

    def test_update_elevations_removes_old_actor(self):
        """Test that update_elevations removes the old actor."""
        self.renderer.set_terrain(self.terrain)
        old_actor = self.renderer.actor
        old_base_actor = self.renderer.base_actor

        self.renderer.update_elevations()
        self.assertIsNotNone(self.renderer.actor)
        self.assertIsNotNone(self.renderer.base_actor)
        # Actors should be replaced (not necessarily different objects,
        # but the method should not crash)

    def test_clear_terrain_removes_terrain_data(self):
        """Test that clear_terrain resets the renderer state."""
        self.renderer.set_terrain(self.terrain)
        self.renderer.clear_terrain()

        self.assertIsNone(self.renderer.terrain)
        self.assertIsNone(self.renderer.mesh)
        self.assertIsNone(self.renderer.base_mesh)
        self.assertIsNone(self.renderer.actor)
        self.assertIsNone(self.renderer.base_actor)

    # --- Bed-of-nails depth visualization tests ---
    # Covers _build_nails, compute_depth_range, set_depth_visible,
    # set_depth_exaggeration and the "depth" colour mode - the soil-depth
    # visualization required alongside the soil-type colour texture.

    def test_build_nails_creates_nails_mesh(self):
        """set_terrain builds a nails_mesh carrying a per-pin depth scalar."""
        self.renderer.set_terrain(self.terrain)
        self.assertIsNotNone(self.renderer.nails_mesh)
        self.assertIn("depth", self.renderer.nails_mesh.point_data)

    def test_build_nails_samples_within_terrain_bounds(self):
        """Every sampled pin should land inside the terrain footprint."""
        self.renderer.set_terrain(self.terrain)
        pts = self.renderer.nails_mesh.points
        max_x = (self.width - 1) * self.spacing
        max_y = (self.height - 1) * self.spacing
        self.assertTrue(np.all(pts[:, 0] >= 0.0) and np.all(pts[:, 0] <= max_x))
        self.assertTrue(np.all(pts[:, 1] >= 0.0) and np.all(pts[:, 1] <= max_y))

    def test_compute_depth_range_matches_terrain_depth(self):
        """depth_min/depth_max should bracket the terrain's actual soil depth."""
        self.renderer.set_terrain(self.terrain)
        depth = np.asarray(self.terrain.depth)
        self.assertAlmostEqual(self.renderer.depth_min, float(depth.min()), places=4)
        self.assertAlmostEqual(self.renderer.depth_max, float(depth.max()), places=4)

    def test_compute_depth_range_handles_uniform_depth(self):
        """A terrain with identical depth everywhere must still produce a
        non-zero-width range, so the colour ramp doesn't divide by zero."""
        flat = Terrain(3, 3, 1.0, 0.0, [[5.0] * 3 for _ in range(3)])
        self.renderer.set_terrain(flat)
        self.assertGreater(self.renderer.depth_max, self.renderer.depth_min)

    def test_set_depth_visible_true_shows_nails_actor(self):
        """Turning depth view on adds a nails_actor to the plot."""
        self.renderer.set_terrain(self.terrain)
        self.renderer.set_depth_visible(True)
        self.assertTrue(self.renderer.show_depth)
        self.assertIsNotNone(self.renderer.nails_actor)

    def test_set_depth_visible_false_hides_nails_actor(self):
        """Turning depth view off removes the nails_actor from the plot."""
        self.renderer.set_terrain(self.terrain)
        self.renderer.set_depth_visible(False)
        self.assertFalse(self.renderer.show_depth)
        self.assertIsNone(self.renderer.nails_actor)

    def test_set_depth_exaggeration_updates_value(self):
        """set_depth_exaggeration stores the requested fraction of relief."""
        self.renderer.set_terrain(self.terrain)
        self.renderer.set_depth_exaggeration(0.5)
        self.assertAlmostEqual(self.renderer.depth_exaggeration, 0.5, places=4)

    def test_set_depth_exaggeration_clamps_to_minimum(self):
        """A zero or negative exaggeration is clamped rather than allowed
        to collapse the pins to nothing / invert them."""
        self.renderer.set_terrain(self.terrain)
        self.renderer.set_depth_exaggeration(-1.0)
        self.assertGreaterEqual(self.renderer.depth_exaggeration, 0.01)

    def test_set_depth_exaggeration_rebuilds_nails_mesh(self):
        """Changing exaggeration rebuilds the nails mesh (new pin heights),
        not just a stored number nothing else reacts to."""
        self.renderer.set_terrain(self.terrain)
        old_nails_mesh = self.renderer.nails_mesh
        self.renderer.set_depth_exaggeration(0.8)
        self.assertIsNotNone(self.renderer.nails_mesh)
        self.assertNotEqual(id(old_nails_mesh), id(self.renderer.nails_mesh))

    def test_set_colour_mode_depth_returns_valid_colours(self):
        """The 'depth' colour mode returns an in-range RGB ramp, same
        shape as the 'soil' mode."""
        self.renderer.set_terrain(self.terrain)
        self.renderer.set_colour_mode("depth")
        colours = self.renderer._compute_face_colours()
        expected_cells = (self.width - 1) * (self.height - 1)
        self.assertEqual(colours.shape, (expected_cells, 3))
        self.assertTrue(np.all(colours >= 0.0) and np.all(colours <= 1.0))

    def test_set_colour_mode_invalid_raises(self):
        """An unrecognised colour mode name is rejected rather than
        silently ignored."""
        with self.assertRaises(ValueError):
            self.renderer.set_colour_mode("rainbow")

    def test_interactor_property(self):
        """Test that the interactor property returns the plot's interactor."""
        self.assertIsNotNone(self.renderer.interactor)

    def test_terrain_none_handling(self):
        """Test that methods handle None terrain gracefully."""
        # _build_mesh with None
        self.renderer._build_mesh()  # Should not crash
        self.assertIsNone(self.renderer.mesh)

        # _update_colours with None
        self.renderer._update_colours()  # Should not crash

        # _compute_face_colours with None
        colours = self.renderer._compute_face_colours()
        self.assertEqual(colours.shape, (0, 3))


if __name__ == '__main__':
    unittest.main()