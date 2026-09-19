import unittest
from unittest.mock import MagicMock
import sys
from pathlib import Path

project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.ui.StatisticsPanel import StatisticsPanel


class TestStatisticsPanel(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Create one QApplication for all tests."""
        cls.app = QApplication.instance()
        if cls.app is None:
            cls.app = QApplication([])

    def setUp(self):
        """Create a fresh StatisticsPanel before each test."""
        self.panel = StatisticsPanel()

        self.terrain = MagicMock()

        self.terrain.width = 10
        self.terrain.height = 20
        self.terrain.spacing = 2.5
        self.terrain.latitude = -33.92
        self.terrain.is_soil_modified = False

        self.terrain.get_elevation_stats.return_value = {
            "min": 100.0,
            "max": 250.0,
            "mean": 175.0,
            "count": 200
        }

        self.terrain.get_soil_stats.return_value = {
            "sand": {
                "min": 40.0,
                "max": 60.0,
                "mean": 50.0
            },
            "silt": {
                "min": 20.0,
                "max": 40.0,
                "mean": 30.0
            },
            "clay": {
                "min": 10.0,
                "max": 30.0,
                "mean": 20.0
            },
            "depth": {
                "min": 0.50,
                "max": 2.00,
                "mean": 1.25
            }
        }

    def test_panel_starts_hidden(self):
        """Panel should initially be hidden."""
        self.assertTrue(self.panel.isHidden())

    def test_update_stats_with_none_hides_panel(self):
        """Passing None should hide the panel."""
        self.panel.show()

        self.panel.update_stats(None)

        self.assertTrue(self.panel.isHidden())

    def test_update_stats_displays_dimensions(self):
        """Dimensions, spacing and latitude should be displayed."""
        self.panel.update_stats(self.terrain)

        self.assertIn("Size: 10 x 20", self.panel._dims.text())
        self.assertIn("Spacing: 2.50 m", self.panel._dims.text())
        self.assertIn("Latitude: -33.92°", self.panel._dims.text())

    def test_update_stats_displays_elevation(self):
        """Elevation statistics should be displayed."""
        self.panel.update_stats(self.terrain)

        self.assertEqual(
            self.panel._elev.text(),
            "Elevation: 100.0 – 250.0 m (mean 175.0 m)"
        )

    def test_update_stats_displays_soil(self):
        """Mean soil percentages should be displayed."""
        self.panel.update_stats(self.terrain)

        self.assertEqual(
            self.panel._soil.text(),
            "Soil mix (mean): sand 50.0%, silt 30.0%, clay 20.0%"
        )

    def test_update_stats_displays_depth(self):
        """Soil depth statistics should be displayed."""
        self.panel.update_stats(self.terrain)

        self.assertEqual(
            self.panel._depth.text(),
            "Soil depth: 0.50 – 2.00 m (mean 1.25 m)"
        )

    def test_modified_no(self):
        """Panel should display No when soil has not been modified."""
        self.terrain.is_soil_modified = False

        self.panel.update_stats(self.terrain)

        self.assertEqual(
            self.panel._modified.text(),
            "Modified: No"
        )

    def test_modified_yes(self):
        """Panel should display Yes when soil has been modified."""
        self.terrain.is_soil_modified = True

        self.panel.update_stats(self.terrain)

        self.assertEqual(
            self.panel._modified.text(),
            "Modified: Yes"
        )

    def test_update_stats_shows_panel(self):
        """A valid terrain should make the panel visible."""
        self.assertTrue(self.panel.isHidden())

        self.panel.update_stats(self.terrain)

        self.assertTrue(self.panel.isVisible())

    def test_terrain_statistics_are_called(self):
        """update_stats should request elevation and soil statistics."""
        self.panel.update_stats(self.terrain)

        self.terrain.get_elevation_stats.assert_called_once_with()
        self.terrain.get_soil_stats.assert_called_once_with()

    def test_reposition(self):
        """Panel should move to the correct position."""
        self.panel.setFixedWidth(220)

        self.panel.reposition(1000, margin=12)

        self.assertEqual(
            self.panel.x(),
            1000 - self.panel.width() - 12
        )
        self.assertEqual(self.panel.y(), 12)

    def test_reposition_default_margin(self):
        """Default reposition margin should be 12 pixels."""
        self.panel.setFixedWidth(220)

        self.panel.reposition(1000)

        self.assertEqual(
            self.panel.x(),
            1000 - self.panel.width() - 12
        )
        self.assertEqual(self.panel.y(), 12)


if __name__ == "__main__":
    unittest.main()