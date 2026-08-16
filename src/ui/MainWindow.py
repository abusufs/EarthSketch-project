from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QPushButton,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
    QGroupBox,
    QLineEdit,
    QSlider,
    QComboBox,
)
from PySide6.QtCore import Qt
from pyvistaqt import QtInteractor


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Earth Sketch 3D")
        self.resize(1200, 800)

        self.setup_ui()

    def setup_ui(self):
        # --------------------------------------------------
        # Main widget
        # --------------------------------------------------

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)

        # --------------------------------------------------
        # Left sidebar
        # --------------------------------------------------

        sidebar = QVBoxLayout()

        title = QLabel("Earth Sketch 3D")
        title.setStyleSheet(
            "font-size: 24px; font-weight: bold;"
        )

        subtitle = QLabel("Terrain Editor")

        sidebar.addWidget(title)
        sidebar.addWidget(subtitle)

        # --------------------------------------------------
        # Painting options
        # --------------------------------------------------

        paint_group = QGroupBox("Painting")

        paint_layout = QVBoxLayout()

        # Tool selection
        tool_label = QLabel("Tool")

        self.toolCombo = QComboBox()
        self.toolCombo.addItems([
            "Raise",
            "Lower",
            "Smooth",
            "Flatten",
        ])

        paint_layout.addWidget(tool_label)
        paint_layout.addWidget(self.toolCombo)

        # Brush size
        brush_size_label = QLabel("Brush Size")

        self.brushSize = QSlider(Qt.Horizontal)
        self.brushSize.setMinimum(1)
        self.brushSize.setMaximum(100)
        self.brushSize.setValue(25)

        self.brushSizeValue = QLabel("25")

        self.brushSize.valueChanged.connect(
            lambda value: self.brushSizeValue.setText(str(value))
        )

        paint_layout.addWidget(brush_size_label)
        paint_layout.addWidget(self.brushSize)
        paint_layout.addWidget(self.brushSizeValue)

        # Brush strength
        strength_label = QLabel("Brush Strength")

        self.brushStrength = QSlider(Qt.Horizontal)
        self.brushStrength.setMinimum(1)
        self.brushStrength.setMaximum(100)
        self.brushStrength.setValue(50)

        self.brushStrengthValue = QLabel("50")

        self.brushStrength.valueChanged.connect(
            lambda value: self.brushStrengthValue.setText(str(value))
        )

        paint_layout.addWidget(strength_label)
        paint_layout.addWidget(self.brushStrength)
        paint_layout.addWidget(self.brushStrengthValue)

        paint_group.setLayout(paint_layout)

        sidebar.addWidget(paint_group)

        # --------------------------------------------------
        # Terrain controls
        # --------------------------------------------------

        terrain_group = QGroupBox("Terrain")

        terrain_layout = QVBoxLayout()

        self.btnGenerate = QPushButton("Generate New Terrain")
        self.btnReset = QPushButton("Reset Terrain")

        terrain_layout.addWidget(self.btnGenerate)
        terrain_layout.addWidget(self.btnReset)

        terrain_group.setLayout(terrain_layout)

        sidebar.addWidget(terrain_group)

        # --------------------------------------------------
        # Terrain name
        # --------------------------------------------------

        name_group = QGroupBox("Terrain Name")

        name_layout = QVBoxLayout()

        self.nameInput = QLineEdit()
        self.nameInput.setPlaceholderText(
            "Enter terrain name..."
        )

        name_layout.addWidget(self.nameInput)

        name_group.setLayout(name_layout)

        sidebar.addWidget(name_group)

        # --------------------------------------------------
        # Save / Load
        # --------------------------------------------------

        file_group = QGroupBox("Save / Load")

        file_layout = QVBoxLayout()

        self.btnSave = QPushButton("Save Terrain")
        self.btnLoad = QPushButton("Load Terrain")

        file_layout.addWidget(self.btnSave)
        file_layout.addWidget(self.btnLoad)

        file_group.setLayout(file_layout)

        sidebar.addWidget(file_group)

        # Push controls toward the top
        sidebar.addStretch()

        # Sidebar widget
        sidebar_widget = QWidget()
        sidebar_widget.setLayout(sidebar)
        sidebar_widget.setFixedWidth(280)

        # --------------------------------------------------
        # PyVista viewport
        # --------------------------------------------------

        self.plotter = QtInteractor(self)

        # --------------------------------------------------
        # Main layout
        # --------------------------------------------------

        main_layout.addWidget(sidebar_widget)
        main_layout.addWidget(
            self.plotter.interactor,
            1
        )

        # --------------------------------------------------
        # Connections
        # --------------------------------------------------

        self.btnGenerate.clicked.connect(
            self.generate_terrain
        )

        self.btnReset.clicked.connect(
            self.reset_terrain
        )

        self.btnSave.clicked.connect(
            self.save_terrain
        )

        self.btnLoad.clicked.connect(
            self.load_terrain
        )

        self.toolCombo.currentTextChanged.connect(
            self.change_tool
        )

        # --------------------------------------------------
        # Status bar
        # --------------------------------------------------

        self.statusBar().showMessage("Ready")

    # ------------------------------------------------------
    # Functions
    # ------------------------------------------------------

    def generate_terrain(self):
        self.statusBar().showMessage(
            "Generating terrain..."
        )

        # PyVista terrain generation will go here

        self.statusBar().showMessage(
            "Terrain generated"
        )

    def reset_terrain(self):
        self.statusBar().showMessage(
            "Terrain reset"
        )

        # Reset terrain here

    def save_terrain(self):
        self.statusBar().showMessage(
            "Terrain saved"
        )

    def load_terrain(self):
        self.statusBar().showMessage(
            "Terrain loaded"
        )

    def change_tool(self, tool):
        self.statusBar().showMessage(
            f"Selected tool: {tool}"
        )


def main():
    app = QApplication([])

    window = MainWindow()
    window.show()

    app.exec()


if __name__ == "__main__":
    main()