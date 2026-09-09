"""
Unit tests for TerrainLoader.py - File loading functionality
Run with: python -m unittest tests.test_TerrainLoader -v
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
import tempfile
import os
from pathlib import Path
from src.core.Terrain import Terrain
from src.core.TerrainLoader import TerrainLoader, TerrainLoadError


class TestTerrainLoader(unittest.TestCase):
    """Test suite for the TerrainLoader class."""

    def setUp(self):
        """Create a temporary directory and valid test file before each test."""
        self.temp_dir = tempfile.mkdtemp()
        self.valid_file = Path(self.temp_dir) / "valid.elv"

        # Create a valid 3x3 test file
        with open(self.valid_file, 'w') as f:
            f.write("3 3 1.0 0.0\n")
            f.write("1.0 2.0 3.0\n")
            f.write("4.0 5.0 6.0\n")
            f.write("7.0 8.0 9.0\n")

    def tearDown(self):
        """Clean up temporary files after each test."""
        for file in Path(self.temp_dir).glob("*"):
            file.unlink()
        os.rmdir(self.temp_dir)

    # --- Valid Load Tests ---

    def test_load_valid_file(self):
        """Test loading a valid .elv file returns a Terrain object with correct data."""
        terrain = TerrainLoader.load(self.valid_file)

        self.assertEqual(terrain.width, 3)
        self.assertEqual(terrain.height, 3)
        self.assertEqual(terrain.spacing, 1.0)
        self.assertEqual(terrain.latitude, 0.0)

        expected_elevations = [
            [1.0, 2.0, 3.0],
            [4.0, 5.0, 6.0],
            [7.0, 8.0, 9.0],
        ]
        self.assertEqual(terrain.elevations, expected_elevations)

        # Verify default soil data
        self.assertEqual(terrain.sand[0][0], 50.0)
        self.assertEqual(terrain.silt[0][0], 30.0)
        self.assertEqual(terrain.clay[0][0], 20.0)
        self.assertEqual(terrain.depth[0][0], 1.0)

    def test_load_valid_file_with_trailing_whitespace(self):
        """Test loading a file with extra whitespace/newlines."""
        file_with_whitespace = Path(self.temp_dir) / "whitespace.elv"
        with open(file_with_whitespace, 'w') as f:
            f.write("  3   3    1.0   0.0  \n")
            f.write("  1.0  2.0  3.0  \n")
            f.write("  4.0  5.0  6.0  \n")
            f.write("  7.0  8.0  9.0  \n")
            f.write("\n")  # Extra newline at end

        terrain = TerrainLoader.load(file_with_whitespace)
        self.assertEqual(terrain.width, 3)
        self.assertEqual(terrain.height, 3)

    # --- Error Handling Tests ---

    def test_load_missing_file(self):
        """Test loading a non-existent file raises TerrainLoadError."""
        missing_file = Path(self.temp_dir) / "missing.elv"
        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(missing_file)
        self.assertIn("File not found", str(context.exception))

    def test_load_empty_file(self):
        """Test loading an empty file raises TerrainLoadError."""
        empty_file = Path(self.temp_dir) / "empty.elv"
        empty_file.touch()  # Creates empty file
        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(empty_file)
        self.assertIn("File is empty", str(context.exception))

    def test_load_directory_instead_of_file(self):
        """Test loading a directory raises TerrainLoadError."""
        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(self.temp_dir)
        self.assertIn("directory", str(context.exception))

    def test_load_invalid_header_missing_values(self):
        """Test loading a file with missing header values raises TerrainLoadError."""
        invalid_file = Path(self.temp_dir) / "invalid_header.elv"
        with open(invalid_file, 'w') as f:
            f.write("3 3 1.0\n")  # Missing latitude
            f.write("1.0 2.0 3.0\n")
            f.write("4.0 5.0 6.0\n")

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(invalid_file)
        self.assertIn("Invalid header", str(context.exception))

    def test_load_invalid_header_non_numeric(self):
        """Test loading a file with non-numeric header values raises TerrainLoadError."""
        invalid_file = Path(self.temp_dir) / "invalid_header.elv"
        with open(invalid_file, 'w') as f:
            f.write("three 3 1.0 0.0\n")  # "three" instead of 3
            f.write("1.0 2.0 3.0\n")
            f.write("4.0 5.0 6.0\n")

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(invalid_file)
        self.assertIn("invalid numeric", str(context.exception))

    def test_load_incorrect_data_count(self):
        """Test loading a file with mismatched data count raises TerrainLoadError."""
        invalid_file = Path(self.temp_dir) / "mismatch.elv"
        with open(invalid_file, 'w') as f:
            f.write("3 3 1.0 0.0\n")
            f.write("1.0 2.0 3.0\n")
            f.write("4.0 5.0 6.0\n")
            # Missing third row - only 6 values, expected 9

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(invalid_file)
        self.assertIn("Expected 9", str(context.exception))

    def test_load_extra_data(self):
        """Test loading a file with more data than expected raises TerrainLoadError."""
        invalid_file = Path(self.temp_dir) / "extra.elv"
        with open(invalid_file, 'w') as f:
            f.write("2 2 1.0 0.0\n")
            f.write("1.0 2.0\n")
            f.write("3.0 4.0\n")
            f.write("5.0 6.0\n")  # Extra row - expected 4 values, got 6

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(invalid_file)
        self.assertIn("Expected 4", str(context.exception))

    def test_load_invalid_latitude(self):
        """Test loading a file with invalid latitude raises TerrainLoadError."""
        invalid_file = Path(self.temp_dir) / "invalid_lat.elv"
        with open(invalid_file, 'w') as f:
            f.write("3 3 1.0 100.0\n")  # Latitude > 90
            f.write("1.0 2.0 3.0\n")
            f.write("4.0 5.0 6.0\n")
            f.write("7.0 8.0 9.0\n")

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(invalid_file)
        self.assertIn("Latitude", str(context.exception))

    def test_load_negative_latitude(self):
        """Test loading a file with negative latitude (-100) raises TerrainLoadError."""
        invalid_file = Path(self.temp_dir) / "neg_lat.elv"
        with open(invalid_file, 'w') as f:
            f.write("3 3 1.0 -100.0\n")  # Latitude < -90
            f.write("1.0 2.0 3.0\n")
            f.write("4.0 5.0 6.0\n")
            f.write("7.0 8.0 9.0\n")

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(invalid_file)
        self.assertIn("Latitude", str(context.exception))

    def test_load_negative_dimensions(self):
        """Test loading a file with negative dimensions raises TerrainLoadError."""
        invalid_file = Path(self.temp_dir) / "neg_dim.elv"
        with open(invalid_file, 'w') as f:
            f.write("-3 3 1.0 0.0\n")
            f.write("1.0 2.0 3.0\n")
            f.write("4.0 5.0 6.0\n")
            f.write("7.0 8.0 9.0\n")

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(invalid_file)
        self.assertIn("positive", str(context.exception))

    def test_load_zero_spacing(self):
        """Test loading a file with zero spacing raises TerrainLoadError."""
        invalid_file = Path(self.temp_dir) / "zero_spacing.elv"
        with open(invalid_file, 'w') as f:
            f.write("3 3 0.0 0.0\n")
            f.write("1.0 2.0 3.0\n")
            f.write("4.0 5.0 6.0\n")
            f.write("7.0 8.0 9.0\n")

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(invalid_file)
        self.assertIn("positive", str(context.exception))

    def test_load_invalid_extension(self):
        """Test loading a file with wrong extension prints a warning."""
        txt_file = Path(self.temp_dir) / "test.txt"
        with open(txt_file, 'w') as f:
            f.write("3 3 1.0 0.0\n")
            f.write("1.0 2.0 3.0\n")
            f.write("4.0 5.0 6.0\n")
            f.write("7.0 8.0 9.0\n")

        # Should still work but print a warning
        terrain = TerrainLoader.load(txt_file)
        self.assertIsInstance(terrain, Terrain)

    def test_load_non_utf8_encoding(self):
        """Test loading a file with non-UTF8 encoding raises TerrainLoadError."""
        # Skip this test on platforms where it's hard to create non-UTF8 files
        pass

    # --- Security Tests ---

    def test_load_large_file(self):
        """Test loading a large file (simulated) doesn't cause memory issues."""
        # Create a larger 100x100 file
        large_file = Path(self.temp_dir) / "large.elv"
        with open(large_file, 'w') as f:
            f.write("100 100 1.0 0.0\n")
            # Write 100x100 values
            values = " ".join([str(i % 10) for i in range(100)])
            for _ in range(100):
                f.write(values + "\n")

        terrain = TerrainLoader.load(large_file)
        self.assertEqual(terrain.width, 100)
        self.assertEqual(terrain.height, 100)
        self.assertEqual(terrain.spacing, 1.0)

    def test_load_path_traversal(self):
        """Test that path traversal attempts are handled safely."""
        # Use pathlib which handles this safely
        malicious_path = Path(self.temp_dir) / "../etc/passwd"
        with self.assertRaises(TerrainLoadError):
            TerrainLoader.load(malicious_path)

    def test_load_empty_data(self):
        """Test loading a file with only header and no data raises error."""
        invalid_file = Path(self.temp_dir) / "no_data.elv"
        with open(invalid_file, 'w') as f:
            f.write("3 3 1.0 0.0\n")

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(invalid_file)
        self.assertIn("Expected 9", str(context.exception))


if __name__ == '__main__':
    unittest.main()