"""
Unit tests for Terrain.py - Core terrain data model
Run with: python -m unittest tests.test_Terrain -v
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


class TestTerrain(unittest.TestCase):
    """Test suite for the Terrain class."""

    def setUp(self):
        """Create a test terrain before each test."""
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

    # --- Initialization Tests ---

    def test_terrain_initialization_valid(self):
        """Test that a valid Terrain object is created correctly."""
        self.assertEqual(self.terrain.width, self.width)
        self.assertEqual(self.terrain.height, self.height)
        self.assertEqual(self.terrain.spacing, self.spacing)
        self.assertEqual(self.terrain.latitude, self.latitude)
        self.assertEqual(self.terrain.elevations, self.elevations)

    def test_terrain_initialization_default_soil(self):
        """Test that default soil values are set correctly."""
        # Check a few cells for default values
        self.assertEqual(self.terrain.sand[0][0], 50.0)
        self.assertEqual(self.terrain.silt[0][0], 30.0)
        self.assertEqual(self.terrain.clay[0][0], 20.0)
        self.assertEqual(self.terrain.depth[0][0], 1.0)
        self.assertEqual(self.terrain.sand[2][3], 50.0)
        self.assertEqual(self.terrain.depth[4][4], 1.0)

    def test_terrain_initialization_invalid_width(self):
        """Test that negative width raises ValueError."""
        with self.assertRaises(ValueError) as context:
            Terrain(-5, 5, 1.0, 0.0, self.elevations)
        self.assertIn("Width", str(context.exception))

    def test_terrain_initialization_invalid_height(self):
        """Test that negative height raises ValueError."""
        with self.assertRaises(ValueError) as context:
            Terrain(5, -5, 1.0, 0.0, self.elevations)
        self.assertIn("Height", str(context.exception))

    def test_terrain_initialization_zero_spacing(self):
        """Test that zero spacing raises ValueError."""
        with self.assertRaises(ValueError) as context:
            Terrain(5, 5, 0.0, 0.0, self.elevations)
        self.assertIn("spacing", str(context.exception))

    def test_terrain_initialization_mismatched_rows(self):
        """Test that mismatched elevation rows raises ValueError."""
        bad_elevations = [
            [1.0, 2.0, 3.0, 4.0, 5.0],
            [2.0, 3.0, 4.0, 5.0, 6.0],
            # Missing rows
        ]
        with self.assertRaises(ValueError) as context:
            Terrain(5, 5, 1.0, 0.0, bad_elevations)
        self.assertIn("rows", str(context.exception))

    def test_terrain_initialization_mismatched_columns(self):
        """Test that mismatched elevation columns raises ValueError."""
        bad_elevations = [
            [1.0, 2.0, 3.0, 4.0, 5.0],
            [2.0, 3.0, 4.0, 5.0, 6.0],
            [3.0, 4.0, 5.0, 6.0, 7.0],
            [4.0, 5.0, 6.0, 7.0, 8.0],
            [5.0, 6.0, 7.0, 8.0],  # Only 4 columns
        ]
        with self.assertRaises(ValueError) as context:
            Terrain(5, 5, 1.0, 0.0, bad_elevations)
        self.assertIn("columns", str(context.exception))

    def test_terrain_initialization_non_numeric_elevation(self):
        """Test that non-numeric elevation values raise TypeError."""
        bad_elevations = [
            [1.0, 2.0, 3.0, 4.0, 5.0],
            [2.0, 3.0, "four", 5.0, 6.0],  # String instead of number
            [3.0, 4.0, 5.0, 6.0, 7.0],
            [4.0, 5.0, 6.0, 7.0, 8.0],
            [5.0, 6.0, 7.0, 8.0, 9.0],
        ]
        with self.assertRaises(TypeError) as context:
            Terrain(5, 5, 1.0, 0.0, bad_elevations)
        self.assertIn("numeric", str(context.exception))

    # --- Getter Tests ---

    def test_get_elevation_valid(self):
        """Test getElevation returns correct value for valid coordinates."""
        self.assertEqual(self.terrain.getElevation(0, 0), 1.0)
        self.assertEqual(self.terrain.getElevation(2, 3), 6.0)
        self.assertEqual(self.terrain.getElevation(4, 4), 9.0)

    def test_get_elevation_invalid_row(self):
        """Test getElevation raises IndexError for invalid row."""
        with self.assertRaises(IndexError) as context:
            self.terrain.getElevation(10, 0)
        self.assertIn("Row 10 out of bounds", str(context.exception))

    def test_get_elevation_invalid_col(self):
        """Test getElevation raises IndexError for invalid column."""
        with self.assertRaises(IndexError) as context:
            self.terrain.getElevation(0, 10)
        self.assertIn("Column 10 out of bounds", str(context.exception))

    def test_get_dimensions(self):
        """Test getDimensions returns correct (width, height)."""
        width, height = self.terrain.getDimensions()
        self.assertEqual(width, self.width)
        self.assertEqual(height, self.height)

    def test_get_spacing(self):
        """Test getSpacing returns correct value."""
        self.assertEqual(self.terrain.getSpacing(), self.spacing)

    def test_get_latitude(self):
        """Test getLatitude returns correct value."""
        self.assertEqual(self.terrain.getLatitude(), self.latitude)

    def test_get_elevations(self):
        """Test getElevations returns the full elevation grid."""
        self.assertEqual(self.terrain.getElevations(), self.elevations)

    def test_get_soil_texture_valid(self):
        """Test get_soil_texture returns correct values for valid coordinates."""
        sand, silt, clay = self.terrain.get_soil_texture(0, 0)
        self.assertEqual(sand, 50.0)
        self.assertEqual(silt, 30.0)
        self.assertEqual(clay, 20.0)

    def test_get_soil_texture_invalid(self):
        """Test get_soil_texture raises IndexError for invalid coordinates."""
        with self.assertRaises(IndexError):
            self.terrain.get_soil_texture(10, 0)

    def test_get_soil_depth_valid(self):
        """Test get_soil_depth returns correct value for valid coordinates."""
        self.assertEqual(self.terrain.get_soil_depth(0, 0), 1.0)

    def test_get_soil_depth_invalid(self):
        """Test get_soil_depth raises IndexError for invalid coordinates."""
        with self.assertRaises(IndexError):
            self.terrain.get_soil_depth(10, 0)

    def test_get_all_soil_data_valid(self):
        """Test get_all_soil_data returns all four soil properties."""
        sand, silt, clay, depth = self.terrain.get_all_soil_data(0, 0)
        self.assertEqual(sand, 50.0)
        self.assertEqual(silt, 30.0)
        self.assertEqual(clay, 20.0)
        self.assertEqual(depth, 1.0)

    def test_get_all_soil_data_invalid(self):
        """Test get_all_soil_data raises IndexError for invalid coordinates."""
        with self.assertRaises(IndexError):
            self.terrain.get_all_soil_data(10, 0)

    # --- Setter Tests ---

    def test_set_elevation_valid(self):
        """Test set_elevation updates elevation correctly."""
        self.terrain.set_elevation(0, 0, 99.0)
        self.assertEqual(self.terrain.elevations[0][0], 99.0)

    def test_set_elevation_invalid_row(self):
        """Test set_elevation raises IndexError for invalid row."""
        with self.assertRaises(IndexError):
            self.terrain.set_elevation(10, 0, 99.0)

    def test_set_elevation_invalid_col(self):
        """Test set_elevation raises IndexError for invalid column."""
        with self.assertRaises(IndexError):
            self.terrain.set_elevation(0, 10, 99.0)

    def test_set_elevation_non_numeric(self):
        """Test set_elevation raises TypeError for non-numeric value."""
        with self.assertRaises(TypeError):
            self.terrain.set_elevation(0, 0, "not a number")

    def test_set_soil_texture_valid(self):
        """Test set_soil_texture updates soil values correctly."""
        self.terrain.set_soil_texture(0, 0, 60.0, 20.0, 20.0)
        sand, silt, clay = self.terrain.get_soil_texture(0, 0)
        self.assertAlmostEqual(sand, 60.0, places=1)
        self.assertAlmostEqual(silt, 20.0, places=1)
        self.assertAlmostEqual(clay, 20.0, places=1)
        self.assertTrue(self.terrain.is_soil_modified)

    def test_set_soil_texture_sums_to_100(self):
        """Test set_soil_texture normalizes values to sum to 100."""
        self.terrain.set_soil_texture(0, 0, 50.0, 30.0, 20.0)
        sand, silt, clay = self.terrain.get_soil_texture(0, 0)
        total = sand + silt + clay
        self.assertAlmostEqual(total, 100.0, places=1)

    def test_set_soil_texture_invalid_sum(self):
        """Test set_soil_texture raises ValueError if sum != 100."""
        with self.assertRaises(ValueError) as context:
            self.terrain.set_soil_texture(0, 0, 50.0, 50.0, 50.0)
        self.assertIn("sum to 100", str(context.exception))

    def test_set_soil_texture_clamps_values(self):
        """Test set_soil_texture clamps values to valid range."""
        self.terrain.set_soil_texture(0, 0, 150.0, -10.0, -40.0)
        sand, silt, clay = self.terrain.get_soil_texture(0, 0)
        # Should be normalized after clamping
        self.assertTrue(0 <= sand <= 100)
        self.assertTrue(0 <= silt <= 100)
        self.assertTrue(0 <= clay <= 100)
        self.assertAlmostEqual(sand + silt + clay, 100.0, places=1)

    def test_set_soil_texture_invalid_row(self):
        """Test set_soil_texture raises IndexError for invalid row."""
        with self.assertRaises(IndexError):
            self.terrain.set_soil_texture(10, 0, 50.0, 30.0, 20.0)

    def test_set_soil_depth_valid(self):
        """Test set_soil_depth updates depth correctly."""
        self.terrain.set_soil_depth(0, 0, 2.5)
        self.assertEqual(self.terrain.get_soil_depth(0, 0), 2.5)
        self.assertTrue(self.terrain.is_soil_modified)

    def test_set_soil_depth_negative(self):
        """Test set_soil_depth raises ValueError for negative depth."""
        with self.assertRaises(ValueError) as context:
            self.terrain.set_soil_depth(0, 0, -1.0)
        self.assertIn("negative", str(context.exception))

    def test_set_soil_depth_invalid_row(self):
        """Test set_soil_depth raises IndexError for invalid row."""
        with self.assertRaises(IndexError):
            self.terrain.set_soil_depth(10, 0, 2.5)

    def test_set_all_soil_data_valid(self):
        """Test set_all_soil_data updates all soil properties."""
        self.terrain.set_all_soil_data(0, 0, 70.0, 20.0, 10.0, 3.0)
        sand, silt, clay, depth = self.terrain.get_all_soil_data(0, 0)
        self.assertAlmostEqual(sand, 70.0, places=1)
        self.assertAlmostEqual(silt, 20.0, places=1)
        self.assertAlmostEqual(clay, 10.0, places=1)
        self.assertEqual(depth, 3.0)

    # --- Bulk Operation Tests ---

    def test_get_elevation_grid_numpy(self):
        """Test get_elevation_grid_numpy returns numpy array."""
        grid = self.terrain.get_elevation_grid_numpy()
        self.assertIsInstance(grid, np.ndarray)
        self.assertEqual(grid.shape, (self.height, self.width))
        self.assertEqual(grid[0][0], 1.0)
        self.assertEqual(grid[4][4], 9.0)

    def test_get_soil_grids_numpy(self):
        """Test get_soil_grids_numpy returns four numpy arrays."""
        sand, silt, clay, depth = self.terrain.get_soil_grids_numpy()
        self.assertIsInstance(sand, np.ndarray)
        self.assertIsInstance(silt, np.ndarray)
        self.assertIsInstance(clay, np.ndarray)
        self.assertIsInstance(depth, np.ndarray)
        self.assertEqual(sand.shape, (self.height, self.width))
        self.assertEqual(silt.shape, (self.height, self.width))
        self.assertEqual(clay.shape, (self.height, self.width))
        self.assertEqual(depth.shape, (self.height, self.width))

    # --- Soil Classification Tests ---

    def test_get_soil_classification_sand(self):
        """Test soil classification identifies sand correctly."""
        self.terrain.set_soil_texture(0, 0, 85.0, 10.0, 5.0)
        self.assertEqual(self.terrain.get_soil_classification(0, 0), "Sand")

    def test_get_soil_classification_clay(self):
        """Test soil classification identifies clay correctly."""
        self.terrain.set_soil_texture(0, 0, 10.0, 20.0, 70.0)
        self.assertEqual(self.terrain.get_soil_classification(0, 0), "Clay")

    def test_get_soil_classification_loam(self):
        """Test soil classification identifies loam correctly."""
        self.terrain.set_soil_texture(0, 0, 40.0, 35.0, 25.0)
        self.assertEqual(self.terrain.get_soil_classification(0, 0), "Loam")

    # --- Validation Tests ---

    def test_validate_soil_data_valid(self):
        """Test validate_soil_data returns True for valid data."""
        self.assertTrue(self.terrain.validate_soil_data())

    def test_validate_soil_data_invalid_percentage(self):
        """Test validate_soil_data returns False for invalid percentages."""
        self.terrain.sand[0][0] = 150.0
        self.assertFalse(self.terrain.validate_soil_data())

    def test_validate_soil_data_invalid_sum(self):
        """Test validate_soil_data returns False for sum != 100."""
        self.terrain.sand[0][0] = 40.0
        self.terrain.silt[0][0] = 40.0
        self.terrain.clay[0][0] = 40.0
        self.assertFalse(self.terrain.validate_soil_data())

    def test_validate_soil_data_negative_depth(self):
        """Test validate_soil_data returns False for negative depth."""
        self.terrain.depth[0][0] = -1.0
        self.assertFalse(self.terrain.validate_soil_data())

    # --- Statistics Tests ---

    def test_get_elevation_stats(self):
        """Test get_elevation_stats returns correct statistics."""
        stats = self.terrain.get_elevation_stats()
        self.assertEqual(stats['min'], 1.0)
        self.assertEqual(stats['max'], 9.0)
        self.assertAlmostEqual(stats['mean'], 5.0, places=1)
        self.assertEqual(stats['count'], 25)

    def test_get_soil_stats(self):
        """Test get_soil_stats returns correct statistics."""
        stats = self.terrain.get_soil_stats()
        self.assertEqual(stats['sand']['min'], 50.0)
        self.assertEqual(stats['sand']['max'], 50.0)
        self.assertEqual(stats['silt']['min'], 30.0)
        self.assertEqual(stats['silt']['max'], 30.0)
        self.assertEqual(stats['clay']['min'], 20.0)
        self.assertEqual(stats['clay']['max'], 20.0)
        self.assertEqual(stats['depth']['min'], 1.0)
        self.assertEqual(stats['depth']['max'], 1.0)

    # --- Output Tests ---

    def test_print_summary_runs(self):
        """Test print_summary runs without errors."""
        # Just verify it runs (no assertion needed)
        self.terrain.print_summary()

    def test_to_elv_format(self):
        """Test to_elv_format returns correct list of strings."""
        result = self.terrain.to_elv_format()
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 6)  # Header + 5 bands


if __name__ == '__main__':
    unittest.main()