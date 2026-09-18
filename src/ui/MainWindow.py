"""
MainWindow.py - Main application window integrating all EarthSketch components.
"""

import os
from typing import Optional,Tuple
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QPushButton,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QGroupBox,
    QSlider,
    QComboBox,
    QCheckBox,
    QFileDialog,
    QMessageBox,
    QDockWidget,
    QTabWidget,
    QScrollArea,
    QFrame,
    QSizePolicy,
    QToolBar,
)
from PySide6.QtCore import Qt, QEvent, QSize
from PySide6.QtGui import QMouseEvent, QAction, QShortcut, QKeySequence

from . import theme
from .widgets import CollapsibleBox, SoilSwatch, SoilTriangle
from ..painting.UndoManager import UndoManager
from .UserGuide import UserGuideDialog
from .StatisticsPanel import StatisticsPanel

# Import our project classes
from ..core.Terrain import Terrain
from ..core.TerrainLoader import TerrainLoader, TerrainLoadError
from ..core.TerrainSaver import TerrainSaver, TerrainSaveError
from ..rendering.Renderer import Renderer
from ..rendering.Camera import Camera
from ..painting.RayCast import RayCast
from ..painting.BrushManager import BrushManager

DEPTH_VALUE_SCALE = 0.02   # "Set": slider 1..100 -> target depth 0.02..2.0 m
DEPTH_DELTA_SCALE = 0.002  # "Add"/"Subtract": slider 1..100 -> per-application delta 0.002..0.2 m


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Earth Sketch 3D")
        self.resize(1600, 1024)
        self.is_stroking = False
        self._last_hit_cell: Optional[Tuple[int, int]] = None

        # --- Initialise components to None ---
        self.terrain: Terrain = None
        self.renderer: Renderer = None
        self.camera: Camera = None
        self.raycast: RayCast = None
        self.brush_manager: BrushManager = None
        self.undo_manager: UndoManager = None

        # --- Mouse state for camera controls ---
        self.is_orbiting = False
        self.is_panning = False
        self.last_mouse_x = 0
        self.last_mouse_y = 0

        self._guide_dialog = None

        self.setup_ui()
        self.setup_connections()
        self.setup_mouse_events()

    # ------------------------------------------------------------------
    # UI Setup
    # ------------------------------------------------------------------

    def setup_ui(self):
        # The 3D viewport is the only central-widget content now; every
        # control lives in a dock panel around it.
        self.renderer = Renderer(self)
        self.setCentralWidget(self.renderer.interactor)

        self._build_toolbar()
        self._build_tool_shelf()
        self._build_inspector()

        self.statusBar().showMessage("Ready - Load or generate a terrain")

    def _build_toolbar(self):
        toolbar = QToolBar("Main")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(18, 18))
        toolbar.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.addToolBar(toolbar)

        self.actGenerate = QAction("🗺 New Terrain", self)
        self.actLoad = QAction("📂 Load", self)
        self.actSave = QAction("💾 Save", self)
        toolbar.addAction(self.actGenerate)
        toolbar.addAction(self.actLoad)
        toolbar.addAction(self.actSave)
        toolbar.addSeparator()

<<<<<<< HEAD
        #stats panel
        self.statsPanel = StatisticsPanel(central_widget)
=======
        self.actUndo = QAction("↺ Undo", self)
        self.actRedo = QAction("↻ Redo", self)
        toolbar.addAction(self.actUndo)
        toolbar.addAction(self.actRedo)
        toolbar.addSeparator()

        self.actResetView = QAction("⟲ Reset View", self)
        toolbar.addAction(self.actResetView)
        toolbar.addSeparator()

        self.actGuide = QAction("❔ Guide (F1)", self)
        toolbar.addAction(self.actGuide)

    # -- Left dock: Tool Shelf (Paint / Terrain tabs) --------------------
