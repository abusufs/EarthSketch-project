from PySide6.QtWidgets import QFrame, QVBoxLayout, QLabel
from PySide6.QtCore import Qt
from ..core.Terrain import Terrain

class StatisticsPanel(QFrame):
    """Floating overlay showing live terrain/soil stats. Owns its own
    positioning and the native-window workaround needed to render on
    top of the VTK viewport."""

    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Native window flag required to stack widget above VTK's OpenGL interactor viewport
        self.setAttribute(Qt.WA_NativeWindow, True)
        
        # Panel styling: semi-transparent dark background with rounded corners
        self.setStyleSheet("""
            QFrame { background-color: rgba(20, 20, 20, 170); border-radius: 8px; }
            QLabel { color: white; font-size: 12px; }
        """)
        self.setFixedWidth(220)

        # Layout configuration with custom margins and vertical spacing
        layout = QVBoxLayout()
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(2)

        # Header title
        title = QLabel("Terrain Stats")
        title.setStyleSheet("font-size: 14px; font-weight: bold;")
        layout.addWidget(title)

        # Data display labels
        self._dims = QLabel("")
        self._elev = QLabel("")
        self._soil = QLabel("")
        self._depth = QLabel("")
        self._modified = QLabel("")
        self._classlabel = QLabel("")
        
        # Enable word wrapping and add content labels to layout
        for lbl in (self._dims, self._elev, self._soil, self._depth, self._modified, self._classlabel):
            lbl.setWordWrap(True)
            layout.addWidget(lbl)

        self.setLayout(layout)
        self.hide()  # Hidden until valid terrain stats are updated

    def update_stats(self, terrain: Terrain) -> None:
        """
        Extracts current statistics from the provided Terrain object, updates
        the display text fields, and shows/raises the panel.
        """
        if terrain is None:
            self.hide()
            return

        # Fetch statistical aggregates from terrain core
        elev = terrain.get_elevation_stats()
        soil = terrain.get_soil_stats()

        # Format and assign panel text values

        self._dims.setText(
            f"Size: {terrain.width} x {terrain.height}  |  Spacing: {terrain.spacing:.2f} m\n"
            f"Latitude: {terrain.latitude:.2f}°"
        )
        self._elev.setText(
            f"Elevation: {elev['min']:.1f} – {elev['max']:.1f} m (mean {elev['mean']:.1f} m)"
        )
        self._soil.setText(
            f"Soil mix (mean): sand {soil['sand']['mean']:.1f}%, "
            f"silt {soil['silt']['mean']:.1f}%, clay {soil['clay']['mean']:.1f}%"
        )
        self._depth.setText(
            f"Soil depth: {soil['depth']['min']:.2f} – {soil['depth']['max']:.2f} m "
            f"(mean {soil['depth']['mean']:.2f} m)"
        )
        self._modified.setText(f"Modified: {'Yes' if terrain.is_soil_modified else 'No'}")

        # Recalculate layout geometry, reveal widget, and bring to front of z-stack
        self.adjustSize()
        self.show()
        self.raise_()

    def reposition(self, container_width: int, margin: int = 12) -> None:
        """Positions panel in the top-right corner of the parent container with specified margin."""
        self.move(container_width - self.width() - margin, margin)
        self.raise_()