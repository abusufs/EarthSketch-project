"""
theme.py - Central place for EarthSketch 3D's dark "editor" look.
"""

# Palette - loosely modelled on Blender/Unreal editor chrome.
BG_WINDOW = "#242424"
BG_PANEL = "#2d2d2d"
BG_PANEL_ALT = "#333333"
BG_INPUT = "#3a3a3a"
BG_INPUT_HOVER = "#454545"
BORDER = "#181818"
BORDER_LIGHT = "#454545"
TEXT = "#dcdcdc"
TEXT_DIM = "#9a9a9a"
ACCENT = "#e8792d"        # Blender-orange
ACCENT_HOVER = "#f28d47"
ACCENT_PRESSED = "#c9611c"

STYLESHEET = f"""
QMainWindow, QDialog {{
    background-color: {BG_WINDOW};
}}

QWidget {{
    background-color: transparent;
    color: {TEXT};
    font-size: 12px;
}}

/* ---------- Toolbar ---------- */
QToolBar {{
    background-color: {BG_PANEL};
    border-bottom: 1px solid {BORDER};
    spacing: 4px;
    padding: 4px;
}}
QToolBar QToolButton {{
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 4px;
    padding: 5px 10px;
    color: {TEXT};
}}
QToolBar QToolButton:hover {{
    background-color: {BG_INPUT_HOVER};
    border: 1px solid {BORDER_LIGHT};
}}
QToolBar QToolButton:pressed {{
    background-color: {ACCENT_PRESSED};
}}
QToolBar::separator {{
    background-color: {BORDER_LIGHT};
    width: 1px;
    margin: 4px 6px;
}}

/* ---------- Dock panels ---------- */
QDockWidget {{
    color: {TEXT};
    titlebar-close-icon: none;
    titlebar-normal-icon: none;
}}
QDockWidget::title {{
    background-color: {BG_PANEL_ALT};
    padding: 6px 8px;
    border-bottom: 1px solid {BORDER};
    font-weight: bold;
}}

/* ---------- Tabs ---------- */
QTabWidget::pane {{
    border: 1px solid {BORDER};
    background-color: {BG_PANEL};
    top: -1px;
}}
QTabBar::tab {{
    background-color: {BG_PANEL_ALT};
    color: {TEXT_DIM};
    padding: 6px 14px;
    border: 1px solid {BORDER};
    border-bottom: none;
}}
QTabBar::tab:selected {{
    background-color: {BG_PANEL};
    color: {TEXT};
    border-top: 2px solid {ACCENT};
}}
QTabBar::tab:hover:!selected {{
    color: {TEXT};
}}

/* ---------- Collapsible section headers ---------- */
QToolButton#sectionHeader {{
    background-color: {BG_PANEL_ALT};
    border: 1px solid {BORDER};
    border-radius: 3px;
    padding: 6px 8px;
    text-align: left;
    font-weight: bold;
    color: {TEXT};
}}
QToolButton#sectionHeader:hover {{
    background-color: {BG_INPUT_HOVER};
}}

/* ---------- Group boxes (used inside sections) ---------- */
QGroupBox {{
    background-color: {BG_PANEL};
    border: 1px solid {BORDER};
    border-radius: 4px;
    margin-top: 10px;
    padding-top: 6px;
    font-weight: bold;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 8px;
    padding: 0 4px;
    color: {TEXT_DIM};
}}

/* ---------- Buttons ---------- */
QPushButton {{
    background-color: {BG_INPUT};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 4px;
    padding: 6px 12px;
    color: {TEXT};
}}
QPushButton:hover {{
    background-color: {BG_INPUT_HOVER};
    border-color: {ACCENT};
}}
QPushButton:pressed {{
    background-color: {ACCENT_PRESSED};
    color: white;
}}
QPushButton#primaryAction {{
    background-color: {ACCENT};
    border: 1px solid {ACCENT_PRESSED};
    color: #1a1a1a;
    font-weight: bold;
}}
QPushButton#primaryAction:hover {{
    background-color: {ACCENT_HOVER};
}}

/* ---------- Inputs ---------- */
QComboBox, QDoubleSpinBox, QSpinBox, QLineEdit {{
    background-color: {BG_INPUT};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 3px;
    padding: 3px 6px;
    color: {TEXT};
}}
QComboBox:hover, QDoubleSpinBox:hover, QSpinBox:hover, QLineEdit:hover {{
    border-color: {ACCENT};
}}
QComboBox::drop-down {{
    border: none;
    width: 18px;
}}
QComboBox QAbstractItemView {{
    background-color: {BG_INPUT};
    color: {TEXT};
    selection-background-color: {ACCENT};
    selection-color: #1a1a1a;
    outline: none;
}}

/* ---------- Sliders ---------- */
QSlider::groove:horizontal {{
    height: 4px;
    background: {BG_INPUT};
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background: {ACCENT};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {TEXT};
    border: 1px solid {BORDER};
    width: 14px;
    margin: -6px 0;
    border-radius: 7px;
}}
QSlider::handle:horizontal:hover {{
    background: {ACCENT_HOVER};
}}

/* ---------- Labels ---------- */
QLabel {{
    color: {TEXT};
    background-color: transparent;
}}
QLabel#panelTitle {{
    font-size: 16px;
    font-weight: bold;
    color: {TEXT};
    padding: 4px 0px;
}}
QLabel#panelSubtitle {{
    color: {TEXT_DIM};
    padding-bottom: 6px;
}}
QLabel#statValue {{
    color: {ACCENT};
    font-weight: bold;
}}

/* ---------- Status bar ---------- */
QStatusBar {{
    background-color: {BG_PANEL};
    border-top: 1px solid {BORDER};
    color: {TEXT_DIM};
}}

/* ---------- Scrollbars ---------- */
QScrollBar:vertical {{
    background: {BG_PANEL};
    width: 12px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {BG_INPUT_HOVER};
    border-radius: 5px;
    min-height: 24px;
}}
QScrollBar::handle:vertical:hover {{
    background: {ACCENT};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

/* ---------- List widget (User Guide topics) ---------- */
QListWidget {{
    background-color: {BG_PANEL};
    border: 1px solid {BORDER};
    color: {TEXT};
}}
QListWidget::item {{
    padding: 6px;
}}
QListWidget::item:selected {{
    background-color: {ACCENT};
    color: #1a1a1a;
}}

QTextBrowser {{
    background-color: {BG_PANEL};
    border: 1px solid {BORDER};
    color: {TEXT};
}}
"""