>>>>>>> f5b302094eac928184ab0123bc68615ad485dcf3

    def _build_tool_shelf(self):
        dock = QDockWidget("Tool Shelf", self)
        dock.setFeatures(
            QDockWidget.DockWidgetMovable
            | QDockWidget.DockWidgetFloatable
            | QDockWidget.DockWidgetClosable
        )
        dock.setMinimumWidth(300)

        tabs = QTabWidget()
        tabs.addTab(self._build_paint_tab(), "Paint")
        tabs.addTab(self._build_terrain_tab(), "Terrain")

        dock.setWidget(tabs)
        self.addDockWidget(Qt.LeftDockWidgetArea, dock)

    def _build_paint_tab(self) -> QWidget:
        scroll, container, layout = self._scrollable_column()

        # --- Mode section ---
        mode_box = CollapsibleBox("Mode", expanded=True)
        mode_layout = QFormLayout()
        mode_layout.setSpacing(8)

        self.paintModeCombo = QComboBox()
        self.paintModeCombo.addItems(["Soil", "Depth"])
        mode_layout.addRow("Paint mode", self.paintModeCombo)

        self.depthModeCombo = QComboBox()
        self.depthModeCombo.addItems(["Add", "Subtract", "Set"])
        mode_layout.addRow("Depth edit", self.depthModeCombo)

        self.effectCombo = QComboBox()
        self.effectCombo.addItems(["Constant", "Gaussian", "Intelligent"])
        self.effectCombo.setToolTip(
            "Constant: full strength everywhere in the brush.\n"
            "Gaussian: soft falloff toward the brush edge.\n"
            "Intelligent: falls off faster on steep slopes."
        )
        mode_layout.addRow("Effect", self.effectCombo)

        mode_box.add_layout(mode_layout)
        layout.addWidget(mode_box)

        # --- Brush section ---
        brush_box = CollapsibleBox("Brush", expanded=True)
        brush_layout = QVBoxLayout()
        brush_layout.setSpacing(6)

        brush_layout.addWidget(QLabel("Brush Size"))
        size_row, self.brushSize, self.brushSizeValue = self._slider_row(1, 100, 25)
        brush_layout.addLayout(size_row)

        brush_layout.addWidget(QLabel("Depth Amount"))
        depth_row, self.brushDepth, self.brushDepthValue = self._slider_row(1, 100, 1)
        brush_layout.addLayout(depth_row)

        brush_box.add_layout(brush_layout)
        layout.addWidget(brush_box)

        # --- Soil composition section ---
        # A ternary (barycentric) picker replaces the old sand/silt/clay
        soil_box = CollapsibleBox("Soil Composition", expanded=True)
        soil_layout = QVBoxLayout()
        soil_layout.setSpacing(8)

        self.soilTriangle = SoilTriangle()
        soil_layout.addWidget(self.soilTriangle)

        readout_row = QHBoxLayout()
        self.soilSwatch = SoilSwatch()
        self.soilCompositionLabel = QLabel()
        self.soilCompositionLabel.setWordWrap(True)
        readout_row.addWidget(self.soilSwatch)
        readout_row.addWidget(self.soilCompositionLabel, 1)
        soil_layout.addLayout(readout_row)

        soil_box.add_layout(soil_layout)
        layout.addWidget(soil_box)

        layout.addStretch()
        return scroll

    def _build_terrain_tab(self) -> QWidget:
        # Generate/Load/Save/Undo/Redo/Guide already live on the toolbar, so
        scroll, container, layout = self._scrollable_column()

        gen_box = CollapsibleBox("Terrain", expanded=True)
        gen_layout = QVBoxLayout()
        gen_layout.setSpacing(6)

        self.btnReset = QPushButton("Clear Terrain")
        gen_layout.addWidget(self.btnReset)

        gen_box.add_layout(gen_layout)
        layout.addWidget(gen_box)

        # --- Soil Depth View section ---
        # Controls Renderer's see-through "bed of nails" visualization -
        # a render setting, not a paint tool, which is why it lives here
        # rather than in the Paint tab.
        depth_view_box = CollapsibleBox("Soil Depth View", expanded=True)
        depth_view_layout = QVBoxLayout()
        depth_view_layout.setSpacing(6)

        self.chkDepth = QCheckBox("Show bed of nails")
        self.chkDepth.setChecked(True)
        self.chkDepth.setToolTip(
            "Show soil depth as coloured pins hanging from the surface.\n"
            "The terrain turns see-through so the pins inside are visible."
        )
        depth_view_layout.addWidget(self.chkDepth)

        depth_view_layout.addWidget(QLabel("Depth exaggeration"))
        exag_row = QHBoxLayout()
        self.depthExag = QSlider(Qt.Horizontal)
        self.depthExag.setMinimum(5)
        self.depthExag.setMaximum(60)
        self.depthExag.setValue(15)
        self.depthExag.setToolTip(
            "Soil depth is under a metre on terrain hundreds of metres tall.\n"
            "This scales the pins so depth differences are visible."
        )
        self.depthExagValue = QLabel("15%")
        self.depthExagValue.setFixedWidth(40)
        self.depthExagValue.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        exag_row.addWidget(self.depthExag, 1)
        exag_row.addWidget(self.depthExagValue)
        depth_view_layout.addLayout(exag_row)

        depth_view_box.add_layout(depth_view_layout)
        layout.addWidget(depth_view_box)

        layout.addStretch()
        return scroll

    # -- Right dock: Inspector (live stats) ------------------------------

    def _build_inspector(self):
        dock = QDockWidget("Inspector", self)
        dock.setFeatures(
            QDockWidget.DockWidgetMovable
            | QDockWidget.DockWidgetFloatable
            | QDockWidget.DockWidgetClosable
        )
        dock.setMinimumWidth(260)

        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 10, 10, 10)

        title = QLabel("Earth Sketch 3D")
        title.setObjectName("panelTitle")
        subtitle = QLabel("Terrain Editor")
        subtitle.setObjectName("panelSubtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        stats_group = QGroupBox("Terrain Stats")
        stats_form = QFormLayout(stats_group)
        self.statDimensions = self._stat_label()
        self.statSpacing = self._stat_label()
        self.statLatitude = self._stat_label()
        self.statElevation = self._stat_label()
        self.statSoilComposition = self._stat_label()
        self.statSoilDepth = self._stat_label()
        self.statSoilModified = self._stat_label()
        stats_form.addRow("Dimensions", self.statDimensions)
        stats_form.addRow("Spacing", self.statSpacing)
        stats_form.addRow("Latitude", self.statLatitude)
        stats_form.addRow("Elevation", self.statElevation)
        stats_form.addRow("Soil mix (avg)", self.statSoilComposition)
        stats_form.addRow("Soil depth", self.statSoilDepth)
        stats_form.addRow("Soil modified", self.statSoilModified)
        layout.addWidget(stats_group)

        layout.addStretch()
        dock.setWidget(panel)
        self.addDockWidget(Qt.RightDockWidgetArea, dock)

    @staticmethod
    def _stat_label() -> QLabel:
        label = QLabel("—")
        label.setObjectName("statValue")
        return label

    # -- shared small-widget builders -----------------------------------

    @staticmethod
    def _scrollable_column():
        """A QScrollArea wrapping a vertical layout, for sidebar tab pages."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(10)
        scroll.setWidget(container)
        return scroll, container, layout

    @staticmethod
    def _slider_row(minimum: int, maximum: int, value: int):
        """A QSlider + numeric QLabel, laid out horizontally."""
        row = QHBoxLayout()
        slider = QSlider(Qt.Horizontal)
        slider.setMinimum(minimum)
        slider.setMaximum(maximum)
        slider.setValue(value)
        value_label = QLabel(str(value))
        value_label.setFixedWidth(32)
        value_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        row.addWidget(slider, 1)
        row.addWidget(value_label)
        return row, slider, value_label

    # ------------------------------------------------------------------
    # Connections
    # ------------------------------------------------------------------

    def setup_connections(self):
        self.actGenerate.triggered.connect(self.generate_terrain)
        self.actLoad.triggered.connect(self.load_terrain)
        self.actSave.triggered.connect(self.save_terrain)
        self.actUndo.triggered.connect(self.undo)
        self.actRedo.triggered.connect(self.redo)
        self.actResetView.triggered.connect(self._reset_camera_view)
        self.actGuide.triggered.connect(self.open_user_guide)

        self.btnReset.clicked.connect(self.reset_terrain)
        QShortcut(QKeySequence("F1"), self, self.open_user_guide)

        self.soilTriangle.compositionChanged.connect(self._on_soil_composition_changed)
        self.paintModeCombo.currentTextChanged.connect(self.change_paint_mode)
        self.effectCombo.currentTextChanged.connect(self.change_effect)
        self.depthModeCombo.currentTextChanged.connect(self.change_depth_mode)
        self.brushDepth.valueChanged.connect(self._on_brush_depth_changed)
        self.brushSize.valueChanged.connect(self._on_brush_size_changed)

        self.chkDepth.toggled.connect(self.toggle_depth_view)
        self.depthExag.valueChanged.connect(self.change_depth_exaggeration)
        # Sync the slider's enabled state to the checkbox's actual state now
        # that toggling it does something.
        self.depthExag.setEnabled(self.chkDepth.isChecked())

    def _reset_camera_view(self):
        if self.camera is not None:
            self.camera.reset()
            self.statusBar().showMessage("Camera reset")

    # ------------------------------------------------------------------
    # Mouse Events (for Camera controls)
    # ------------------------------------------------------------------

    def setup_mouse_events(self):
        """Connect mouse events to the plotter interactor."""
        self.renderer.interactor.installEventFilter(self)

    def open_user_guide(self):
        """Open the interactive user guide (non-modal, so it can stay open
        beside the app while the user follows along)."""
        if self._guide_dialog is None:
            self._guide_dialog = UserGuideDialog(self)
        self._guide_dialog.show()
        self._guide_dialog.raise_()
        self._guide_dialog.activateWindow()

    def eventFilter(self, obj, event):
        """Handle mouse events on the plotter."""
        if obj == self.renderer.interactor:
            event_type = event.type()
            if event_type == QEvent.Type.MouseButtonPress:
                self.mouse_press_event(event)
                return True
            elif event_type == QEvent.Type.MouseMove:
                if self.is_stroking or self.is_orbiting:
                    self.mouse_move_event(event)
                    return True
            elif event_type == QEvent.Type.MouseButtonRelease:
                self.mouse_release_event(event)
                return True
            elif event_type == QEvent.Type.Wheel:
                self.wheel_event(event)
                return True
        return super().eventFilter(obj, event)

    def mouse_move_event(self, event):
        """Handle painting and camera rotation."""
        if self.is_stroking:
            self._paint_at(event)
            return

        if self.is_orbiting and self.camera is not None:
            if not (event.buttons() & Qt.RightButton):
                self.is_orbiting = False
                return

        dx = event.position().x() - self.last_mouse_x
        dy = event.position().y() - self.last_mouse_y

        self.camera.orbit(dx * 0.3, dy * 0.3)

        self.last_mouse_x = event.position().x()
        self.last_mouse_y = event.position().y()

    def mouse_press_event(self, event: QMouseEvent):
        """Left-click paints, right-click rotates the camera."""
        if event.button() == Qt.LeftButton:
            if self.brush_manager is not None and self.raycast is not None:
                self.is_stroking = True
                self.brush_manager.begin_stroke()
                self._paint_at(event)
                self.update_stats_panel()

        elif event.button() == Qt.RightButton:
            self.is_orbiting = True
            self.last_mouse_x = event.position().x()
            self.last_mouse_y = event.position().y()

    def mouse_release_event(self, event):
        """Stop painting or camera rotation."""
        if event.button() == Qt.LeftButton:
            if self.is_stroking:
                self.is_stroking = False
                if self.brush_manager is not None:
                    self.brush_manager.end_stroke()
                if self.raycast is not None:
                    self.raycast.update_elevation_cache()
                self._update_stats()

        elif event.button() == Qt.RightButton:
            self.is_orbiting = False

    def wheel_event(self, event):
        """Handle scroll wheel: zoom."""
        if self.camera is not None:
            delta = event.angleDelta().y() / 120
            self.camera.zoom(delta * 0.5)

    # ------------------------------------------------------------------
    # Core Functions
    # ------------------------------------------------------------------

    def generate_terrain(self):
        """Generate a simple terrain programmatically for testing."""
        self.statusBar().showMessage("Generating terrain...")
        

        try:
            import math

            width = 100
            height = 100
            spacing = 1.0
            latitude = 0.0

            elevations = []
            for row in range(height):
                row_values = []
                for col in range(width):
                    dx = (col - width / 2) / (width / 2)
                    dy = (row - height / 2) / (height / 2)
                    elev = 5.0 * math.exp(-(dx * dx + dy * dy) * 2.0)
                    row_values.append(elev)
                elevations.append(row_values)

            self.terrain = Terrain(width, height, spacing, latitude, elevations)
            self._setup_visuals()
<<<<<<< HEAD
            self._last_hit_cell=None

=======
>>>>>>> f5b302094eac928184ab0123bc68615ad485dcf3
            self.statusBar().showMessage(f"Terrain generated: {width}x{height}")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate terrain: {e}")
            self.statusBar().showMessage("Error generating terrain")

    def reset_terrain(self):
        """Reset the terrain (remove from view)."""
<<<<<<< HEAD
        
        # Remove the actor from the plotter
        self._last_hit_cell=None
=======
>>>>>>> f5b302094eac928184ab0123bc68615ad485dcf3
        self.renderer.clear_terrain()
        self.terrain = None
        self.raycast = None
        self.brush_manager = None
        self.undo_manager = None
        self.statusBar().showMessage("Terrain Reset")
        self._update_stats()

    def load_terrain(self):
        """Load a terrain from a .elv file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Load Terrain", "", "ELV Files (*.elv);;All Files (*)"
        )
        if not file_path:
            return

        self.statusBar().showMessage(f"Loading terrain from {os.path.basename(file_path)}...")

        try:
            self.terrain = TerrainLoader.load(file_path)
            self._setup_visuals()
