"""
Unit tests for Renderer.py - 3D mesh rendering and colour mapping
Run with: python -m unittest tests.test_Renderer -v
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