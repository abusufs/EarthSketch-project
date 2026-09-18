"""
widgets.py - Small reusable UI pieces for the EarthSketch 3D editor look.

CollapsibleBox: a titled, click-to-collapse section (like Blender's panel
headers), used so the sidebar can hold more tool groups without turning
into one long scroll of group boxes.

SoilSwatch: a small colour chip that mirrors the sand/silt/clay -> RGB
mapping used by Renderer._compute_face_colours, so the user sees the exact
colour their brush will paint before they click.
"""

import math

import numpy as np
from PySide6.QtCore import Qt, QPropertyAnimation, QEasingCurve, QPointF, Signal
from PySide6.QtGui import QImage, QPainter, QPolygonF, QPen, QColor
from PySide6.QtWidgets import (
    QWidget,
    QToolButton,
    QVBoxLayout,
    QFrame,
    QSizePolicy,
)

from ..core.SoilColours import blend_rgb, blend_rgb_grid


class CollapsibleBox(QWidget):
    """A titled section whose body can be expanded/collapsed by clicking the header."""

    def __init__(self, title: str = "", expanded: bool = True, parent=None) -> None:
        super().__init__(parent)

        self.toggle_button = QToolButton(self)
        self.toggle_button.setObjectName("sectionHeader")
        self.toggle_button.setText(title)
        self.toggle_button.setCheckable(True)
        self.toggle_button.setChecked(expanded)
        self.toggle_button.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.toggle_button.setArrowType(Qt.DownArrow if expanded else Qt.RightArrow)
        self.toggle_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.toggle_button.clicked.connect(self._on_toggled)

        self.content_area = QFrame(self)
        self.content_area.setFrameShape(QFrame.NoFrame)
        self.content_area.setMaximumHeight(16777215 if expanded else 0)
        self._content_layout = QVBoxLayout(self.content_area)
        self._content_layout.setContentsMargins(6, 6, 6, 6)

        outer = QVBoxLayout(self)
        outer.setSpacing(2)
        outer.setContentsMargins(0, 0, 0, 4)
        outer.addWidget(self.toggle_button)
        outer.addWidget(self.content_area)

        self._animation = QPropertyAnimation(self.content_area, b"maximumHeight", self)
        self._animation.setDuration(140)
        self._animation.setEasingCurve(QEasingCurve.OutCubic)

        self._expanded = expanded

    def add_widget(self, widget: QWidget) -> None:
        """Add a widget to the collapsible body, in order."""
        self._content_layout.addWidget(widget)

    def add_layout(self, layout) -> None:
        self._content_layout.addLayout(layout)

    def _on_toggled(self, checked: bool) -> None:
        self.toggle_button.setArrowType(Qt.DownArrow if checked else Qt.RightArrow)
        self._expanded = checked

        target_height = self._content_layout.sizeHint().height() + 12 if checked else 0
        self._animation.stop()
        self._animation.setStartValue(self.content_area.maximumHeight())
        self._animation.setEndValue(target_height)
        self._animation.start()