<<<<<<< HEAD
            self._last_hit_cell=None

=======
>>>>>>> f5b302094eac928184ab0123bc68615ad485dcf3
            self.statusBar().showMessage(f"Loaded: {os.path.basename(file_path)}")

        except TerrainLoadError as e:
            QMessageBox.critical(self, "Load Error", str(e))
            self.statusBar().showMessage("Load failed")
        except Exception as e:
            QMessageBox.critical(self, "Unexpected Error", str(e))
            self.statusBar().showMessage("Load failed")

    def save_terrain(self):
        """Save the current terrain to a .elv file."""
        if self.terrain is None:
            QMessageBox.warning(self, "No Terrain", "No terrain loaded to save.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Terrain",
            "",
            "ELV Files (*.elv);;All Files (*)"
        )

        if not file_path:
            return

        self.statusBar().showMessage(f"Saving terrain to {os.path.basename(file_path)}...")

        try:
            # Use TerrainSaver to save the file
            TerrainSaver.save_all(self.terrain, file_path)
            self.statusBar().showMessage(f"Saved: {os.path.basename(file_path)}")

        except TerrainSaveError as e:
            QMessageBox.critical(self, "Save Error", str(e))
            self.statusBar().showMessage("Save failed")
        except Exception as e:
            QMessageBox.critical(self, "Unexpected Error", str(e))
            self.statusBar().showMessage("Save failed")

    def _paint_at(self, event):
        x = int(event.position().x())
        y = int(event.position().y())
        hit = self.raycast.pick_at_screen(x, y)
        if hit is not None:
            self.brush_manager.paint(hit)

    def _on_soil_composition_changed(self, sand: float, silt: float, clay: float):
        """
        Called whenever the SoilTriangle picker moves. Its output always sums
        to 100% by construction (barycentric weights of a point inside a
        triangle sum to 1), so unlike the old spinbox trio there's no
        normalization or validation to do here - just apply it.
        """
        self.soilCompositionLabel.setText(
            f"Sand {sand:.0f}%  ·  Silt {silt:.0f}%  ·  Clay {clay:.0f}%"
        )
        self.soilSwatch.set_ratios(sand, silt, clay)

        if self.brush_manager is not None:
            self.brush_manager.set_custom_soil(sand, silt, clay)

    def change_paint_mode(self, mode: str):
        self.statusBar().showMessage(f"Paint mode: {mode}")
        is_soil = mode.lower() == "soil"
        self.soilTriangle.setEnabled(is_soil)
        self.depthModeCombo.setEnabled(not is_soil)
        self.brushDepth.setEnabled(not is_soil)
        if self.brush_manager is not None:
            self.brush_manager.set_paint_mode(mode.lower())
        if self.renderer is not None:
            self.renderer.set_colour_mode(mode.lower())

    def change_depth_mode(self, mode: str):
        if self.brush_manager is not None:
            self.brush_manager.set_depth_mode(mode.lower())
            # "Set" and "Add"/"Subtract" use different scales for the same
            # slider position, so re-apply the current value through the
            # newly-selected mode's scale.
            self._on_brush_depth_changed(self.brushDepth.value())

    def change_effect(self, effect: str):
        if self.brush_manager is not None:
            self.brush_manager.set_effect(effect.lower())

    def toggle_depth_view(self, checked: bool):
        """Switch between the solid soil-type view and the see-through depth view."""
        self.renderer.set_depth_visible(checked)
        self.depthExag.setEnabled(checked)
        self.statusBar().showMessage(
            "Depth view on - terrain is see-through so the soil-depth pins are visible"
            if checked else
            "Depth view off - showing the solid soil-type surface"
        )

    def change_depth_exaggeration(self, value: int):
        """Rescale the depth pins. True depths are unchanged - only the drawing is scaled."""
        self.depthExagValue.setText(f"{value}%")
        self.renderer.set_depth_exaggeration(value / 100.0)

    def _on_brush_depth_changed(self, value: int):
        self.brushDepthValue.setText(str(value))
        if self.brush_manager is None:
            return
        # The slider is a plain 1..100 dial; scale it into real metres here
        # rather than handing raw slider units straight to the brush (a
        # "Set" of 100 would otherwise mean a 100 m deep stroke).
        if self.depthModeCombo.currentText().lower() == "set":
            self.brush_manager.set_depth_value(value * DEPTH_VALUE_SCALE)
        else:
            self.brush_manager.set_depth_delta(value * DEPTH_DELTA_SCALE)

