"""
MainWindow.py - Main application window integrating all EarthSketch components.
"""

import os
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
    QLineEdit,
    QSlider,
    QDoubleSpinBox,
    QComboBox,
    QFileDialog,
    QCheckBox,
    QMessageBox,
    QScrollArea,
    QFrame,
)
from PySide6.QtCore import Qt, QEvent
from PySide6.QtGui import QMouseEvent, QWheelEvent, QShortcut, QKeySequence
from ..painting.UndoManager import UndoManager
from .UserGuide import UserGuideDialog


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

        self.setup_ui()
        self.setup_connections()
        self.setup_mouse_events()

    # UI Setup

    def setup_ui(self):
        # Main widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)

        #  Left Sidebar 
        sidebar = QVBoxLayout()
        sidebar.setContentsMargins(10, 10, 10, 10)
        sidebar.setSpacing(8)

        # Title
        title = QLabel("Earth Sketch 3D")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")
        sidebar.addWidget(title)

        subtitle = QLabel("Terrain Editor")
        sidebar.addWidget(subtitle)

        #stats panel
        self.statsPanel = QFrame(central_widget)
        self.statsPanel.setStyleSheet("""
            QFrame { background-color: rgba(20, 20, 20, 170); border-radius: 8px; }
            QLabel { color: white; font-size: 12px; }
        """)
        self.statsPanel.setFixedWidth(220)
        stats_layout = QVBoxLayout()
        stats_layout.setContentsMargins(10, 8, 10, 8)
        stats_layout.setSpacing(2)

        stats_title = QLabel("Terrain Stats")
        stats_title.setStyleSheet("font-size: 14px; font-weight: bold;")
        stats_layout.addWidget(stats_title)

        self.statsDimsLabel = QLabel("")
        self.statsElevLabel = QLabel("")
        self.statsSoilLabel = QLabel("")
        self.statsDepthLabel = QLabel("")
        self.statsModifiedLabel = QLabel("")
        for lbl in (self.statsDimsLabel, self.statsElevLabel, self.statsSoilLabel,
                    self.statsDepthLabel, self.statsModifiedLabel):
            lbl.setWordWrap(True)
            stats_layout.addWidget(lbl)

        self.statsPanel.setLayout(stats_layout)
        self.statsPanel.adjustSize()
        self.statsPanel.hide()

        # Painting controls
        # This group contains both branches of the merged UI:
        # soil/depth painting controls and the brush controls.
        paint_group = QGroupBox("Painting")
        paint_layout = QVBoxLayout()

        # Painting mode
        mode_label = QLabel("Paint Mode")
        self.paintModeCombo = QComboBox()
        self.paintModeCombo.addItems(["Soil", "Depth"])
        paint_layout.addWidget(mode_label)
        paint_layout.addWidget(self.paintModeCombo)

        # Effect when painting soil or depth
        effect_label = QLabel("Effect")
        self.effectCombo = QComboBox()
        self.effectCombo.addItems(["Constant", "Gaussian", "Intelligent"])
        paint_layout.addWidget(effect_label)
        paint_layout.addWidget(self.effectCombo)

        # Soil composition controls
        self.soilWidget = QWidget()
        soil_layout = QVBoxLayout()
        soil_layout.setContentsMargins(0, 0, 0, 0)

        composition_label = QLabel("Soil Composition")
        soil_layout.addWidget(composition_label)

        custom_soil_layout = QHBoxLayout()
        self.sandSpin = QDoubleSpinBox()
        self.sandSpin.setRange(0, 100)
        self.sandSpin.setValue(50.0)

        self.siltSpin = QDoubleSpinBox()
        self.siltSpin.setRange(0, 100)
        self.siltSpin.setValue(30.0)

        self.claySpin = QDoubleSpinBox()
        self.claySpin.setRange(0, 100)
        self.claySpin.setValue(20.0)

        for label_text, spin in (
            ("Sand%", self.sandSpin),
            ("Silt%", self.siltSpin),
            ("Clay%", self.claySpin),
        ):
            custom_soil_layout.addWidget(QLabel(label_text))
            custom_soil_layout.addWidget(spin)

        soil_layout.addLayout(custom_soil_layout)

        self.soilSumLabel = QLabel("Sum: 100.0%")
        soil_layout.addWidget(self.soilSumLabel)

        self.soilWidget.setLayout(soil_layout)
        paint_layout.addWidget(self.soilWidget)

        # Brush size
        brush_size_label = QLabel("Brush Size")
        self.brushSize = QSlider(Qt.Horizontal)
        self.brushSize.setMinimum(1)
        self.brushSize.setMaximum(100)
        self.brushSize.setValue(25)

        self.brushSizeValue = QLabel("25")
        brush_size_row = QHBoxLayout()
        brush_size_row.addWidget(self.brushSize)
        brush_size_row.addWidget(self.brushSizeValue)

        paint_layout.addWidget(brush_size_label)
        paint_layout.addLayout(brush_size_row)

        # Depth editing controls
        self.depthWidget = QWidget()
        depth_layout = QVBoxLayout()
        depth_layout.setContentsMargins(0, 0, 0, 0)

        depth_mode_label = QLabel("Depth Edit")
        self.depthModeCombo = QComboBox()
        self.depthModeCombo.addItems(["Add", "Subtract", "Set"])
        depth_layout.addWidget(depth_mode_label)
        depth_layout.addWidget(self.depthModeCombo)

        depth_label = QLabel("Depth")
        self.brushDepth = QSlider(Qt.Horizontal)
        self.brushDepth.setMinimum(1)
        self.brushDepth.setMaximum(100)
        self.brushDepth.setValue(1)

        self.brushDepthValue = QLabel("1")
        depth_value_row = QHBoxLayout()
        depth_value_row.addWidget(self.brushDepth)
        depth_value_row.addWidget(self.brushDepthValue)

        depth_layout.addWidget(depth_label)
        depth_layout.addLayout(depth_value_row)

        self.depthWidget.setLayout(depth_layout)
        paint_layout.addWidget(self.depthWidget)

        paint_group.setLayout(paint_layout)
        sidebar.addWidget(paint_group)

        #  Terrain Controls 
        terrain_group = QGroupBox("Terrain")
        terrain_layout = QVBoxLayout()

        self.btnGenerate = QPushButton("Generate New Terrain")
        self.btnReset = QPushButton("Reset Terrain")

        terrain_layout.addWidget(self.btnGenerate)
        terrain_layout.addWidget(self.btnReset)

        terrain_group.setLayout(terrain_layout)
        sidebar.addWidget(terrain_group)
        
        #  Soil Depth View
        depth_group = QGroupBox("Soil Depth View")
        depth_layout = QVBoxLayout()

        self.chkDepth = QCheckBox("Show bed of nails")
        self.chkDepth.setChecked(True)
        self.chkDepth.setToolTip(
            "Show soil depth as coloured pins hanging from the surface.\n"
            "The terrain turns see-through so the pins inside are visible."
        )
        depth_layout.addWidget(self.chkDepth)

        exag_label = QLabel("Depth exaggeration")
        self.depthExag = QSlider(Qt.Horizontal)
        self.depthExag.setMinimum(5)
        self.depthExag.setMaximum(60)
        self.depthExag.setValue(15)
        self.depthExag.setToolTip(
            "Soil depth is under a metre on terrain hundreds of metres tall.\n"
            "This scales the pins so depth differences are visible."
        )
        self.depthExagValue = QLabel("15% of terrain height")

        depth_layout.addWidget(exag_label)
        depth_layout.addWidget(self.depthExag)
        depth_layout.addWidget(self.depthExagValue)

        depth_group.setLayout(depth_layout)
        sidebar.addWidget(depth_group)

        # Undo/Redo group
        history_group = QGroupBox("History")
        history_layout = QHBoxLayout()
        self.btnUndo = QPushButton("Undo")
        self.btnRedo = QPushButton("Redo")
        history_layout.addWidget(self.btnUndo)
        history_layout.addWidget(self.btnRedo)
        history_group.setLayout(history_layout)
        sidebar.addWidget(history_group)

        #  Save / Load 
        file_group = QGroupBox("Save / Load")
        file_layout = QVBoxLayout()

        self.btnSave = QPushButton("Save Terrain")
        self.btnLoad = QPushButton("Load Terrain")

        file_layout.addWidget(self.btnSave)
        file_layout.addWidget(self.btnLoad)

        file_group.setLayout(file_layout)
        sidebar.addWidget(file_group)

        #  Help
        help_group = QGroupBox("Help")
        help_layout = QVBoxLayout()

        self.btnGuide = QPushButton("User Guide")
        self.btnGuide.setToolTip("Open the interactive user guide (F1)")
        help_layout.addWidget(self.btnGuide)

        help_group.setLayout(help_layout)
        sidebar.addWidget(help_group)

        self._guide_dialog = None

        # Push everything up
        sidebar.addStretch()

        # Sidebar widget
        sidebar_widget = QWidget()
        sidebar_widget.setLayout(sidebar)

        # Wrap the sidebar in a scroll area instead of giving it a fixed
        # width/height on its own. Previously, if the panel's natural
        # (readable) height didn't fit in the window, Qt would squeeze every
        # row down to fit rather than showing a scrollbar - that's what made
        # the Painting section unreadable. Now, if content doesn't fit, the
        # user scrolls the panel instead of the text getting crushed.
        sidebar_scroll = QScrollArea()
        sidebar_scroll.setWidget(sidebar_widget)
        sidebar_scroll.setWidgetResizable(True)
        sidebar_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sidebar_scroll.setFixedWidth(300)

        #  PyVista Viewport 
        self.renderer = Renderer(self)
        
        #  Main Layout 
        main_layout.addWidget(sidebar_scroll)
        main_layout.addWidget(self.renderer.interactor, 1)

        # Keep the window from being resized so short that even the
        # restructured panel would need to fight for space.
        self.setMinimumSize(1000, 650)

        #  Status Bar 
        self.statusBar().showMessage("Ready - Load or generate a terrain")

    # Connections

    def setup_connections(self):
        self.btnGenerate.clicked.connect(self.generate_terrain)
        self.btnReset.clicked.connect(self.reset_terrain)
        self.btnSave.clicked.connect(self.save_terrain)
        self.btnLoad.clicked.connect(self.load_terrain)
        self.btnUndo.clicked.connect(self.undo)
        self.btnRedo.clicked.connect(self.redo)
        self.btnGuide.clicked.connect(self.open_user_guide)
        QShortcut(QKeySequence("F1"), self, self.open_user_guide)

        self.sandSpin.valueChanged.connect(self._apply_custom_soil)
        self.siltSpin.valueChanged.connect(self._apply_custom_soil)
        self.claySpin.valueChanged.connect(self._apply_custom_soil)
        self.paintModeCombo.currentTextChanged.connect(self.change_paint_mode)
        self.effectCombo.currentTextChanged.connect(self.change_effect)
        self.depthModeCombo.currentTextChanged.connect(self.change_depth_mode)
        self.brushDepth.valueChanged.connect(self._on_brush_depth_changed)

        # These two were never wired up: the checkbox and slider existed and
        # looked interactive, but nothing called toggle_depth_view() or
        # change_depth_exaggeration() when they changed - clicking "Show bed
        # of nails" did nothing, and the terrain rendered see-through on
        # every load/generate regardless of the checkbox because the
        # renderer's default (show_depth=True) was never being overridden.
        self.chkDepth.toggled.connect(self.toggle_depth_view)
        self.depthExag.valueChanged.connect(self.change_depth_exaggeration)
        # Sync the slider's enabled state to the checkbox's actual state now
        # that toggling it does something.
        self.depthExag.setEnabled(self.chkDepth.isChecked())

    # Mouse Events (for Camera controls)

    def setup_mouse_events(self):
        """Connect mouse events to the plotter interactor."""
        # PyVista's interactor gives us mouse events via Qt
        self.renderer.interactor.installEventFilter(self)

    def open_user_guide(self):
        """Open the interactive user guide (non-modal, so it can stay open
        beside the app while the user follows along)."""
        if self._guide_dialog is None:
            self._guide_dialog = UserGuideDialog(self)
        self._guide_dialog.show()
        self._guide_dialog.raise_()
        self._guide_dialog.activateWindow()
    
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
        self.depthExagValue.setText(f"{value}% of terrain height")
        self.renderer.set_depth_exaggeration(value / 100.0)

    def eventFilter(self, obj, event):
        """Handle mouse events on the plotter."""
        if obj == self.renderer.interactor:
            event_type = event.type()
            # Use QEvent.Type constants (or the int constants)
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

        # Left-click painting
        if self.is_stroking:
            self._paint_at(event)
            return

        # Right-click camera rotation
        if self.is_orbiting and self.camera is not None:
            if not (event.buttons() & Qt.RightButton):
                self.is_orbiting=False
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

        elif event.button() == Qt.RightButton:
            self.is_orbiting = True
            self.last_mouse_x = event.position().x()
            self.last_mouse_y = event.position().y()

    def mouse_release_event(self, event):
        """Stop painting or camera rotation."""
        try:
            if event.button() == Qt.LeftButton:
                if self.is_stroking:
                    if self.brush_manager is not None:
                        self.brush_manager.end_stroke()
                    if self.raycast is not None:
                        self.raycast.update_elevation_cache() #refresh raycast variables
                    self.update_stats_panel()

            elif event.button() == Qt.RightButton:
                pass
        finally:
            
            if event.button() == Qt.LeftButton:
                self.is_stroking = False
            elif event.button() == Qt.RightButton:
                self.is_orbiting = False
            

    def wheel_event(self, event):
        """Handle scroll wheel: zoom."""
        if self.camera is not None:
            # QWheelEvent returns angleDelta in eighths of a degree
            delta = event.angleDelta().y() / 120  # Normalize to scroll steps
            self.camera.zoom(delta * 0.5)  # Zoom speed

    # Core Functions

    def generate_terrain(self):
        """
        Generate a simple terrain programmatically for testing.
        This creates a 50x50 grid with a simple hill.
        """
        self.statusBar().showMessage("Generating terrain...")

        try:
            # Create a falt 100x100 grid
            width = 100
            height = 100
            spacing = 1.0
            latitude = 0.0

            # Build a simple hill in the center
            import math
            elevations = []
            for row in range(height):
                row_values = []
                for col in range(width):
                    # Distance from center
                    dx = (col - width / 2) / (width / 2)
                    dy = (row - height / 2) / (height / 2)
                    # Simple Gaussian hill
                    elev = 5.0 * math.exp(-(dx*dx + dy*dy) * 2.0)
                    row_values.append(elev)
                elevations.append(row_values)

            # Create the Terrain object
            self.terrain = Terrain(width, height, spacing, latitude, elevations)

            # Set up renderer and camera
            self._setup_visuals()

            self.statusBar().showMessage(f"Terrain generated: {width}x{height}")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to generate terrain: {e}")
            self.statusBar().showMessage("Error generating terrain")

    def reset_terrain(self):
        """Reset the terrain (remove from view)."""
        
        # Remove the actor from the plotter
        self.renderer.clear_terrain()
        self.terrain = None
        self.raycast = None           
        self.brush_manager = None
        self.undo_manager = None
        self.statusBar().showMessage("Terrain Reset")
        self.update_stats_panel()

        
    def load_terrain(self):
        """Load a terrain from a .elv file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Terrain",
            "",
            "ELV Files (*.elv);;All Files (*)"
        )

        if not file_path:
            return

        self.statusBar().showMessage(f"Loading terrain from {os.path.basename(file_path)}...")

        try:
            # Use TerrainLoader to load the file
            self.terrain = TerrainLoader.load(file_path)

            # Set up renderer and camera
            self._setup_visuals()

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

    def _apply_custom_soil(self):
        sand, silt, clay = self.sandSpin.value(), self.siltSpin.value(), self.claySpin.value()
        total = sand + silt + clay
        self.soilSumLabel.setText(f"Sum: {total:.1f}%")

        if abs(total - 100.0) > 0.01:
            self.soilSumLabel.setStyleSheet("color: red;")
            return
        self.soilSumLabel.setStyleSheet("")

        if self.brush_manager is not None:
            norm_sand = sand / total
            norm_silt = silt / total
            norm_clay = clay / total
            self.brush_manager.set_custom_soil(norm_sand * 100, norm_silt * 100, norm_clay * 100)

    def change_paint_mode(self, mode: str):
        self.statusBar().showMessage(f"Paint mode: {mode}")
        is_soil = mode.lower() == "soil"
        self.soilWidget.setVisible(is_soil)
        self.depthWidget.setVisible(not is_soil)

        if self.brush_manager is not None:
            self.brush_manager.set_paint_mode(mode.lower())
        if self.renderer is not None:
            self.renderer.set_colour_mode(mode.lower()) 

    def change_effect(self, effect: str):
        if self.brush_manager is not None:
            self.brush_manager.set_effect(effect.lower())

    def change_depth_mode(self, mode: str):
        if self.brush_manager is not None:
            self.brush_manager.set_depth_mode(mode.lower())
            self._on_brush_depth_changed(self.brushDepth.value())

    def _on_brush_depth_changed(self, value: int):
        self.brushDepthValue.setText(str(value))
        if self.brush_manager is  None:
            return
        if self.depthModeCombo.currentText().lower() =="set":
            self.brush_manager.set_depth_value(value * DEPTH_VALUE_SCALE)
        else:
            self.brush_manager.set_depth_delta(value * DEPTH_DELTA_SCALE)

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
        self.brush_manager.set_depth_value(float(self.brushDepth.value()))
        
        # Update status
        self.statusBar().showMessage(   
            f"Terrain: {self.terrain.width}x{self.terrain.height}, "
            f"modified: {self.terrain.is_soil_modified}"
        )
    

    def _on_brush_size_changed(self, value: int):
        self.brushSizeValue.setText(str(value))
        if self.brush_manager is not None:
            self.brush_manager.set_size(value)

    # Keyboard Shortcuts

    def keyPressEvent(self, event):
        """Handle keyboard shortcuts."""
        # Undo and Redo keysequence: Undo = Ctrl + Z/Ctrl+Y and Redo = Shift + Ctrl + Z
        if event.matches(QKeySequence.Undo):
            self.undo()
        elif event.matches(QKeySequence.Redo):
            self.redo()

        # Reset camera
        elif event.key() == Qt.Key_R:
            if self.camera is not None:
                self.camera.reset()
                self.statusBar().showMessage("Camera reset")

        elif event.key() == Qt.Key_1:
            self.paintModeCombo.setCurrentText("Soil")
        elif event.key() == Qt.Key_2:
            self.paintModeCombo.setCurrentText("Depth")

        # Decrease brush size
        elif event.key() == Qt.Key_BracketLeft:
            new_size = max(1, self.brushSize.value() - 5)
            self.brushSize.setValue(new_size)

        # Increase brush size
        elif event.key() == Qt.Key_BracketRight:
            new_size = min(100, self.brushSize.value() + 5)
            self.brushSize.setValue(new_size)

        else:
            super().keyPressEvent(event)

    def update_stats_panel(self):
        if self.terrain is None:
            self.statsPanel.hide()
            return

        t = self.terrain
        elev = t.get_elevation_stats()
        soil = t.get_soil_stats()

        self.statsDimsLabel.setText(
            f"Size: {t.width} x {t.height}  |  Spacing: {t.spacing:.2f} m\n"
            f"Latitude: {t.latitude:.2f}°"
        )
        self.statsElevLabel.setText(
            f"Elevation: {elev['min']:.1f} – {elev['max']:.1f} m "
            f"(mean {elev['mean']:.1f} m)"
        )
        self.statsSoilLabel.setText(
            f"Soil mix (mean): sand {soil['sand']['mean']:.1f}%, "
            f"silt {soil['silt']['mean']:.1f}%, clay {soil['clay']['mean']:.1f}%"
        )
        self.statsDepthLabel.setText(
            f"Soil depth: {soil['depth']['min']:.2f} – {soil['depth']['max']:.2f} m "
            f"(mean {soil['depth']['mean']:.2f} m)"
        )
        self.statsModifiedLabel.setText(
            f"Modified: {'Yes' if t.is_soil_modified else 'No'}"
        )

        self.statsPanel.adjustSize()
        self.statsPanel.show()
        self._position_stats_panel()

    def _position_stats_panel(self):
        margin = 12
        self.statsPanel.move(
            self.centralWidget().width() - self.statsPanel.width() - margin,
            margin
        )

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_stats_panel()
        
    def undo(self):
        if self.undo_manager is None:
            return
        if self.undo_manager.undo():
            if self.raycast is not None:
                self.raycast.update_elevation_cache()
            self.statusBar().showMessage("Undo")
            self.update_stats_panel()
        else:
            self.statusBar().showMessage("Nothing to undo.")

    def redo(self):
        if self.undo_manager is None:
            return
        if self.undo_manager.redo():
            if self.raycast is not None:
                self.raycast.update_elevation_cache()
            self.statusBar().showMessage("Redo")
            self.update_stats_panel()
        else:
            self.statusBar().showMessage("Nothing to redo.")

def main():
    app = QApplication([])
    window = MainWindow()
    window.show()
    app.exec()


if __name__ == "__main__":
    main()