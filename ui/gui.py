"""
This class was made to store 'dummy' application code while experimenting with 
Qt for creating a UI for EarthSketch3D.

"""

import sys
import random
from PySide6.QtWidgets import  (
    QWidget, 
    QApplication, 
    QPushButton, 
    QVBoxLayout, 
    QLabel, 
    QPushButton, 
    QLineEdit
)

from PySide6.QtCore import (Slot, Qt)

class Gui(QWidget):
    def __init__(self):
        super().__init__()

        self.names = ["Abu", "Zakes", "Zaafir", "James"]

        # Creating components: (Grouped based on relationships)
        self.btnNames = QPushButton("Generate random name")
        self.lblText = QLabel("DUMMY APP", alignment=Qt.AlignCenter)

        self.btnClear = QPushButton("Display Soil")
        self.ledSoilType= QLineEdit()


        # Adding components to application window:
        self.layout = QVBoxLayout(self)
        self.layout.addWidget(self.lblText)
        self.layout.addWidget(self.btnNames)
        self.layout.addWidget(self.ledSoilType)
        self.layout.addWidget(self.btnClear)

        # Connecting component events/signals to functions:
        self.btnNames.clicked.connect(self.get_random_name)
        self.btnClear.clicked.connect(self.show_soil)

    @Slot() # Tells the program this function can be connected to an event/signal
    def get_random_name(self):
        self.lblText.setText(random.choice(self.names))



    @Slot() 
    def show_soil(self):
        self.lblText.setText(self.ledSoilType.text())
        self.ledSoilType.clear


if __name__=='__main__':
    app = QApplication([])

    window = Gui()
    window.resize(800, 600)
    window.show()

    sys.exit(app.exec())