<<<<<<< HEAD
    # Internal Setup Methods

    def _setup_visuals(self):
        """
        Set up the renderer and camera for the current terrain.
        This is called after loading or generating a terrain.
        """
        if self.terrain is None:
            return

        # Set the terrain in the renderer
        self.renderer.set_terrain(self.terrain)

        # Create the camera if it doesn't exist
        if self.camera is None:
            self.camera = Camera(self.renderer.plot)

        # Focus the camera on the terrain
        self.camera.focus_on_terrain(self.terrain)

        self.raycast = RayCast(
            plotter =self.renderer.plot, 
            #terrain_mesh =self.renderer.mesh,
            cell_spacing = self.terrain.spacing,
            terrain=self.terrain
        )

        self.undo_manager = UndoManager(
            terrain=self.terrain,
            renderer=self.renderer
        )

        self.brush_manager = BrushManager(
            terrain = self.terrain,
            renderer=self.renderer,
            undo_manager=self.undo_manager
        )

        self.brush_manager.set_size(self.brushSize.value())
        self._apply_custom_soil()
        self.change_paint_mode(self.paintModeCombo.currentText())
        self.change_effect(self.effectCombo.currentText())
        self.brush_manager.set_depth_mode(self.depthModeCombo.currentText().lower())
        self._on_brush_depth_changed(self.brushDepth.value())
        
        
        # Update status
        self.statusBar().showMessage(   
            f"Terrain: {self.terrain.width}x{self.terrain.height}, "
            f"modified: {self.terrain.is_soil_modified}"
        )
    

