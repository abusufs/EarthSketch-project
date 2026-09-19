import pytest
from unittest.mock import MagicMock

from PySide6.QtWidgets import QApplication

from ..ui.StatisticsPanel import StatisticsPanel


@pytest.fixture(scope="session")
def qapp():
    """Create one QApplication for the whole test session."""
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture
def panel(qapp):
    """Create a fresh StatisticsPanel for each test."""
    return StatisticsPanel()


@pytest.fixture
def mock_terrain():
    """Create a mock Terrain containing the statistics used by StatisticsPanel."""
    terrain = MagicMock()

    terrain.width = 10
    terrain.height = 20
    terrain.spacing = 2.5
    terrain.latitude = -33.92
    terrain.is_soil_modified = False

    terrain.get_elevation_stats.return_value = {
        "min": 100.0,
        "max": 250.0,
        "mean": 175.0,
        "count": 200,
    }

    terrain.get_soil_stats.return_value = {
        "sand": {"min": 40.0, "max": 60.0, "mean": 50.0},
        "silt": {"min": 20.0, "max": 40.0, "mean": 30.0},
        "clay": {"min": 10.0, "max": 30.0, "mean": 20.0},
        "depth": {"min": 0.50, "max": 2.00, "mean": 1.25},
    }

    return terrain


def test_panel_starts_hidden(panel):
    """StatisticsPanel should be hidden when it is first created."""
    assert panel.isHidden()


def test_update_stats_with_none_hides_panel(panel):
    """Passing None should hide the statistics panel."""
    panel.show()

    panel.update_stats(None)

    assert panel.isHidden()


def test_update_stats_displays_terrain_dimensions(panel, mock_terrain):
    """The dimensions, spacing and latitude should be displayed."""
    panel.update_stats(mock_terrain)

    assert "Size: 10 x 20" in panel._dims.text()
    assert "Spacing: 2.50 m" in panel._dims.text()
    assert "Latitude: -33.92°" in panel._dims.text()


def test_update_stats_displays_elevation_stats(panel, mock_terrain):
    """Minimum, maximum and mean elevation should be displayed."""
    panel.update_stats(mock_terrain)

    assert panel._elev.text() == (
        "Elevation: 100.0 – 250.0 m (mean 175.0 m)"
    )


def test_update_stats_displays_soil_stats(panel, mock_terrain):
    """Mean sand, silt and clay percentages should be displayed."""
    panel.update_stats(mock_terrain)

    assert panel._soil.text() == (
        "Soil mix (mean): sand 50.0%, silt 30.0%, clay 20.0%"
    )


def test_update_stats_displays_soil_depth(panel, mock_terrain):
    """Minimum, maximum and mean soil depth should be displayed."""
    panel.update_stats(mock_terrain)

    assert panel._depth.text() == (
        "Soil depth: 0.50 – 2.00 m (mean 1.25 m)"
    )


def test_update_stats_displays_modified_no(panel, mock_terrain):
    """The panel should display No when soil has not been modified."""
    mock_terrain.is_soil_modified = False

    panel.update_stats(mock_terrain)

    assert panel._modified.text() == "Modified: No"


def test_update_stats_displays_modified_yes(panel, mock_terrain):
    """The panel should display Yes when soil has been modified."""
    mock_terrain.is_soil_modified = True

    panel.update_stats(mock_terrain)

    assert panel._modified.text() == "Modified: Yes"


def test_update_stats_shows_panel(panel, mock_terrain):
    """Updating with a valid terrain should make the panel visible."""
    assert panel.isHidden()

    panel.update_stats(mock_terrain)

    assert panel.isVisible()


def test_update_stats_calls_terrain_statistics(panel, mock_terrain):
    """update_stats should obtain elevation and soil statistics from Terrain."""
    panel.update_stats(mock_terrain)

    mock_terrain.get_elevation_stats.assert_called_once_with()
    mock_terrain.get_soil_stats.assert_called_once_with()


def test_reposition_moves_panel(panel):
    """reposition should move the panel to the requested right-side position."""
    panel.setFixedWidth(220)
    panel.reposition(1000, margin=12)

    assert panel.x() == 1000 - panel.width() - 12
    assert panel.y() == 12


def test_reposition_uses_default_margin(panel):
    """reposition should use a 12-pixel margin when none is supplied."""
    panel.setFixedWidth(220)
    panel.reposition(1000)

    assert panel.x() == 1000 - panel.width() - 12
    assert panel.y() == 12
