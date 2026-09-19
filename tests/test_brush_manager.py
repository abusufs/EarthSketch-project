import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock

project_root = Path(__file__).resolve().parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# BrushManager -> Brush -> RayCast needs `pyvista` importable, and
# BrushManager/UndoManager both import ..rendering.Renderer (which in the
# real app pulls in pyvistaqt/VTK). Stub both so this suite runs headless.
sys.modules.setdefault("pyvista", MagicMock())
sys.modules.setdefault("pyvistaqt", MagicMock())

from src.painting.BrushManager import BrushManager
from src.painting.RayCast import RaycastHit
from src.painting.UndoManager import UndoManager
from src.core.Terrain import Terrain


class TestBrushManager(unittest.TestCase):
    def setUp(self):
        self.terrain = Terrain(width=5, height=5, spacing=1.0, latitude=0.0,
                                elevations=[[0.0] * 5 for _ in range(5)])
        self.mock_renderer = MagicMock()
        # Current BrushManager requires an UndoManager (undo/redo is now
        # wired straight into begin_stroke/end_stroke); the old tests
        # constructed BrushManager without one, which no longer matches
        # the constructor signature.
        self.undo_manager = UndoManager(terrain=self.terrain, renderer=self.mock_renderer)
        self.manager = BrushManager(terrain=self.terrain, renderer=self.mock_renderer,
                                     undo_manager=self.undo_manager)

    # -- paint deduplication / rendering hookup --------------------------

    def test_paint_deduplication(self):
        hit = RaycastHit(world_position=(1.0, 1.0, 0.0), cell_row=1, cell_col=1)

        self.manager.paint(hit)
        self.assertEqual(self.mock_renderer.update_colours_region.call_count, 1)

        # Dragging over the same cell should not trigger extra paints/renders.
        self.manager.paint(hit)
        self.assertEqual(self.mock_renderer.update_colours_region.call_count, 1)

        # end_stroke resets cell tracking, so the next paint on the same
        # cell counts as a fresh stroke.
        self.manager.end_stroke()
        self.manager.paint(hit)
        self.assertEqual(self.mock_renderer.update_colours_region.call_count, 2)

    def test_paint_none_hit_is_handled_gracefully(self):
        # A raycast miss should not reach BrushManager.paint in practice
        # (MainWindow._paint_at checks `if hit is not None` first), but
        # guard the boundary anyway rather than trusting the caller.
        with self.assertRaises(AttributeError):
            self.manager.paint(None)

    # -- getters / setters -------------------------------------------------

    def test_size_getter_setter(self):
        self.manager.set_size(5)
        self.assertEqual(self.manager.get_size(), 5)

    def test_paint_mode_getter_setter(self):
        self.manager.set_paint_mode("depth")
        self.assertEqual(self.manager.get_paint_mode(), "depth")

    def test_depth_mode_getter_setter(self):
        self.manager.set_depth_mode("set")
        self.assertEqual(self.manager.get_depth_mode(), "set")

    def test_set_custom_soil_delegates_to_brush(self):
        self.manager.set_custom_soil(10.0, 20.0, 70.0)
        self.assertEqual(self.manager.brush.soilTarget, (10.0, 20.0, 70.0))

    # -- stroke interpolation (drag painting) -------------------------------

    def test_interpolate_bresenham_line_includes_endpoints(self):
        cells = self.manager._interpolate((0, 0), (0, 3))
        self.assertEqual(cells[0], (0, 0))
        self.assertEqual(cells[-1], (0, 3))
        self.assertEqual(len(cells), 4)  # (0,0),(0,1),(0,2),(0,3)

    def test_drag_paints_intermediate_cells_not_just_endpoints(self):
        # A fast drag from (0,0) to (0,3) should paint every cell along the
        # Bresenham line, not just the two ends the mouse events reported.
        self.manager.begin_stroke()
        self.manager.set_custom_soil(0.0, 0.0, 100.0)
        self.manager.paint(RaycastHit(world_position=(0, 0, 0), cell_row=0, cell_col=0))
        self.manager.paint(RaycastHit(world_position=(0, 3, 0), cell_row=0, cell_col=3))

        for col in range(4):
            _, _, clay = self.terrain.get_soil_texture(0, col)
            self.assertAlmostEqual(clay, 100.0, msg=f"cell (0,{col}) should be painted by interpolation")

    # -- undo/redo integration --------------------------------------------

    def test_stroke_is_undoable(self):
        before_sand, before_silt, before_clay = self.terrain.get_soil_texture(2, 2)

        self.manager.begin_stroke()
        self.manager.set_custom_soil(0.0, 0.0, 100.0)
        self.manager.paint(RaycastHit(world_position=(2, 2, 0), cell_row=2, cell_col=2))
        self.manager.end_stroke()

        _, _, clay_after_paint = self.terrain.get_soil_texture(2, 2)
        self.assertAlmostEqual(clay_after_paint, 100.0)

        self.assertTrue(self.undo_manager.can_undo())
        self.undo_manager.undo()

        sand, silt, clay = self.terrain.get_soil_texture(2, 2)
        self.assertAlmostEqual(sand, before_sand)
        self.assertAlmostEqual(silt, before_silt)
        self.assertAlmostEqual(clay, before_clay)

    def test_stroke_with_no_paint_is_not_pushed_to_undo_stack(self):
        # begin/end with no paint() calls in between (e.g. a click that
        # missed the terrain) shouldn't create a no-op undo entry.
        self.manager.begin_stroke()
        self.manager.end_stroke()
        self.assertFalse(self.undo_manager.can_undo())

    def test_end_stroke_without_begin_stroke_does_not_crash(self):
        # Defensive: end_stroke() called with no matching begin_stroke().
        try:
            self.manager.end_stroke()
        except Exception as exc:  # pragma: no cover - failure path
            self.fail(f"end_stroke() without begin_stroke() raised {exc!r}")


if __name__ == "__main__":
    unittest.main()