=======
>>>>>>> f5b302094eac928184ab0123bc68615ad485dcf3
    def _on_brush_size_changed(self, value: int):
        self.brushSizeValue.setText(str(value))
        if self.brush_manager is not None:
            self.brush_manager.set_size(value)

    # ------------------------------------------------------------------
    # Internal Setup Methods
    # ------------------------------------------------------------------

    def _setup_visuals(self):
        """Set up the renderer and camera for the current terrain."""
        if self.terrain is None:
            return

        self.renderer.set_terrain(self.terrain)

        if self.camera is None:
            self.camera = Camera(self.renderer.plot)

        self.camera.focus_on_terrain(self.terrain)

        self.raycast = RayCast(
            plotter=self.renderer.plot,
            cell_spacing=self.terrain.spacing,
            terrain=self.terrain,
        )

        self.undo_manager = UndoManager(terrain=self.terrain, renderer=self.renderer)

        self.brush_manager = BrushManager(
            terrain=self.terrain, renderer=self.renderer, undo_manager=self.undo_manager
        )

        self.brush_manager.set_size(self.brushSize.value())
        self._on_soil_composition_changed(*self.soilTriangle.composition())
        self.change_paint_mode(self.paintModeCombo.currentText())
        self.change_effect(self.effectCombo.currentText())
        self.brush_manager.set_depth_mode(self.depthModeCombo.currentText().lower())
        self._on_brush_depth_changed(self.brushDepth.value())

        self._update_stats()
        self.statusBar().showMessage(
            f"Terrain: {self.terrain.width}x{self.terrain.height}, "
            f"modified: {self.terrain.is_soil_modified}"
        )

    def _update_stats(self):
        """Refresh the Inspector dock's live terrain/soil readout."""
        if self.terrain is None:
            for label in (
                self.statDimensions,
                self.statSpacing,
                self.statLatitude,
                self.statElevation,
                self.statSoilComposition,
                self.statSoilDepth,
                self.statSoilModified,
            ):
                label.setText("—")
            return

        elev_stats = self.terrain.get_elevation_stats()
        soil_stats = self.terrain.get_soil_stats()
        self.statDimensions.setText(f"{self.terrain.width} x {self.terrain.height}")
        self.statSpacing.setText(f"{self.terrain.spacing} m")
        self.statLatitude.setText(f"{self.terrain.latitude}°")
        self.statElevation.setText(
            f"{elev_stats['min']:.1f}m – {elev_stats['max']:.1f}m "
            f"(avg {elev_stats['mean']:.1f}m)"
        )
        self.statSoilComposition.setText(
            f"sand {soil_stats['sand']['mean']:.1f}% · "
            f"silt {soil_stats['silt']['mean']:.1f}% · "
            f"clay {soil_stats['clay']['mean']:.1f}%"
        )
        self.statSoilDepth.setText(
            f"{soil_stats['depth']['min']:.2f}–{soil_stats['depth']['max']:.2f} m "
            f"(avg {soil_stats['depth']['mean']:.2f} m)"
        )
        self.statSoilModified.setText("Yes" if self.terrain.is_soil_modified else "No")

    # ------------------------------------------------------------------
    # Keyboard Shortcuts
    # ------------------------------------------------------------------

    def keyPressEvent(self, event):
        """Handle keyboard shortcuts."""
        if event.matches(QKeySequence.Undo):
            self.undo()
        elif event.matches(QKeySequence.Redo):
            self.redo()

        elif event.key() == Qt.Key_R:
            self._reset_camera_view()

        elif event.key() == Qt.Key_1:
            self.paintModeCombo.setCurrentText("Soil")
        elif event.key() == Qt.Key_2:
            self.paintModeCombo.setCurrentText("Depth")
        elif event.key() == Qt.Key_BracketLeft:
            new_size = max(1, self.brushSize.value() - 5)
            self.brushSize.setValue(new_size)
        elif event.key() == Qt.Key_BracketRight:
            new_size = min(100, self.brushSize.value() + 5)
            self.brushSize.setValue(new_size)

        else:
            super().keyPressEvent(event)

<<<<<<< HEAD
    def update_stats_panel(self):
        self.statsPanel.update_stats(self.terrain)
        self._position_stats_panel()

    def _position_stats_panel(self):
        self.statsPanel.reposition(self.centralWidget().width())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_stats_panel()
        
=======
>>>>>>> f5b302094eac928184ab0123bc68615ad485dcf3
    def undo(self):
        if self.undo_manager is None:
            return
        if self.undo_manager.undo():
            if self.raycast is not None:
                self.raycast.update_elevation_cache()
            self.statusBar().showMessage("Undo")
        else:
            self.statusBar().showMessage("Nothing to undo.")
        self._update_stats()

    def redo(self):
        if self.undo_manager is None:
            return
        if self.undo_manager.redo():
            if self.raycast is not None:
                self.raycast.update_elevation_cache()
            self.statusBar().showMessage("Redo")
        else:
            self.statusBar().showMessage("Nothing to redo.")
        self._update_stats()


def main():
    app = QApplication([])
    app.setStyle("Fusion")
    app.setStyleSheet(theme.STYLESHEET)
    window = MainWindow()
    window.show()
    app.exec()


if __name__ == "__main__":
    main()
