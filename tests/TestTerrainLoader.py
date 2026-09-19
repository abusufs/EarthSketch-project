"""
Unit tests for TerrainLoader.py - File loading functionality
Run with: python -m unittest tests.TestTerrainLoader -v

Updated for:
- gradient/elevation-aware default soil init (the "valid file" fixture now
  uses flat elevations so its default-soil assertions stay deterministic)
- the BAND: elevation/sand/silt/clay/depth save/load format (soil data I/O
  fix), which the previous version of this file didn't cover at all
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
import numpy as np
from pathlib import Path
from src.core.Terrain import Terrain
from src.core.TerrainLoader import TerrainLoader, TerrainLoadError
from src.core.TerrainSaver import TerrainSaver


class TestTerrainLoader(unittest.TestCase):
    """Test suite for the TerrainLoader class."""

    def setUp(self):
        """Create a temporary directory and valid test file before each test."""
        self.temp_dir = tempfile.mkdtemp()
        self.valid_file = Path(self.temp_dir) / "valid.elv"

        # Flat 3x3 elevations: with the gradient-aware default soil init,
        # a sloped grid no longer produces the flat 50/30/20/1.0 defaults,
        # so this fixture stays flat to keep the "default soil" assertions
        # below deterministic. Loader/header parsing itself doesn't care
        # about slope either way.
        with open(self.valid_file, 'w') as f:
            f.write("3 3 1.0 0.0\n")
            f.write("5.0 5.0 5.0\n")
            f.write("5.0 5.0 5.0\n")
            f.write("5.0 5.0 5.0\n")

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
            [5.0, 5.0, 5.0],
            [5.0, 5.0, 5.0],
            [5.0, 5.0, 5.0],
        ]
        # The fast (vectorized) parse path returns a numpy array rather
        # than a nested list - np.asarray() on both sides keeps this
        # comparison correct either way.
        np.testing.assert_array_equal(
            np.asarray(terrain.elevations), np.asarray(expected_elevations)
        )

        # Verify default soil data - flat terrain, so gradient-aware init
        # reduces to its base constants (sand=50/silt=30/clay=20, depth=0.6m).
        self.assertAlmostEqual(terrain.sand[0][0], 50.0, places=5)
        self.assertAlmostEqual(terrain.silt[0][0], 30.0, places=5)
        self.assertAlmostEqual(terrain.clay[0][0], 20.0, places=5)
        self.assertAlmostEqual(terrain.depth[0][0], 0.6, places=5)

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

    # --- BAND-format (soil data I/O) tests ---
    # These cover the fixed save/load round trip: TerrainSaver writes
    # "BAND: <name>" sections and TerrainLoader now parses them back,
    # instead of the earlier mismatch where the saved format couldn't be
    # read back in at all.

    def test_round_trip_save_then_load_preserves_soil(self):
        """Saving a terrain with painted soil, then loading it back, must
        reproduce the painted soil - not fall back to fresh gradient-aware
        defaults."""
        original = Terrain(3, 3, 1.0, 0.0, [[5.0] * 3 for _ in range(3)])
        original.set_soil_texture(1, 1, 70.0, 20.0, 10.0)
        original.set_soil_depth(1, 1, 2.5)

        save_path = Path(self.temp_dir) / "roundtrip.elv"
        TerrainSaver.save_all(original, save_path)

        loaded = TerrainLoader.load(save_path)
        self.assertEqual(loaded.width, 3)
        self.assertEqual(loaded.height, 3)
        sand, silt, clay, depth = loaded.get_all_soil_data(1, 1)
        self.assertAlmostEqual(sand, 70.0, places=1)
        self.assertAlmostEqual(silt, 20.0, places=1)
        self.assertAlmostEqual(clay, 10.0, places=1)
        self.assertAlmostEqual(depth, 2.5, places=2)

    def test_load_band_file_missing_elevation_band(self):
        """A BAND-structured file with no 'BAND: elevation' section must
        be rejected clearly rather than loading a blank terrain."""
        band_file = Path(self.temp_dir) / "no_elevation.elv"
        with open(band_file, 'w') as f:
            f.write("2 2 1.0 0.0\n")
            f.write("BAND: sand\n")
            f.write("50.000 50.000 50.000 50.000\n")

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(band_file)
        self.assertIn("elevation", str(context.exception))

    def test_load_band_file_partial_soil_bands(self):
        """Supplying only some of sand/silt/clay (not all three, not none)
        must be rejected - partial soil-texture data is ambiguous."""
        band_file = Path(self.temp_dir) / "partial_soil.elv"
        with open(band_file, 'w') as f:
            f.write("2 2 1.0 0.0\n")
            f.write("BAND: elevation\n")
            f.write("1.000 1.000 1.000 1.000\n")
            f.write("BAND: sand\n")
            f.write("50.000 50.000 50.000 50.000\n")

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(band_file)
        self.assertIn("sand", str(context.exception).lower())

    def test_load_band_file_unknown_band_type(self):
        """An unrecognized BAND name should be rejected by name, not
        silently ignored."""
        band_file = Path(self.temp_dir) / "unknown_band.elv"
        with open(band_file, 'w') as f:
            f.write("2 2 1.0 0.0\n")
            f.write("BAND: elevation\n")
            f.write("1.000 1.000 1.000 1.000\n")
            f.write("BAND: moisture\n")
            f.write("0.100 0.100 0.100 0.100\n")

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(band_file)
        self.assertIn("Unknown BAND", str(context.exception))

    def test_load_band_file_duplicate_band(self):
        """Two sections for the same band name should be rejected rather
        than silently overwriting the first one."""
        band_file = Path(self.temp_dir) / "duplicate_band.elv"
        with open(band_file, 'w') as f:
            f.write("2 2 1.0 0.0\n")
            f.write("BAND: elevation\n")
            f.write("1.000 1.000 1.000 1.000\n")
            f.write("BAND: elevation\n")
            f.write("2.000 2.000 2.000 2.000\n")

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(band_file)
        self.assertIn("Duplicate BAND", str(context.exception))

    def test_load_band_file_invalid_soil_data_rejected(self):
        """Soil bands that don't pass Terrain.validate_soil_data (e.g. a
        sand/silt/clay row that doesn't sum to 100) must be rejected at
        load time rather than silently accepted."""
        band_file = Path(self.temp_dir) / "invalid_soil.elv"
        with open(band_file, 'w') as f:
            f.write("2 2 1.0 0.0\n")
            f.write("BAND: elevation\n")
            f.write("1.000 1.000 1.000 1.000\n")
            f.write("BAND: sand\n")
            f.write("40.000 40.000 40.000 40.000\n")
            f.write("BAND: silt\n")
            f.write("40.000 40.000 40.000 40.000\n")
            f.write("BAND: clay\n")
            f.write("40.000 40.000 40.000 40.000\n")  # 40+40+40 = 120, invalid

        with self.assertRaises(TerrainLoadError) as context:
            TerrainLoader.load(band_file)
        self.assertIn("validation", str(context.exception))

    def test_load_band_file_non_square_non_power_of_two(self):
        """BAND-format files aren't assumed to be square or a power-of-two
        in size, per the final requirement."""
        band_file = Path(self.temp_dir) / "odd_size.elv"
        width, height = 5, 3
        with open(band_file, 'w') as f:
            f.write(f"{width} {height} 1.0 0.0\n")
            f.write("BAND: elevation\n")
            f.write(" ".join("1.000" for _ in range(width * height)) + "\n")

        terrain = TerrainLoader.load(band_file)
        self.assertEqual(terrain.width, width)
        self.assertEqual(terrain.height, height)


if __name__ == '__main__':
    unittest.main()