class SoilSwatch(QFrame):
    """
    Small colour chip previewing the currently selected soil blend, using the
    same sand=R / silt=G / clay=B mapping the 3D viewport paints with.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFixedSize(40, 40)
        self.setFrameShape(QFrame.NoFrame)
        self.set_ratios(50.0, 30.0, 20.0)

    def set_ratios(self, sand: float, silt: float, clay: float) -> None:
        r, g, b = blend_rgb(sand, silt, clay)
        self.setStyleSheet(
            f"background-color: rgb({r},{g},{b}); "
            "border-radius: 6px; border: 1px solid #181818;"
        )


class SoilTriangle(QWidget):
    """
    Ternary (barycentric) picker for sand/silt/clay composition.

    Click or drag anywhere inside the triangle to choose a blend. Because a
    point inside a triangle always has barycentric weights that sum to 1,
    whatever the user picks is *already* a valid 100%-sum composition -
    there's no invalid state to fix and no separate "does this add up to
    100" check needed.

    Vertices: Sand (bottom-left), Silt (bottom-right), Clay (top). The
    background is shaded with the same sand=R / silt=G / clay=B mapping the
    3D viewport uses, so the picker doubles as a colour reference.
    """

    compositionChanged = Signal(float, float, float)  # sand, silt, clay (0-100, sums to 100)

    MARGIN = 30

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMinimumSize(220, 200)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.setMouseTracking(False)

        self._sand, self._silt, self._clay = 50.0, 30.0, 20.0
        self._dragging = False
        self._bg_cache = None  # cached QImage background gradient, rebuilt on resize
        self._bg_cache_size = None

    # -- geometry ------------------------------------------------------

    def _vertices(self):
        """Return (sand, silt, clay) vertex points in widget coordinates."""
        w = self.width() - 2 * self.MARGIN
        h = self.height() - 2 * self.MARGIN
        if w <= 0 or h <= 0:
            return QPointF(0, 0), QPointF(0, 0), QPointF(0, 0)

        side = min(w, h * 2.0 / math.sqrt(3))
        tri_height = side * math.sqrt(3) / 2.0

        cx = self.width() / 2.0
        top_y = (self.height() - tri_height) / 2.0
        base_y = top_y + tri_height

        clay = QPointF(cx, top_y)
        sand = QPointF(cx - side / 2.0, base_y)
        silt = QPointF(cx + side / 2.0, base_y)
        return sand, silt, clay

    def _point_for(self, sand: float, silt: float, clay: float) -> QPointF:
        sand_v, silt_v, clay_v = self._vertices()
        a, b, c = sand / 100.0, silt / 100.0, clay / 100.0
        x = a * sand_v.x() + b * silt_v.x() + c * clay_v.x()
        y = a * sand_v.y() + b * silt_v.y() + c * clay_v.y()
        return QPointF(x, y)

    def _composition_for(self, point: QPointF):
        """Barycentric weights of `point` w.r.t. the (sand, silt, clay) vertices,
        clamped into the triangle so a drag outside it snaps to the nearest edge."""
        A, B, C = self._vertices()
        denom = (B.y() - C.y()) * (A.x() - C.x()) + (C.x() - B.x()) * (A.y() - C.y())
        if abs(denom) < 1e-9:
            return self._sand, self._silt, self._clay

        px, py = point.x(), point.y()
        a = ((B.y() - C.y()) * (px - C.x()) + (C.x() - B.x()) * (py - C.y())) / denom
        b = ((C.y() - A.y()) * (px - C.x()) + (A.x() - C.x()) * (py - C.y())) / denom
        c = 1.0 - a - b

        a, b, c = self._clamp(a, b, c)
        return a * 100.0, b * 100.0, c * 100.0

    @staticmethod
    def _clamp(a: float, b: float, c: float):
        """Clamp negative barycentric weights to 0 and renormalize to sum to 1."""
        a, b, c = max(a, 0.0), max(b, 0.0), max(c, 0.0)
        total = a + b + c
        if total < 1e-9:
            return 1.0 / 3, 1.0 / 3, 1.0 / 3
        return a / total, b / total, c / total

    # -- public API ------------------------------------------------------

    def set_composition(self, sand: float, silt: float, clay: float, emit: bool = False) -> None:
        """Programmatically set the picker's position (e.g. to a saved default)."""
        a, b, c = self._clamp(sand / 100.0, silt / 100.0, clay / 100.0)
        self._sand, self._silt, self._clay = a * 100.0, b * 100.0, c * 100.0
        self.update()
        if emit:
            self.compositionChanged.emit(self._sand, self._silt, self._clay)

    def composition(self):
        return self._sand, self._silt, self._clay

    # -- interaction ------------------------------------------------------

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._update_from_point(event.position())

    def mouseMoveEvent(self, event) -> None:
        if self._dragging:
            self._update_from_point(event.position())

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._dragging = False

    def _update_from_point(self, point) -> None:
        sand, silt, clay = self._composition_for(QPointF(point))
        self._sand, self._silt, self._clay = sand, silt, clay
        self.update()
        self.compositionChanged.emit(sand, silt, clay)

    # -- painting ------------------------------------------------------

    def resizeEvent(self, event) -> None:
        self._bg_cache = None
        super().resizeEvent(event)

    def _build_background(self) -> None:
        """
        Rasterize the sand=R / silt=G / clay=B gradient across the triangle
        into a cached QImage. Computed with numpy over the whole widget in
        one shot (rather than per-cell shapes) so it stays instant even
        while the widget is being resized.
        """
        w, h = self.width(), self.height()
        if w <= 0 or h <= 0:
            self._bg_cache = None
            return

        A, B, C = self._vertices()
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)

        denom = (B.y() - C.y()) * (A.x() - C.x()) + (C.x() - B.x()) * (A.y() - C.y())
        if abs(denom) < 1e-9:
            self._bg_cache = None
            return

        a = ((B.y() - C.y()) * (xx - C.x()) + (C.x() - B.x()) * (yy - C.y())) / denom
        b = ((C.y() - A.y()) * (xx - C.x()) + (A.x() - C.x()) * (yy - C.y())) / denom
        c = 1.0 - a - b

        inside = (a >= -0.005) & (b >= -0.005) & (c >= -0.005)

        # Same natural earth-tone blend used by the swatch and the 3D
        # terrain, so the picker's colours mean the same thing everywhere.
        a_c, b_c, c_c = np.clip(a, 0.0, 1.0), np.clip(b, 0.0, 1.0), np.clip(c, 0.0, 1.0)
        rgb = blend_rgb_grid(a_c * 100.0, b_c * 100.0, c_c * 100.0)
        rgba = np.empty((h, w, 4), dtype=np.uint8)
        rgba[..., :3] = (rgb * 255).astype(np.uint8)
        rgba[..., 3] = np.where(inside, 255, 0).astype(np.uint8)
        rgba = np.ascontiguousarray(rgba)

        image = QImage(rgba.data, w, h, w * 4, QImage.Format_RGBA8888)
        self._bg_cache = image.copy()  # detach from the numpy buffer
        self._bg_cache_size = (w, h)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        if self._bg_cache is None or self._bg_cache_size != (self.width(), self.height()):
            self._build_background()
        if self._bg_cache is not None:
            painter.drawImage(0, 0, self._bg_cache)

        sand_v, silt_v, clay_v = self._vertices()

        pen = QPen(QColor("#181818"))
        pen.setWidthF(1.5)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawPolygon(QPolygonF([sand_v, silt_v, clay_v]))

        # Vertex labels
        label_pen = QPen(QColor("#dcdcdc"))
        painter.setPen(label_pen)
        font = painter.font()
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(sand_v.x() - 40, sand_v.y() + 20, 80, 16, Qt.AlignHCenter, "Sand")
        painter.drawText(silt_v.x() - 40, silt_v.y() + 20, 80, 16, Qt.AlignHCenter, "Silt")
        painter.drawText(clay_v.x() - 40, clay_v.y() - 22, 80, 16, Qt.AlignHCenter, "Clay")

        # Marker at the current composition
        marker = self._point_for(self._sand, self._silt, self._clay)
        painter.setPen(QPen(QColor("#141414"), 2))
        painter.setBrush(QColor("#ffffff"))
        painter.drawEllipse(marker, 7, 7)
        inner = QColor(*blend_rgb(self._sand, self._silt, self._clay))
        painter.setPen(Qt.NoPen)
        painter.setBrush(inner)
        painter.drawEllipse(marker, 4.5, 4.5)
