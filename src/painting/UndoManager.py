"""
Tracks undo/redo history for brush strokes.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple
from ..core.Terrain import Terrain
from ..rendering.Renderer import Renderer

SoilTuple = Tuple[float, float, float]  # (sand, silt, clay)


@dataclass
class PaintAction:
    """
    One undoable unit of work — a full brush stroke, mouse-down to mouse-up.
    Stores the FIRST 'before' value seen per cell (so repainting the same
    cell mid-stroke doesn't lose the true pre-stroke value) and the LATEST
    'after' value.
    """
    before: Dict[Tuple[int, int], SoilTuple] = field(default_factory=dict)
    after: Dict[Tuple[int, int], SoilTuple] = field(default_factory=dict)

    def add_records(self, records: List[Tuple[int, int, SoilTuple, SoilTuple]]) -> None:
        for row, col, before_val, after_val in records:
            key = (row, col)
            if key not in self.before:
                self.before[key] = before_val
            self.after[key] = after_val

    def is_empty(self) -> bool:
        return len(self.before) == 0


class UndoManager:
    """
    Bounded undo/redo history of PaintActions. Operates directly on the
    Terrain's soil grids and asks the Renderer to refresh only the region
    that changed.
    """

    def __init__(self, terrain: Terrain, renderer: Renderer, max_history: int = 100):
        self.terrain = terrain
        self.renderer = renderer
        self.max_history = max_history
        self._undo_stack: List[PaintAction] = []
        self._redo_stack: List[PaintAction] = []

    def push(self, action: PaintAction) -> None:
        if action.is_empty():
            return
        self._undo_stack.append(action)
        if len(self._undo_stack) > self.max_history:
            self._undo_stack.pop(0)
        self._redo_stack.clear()  # new action invalidates redo history

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        action = self._undo_stack.pop()
        self._apply(action.before)
        self._redo_stack.append(action)
        return True

    def redo(self) -> bool:
        if not self._redo_stack:
            return False
        action = self._redo_stack.pop()
        self._apply(action.after)
        self._undo_stack.append(action)
        return True

    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0

    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0

    def clear(self) -> None:
        self._undo_stack.clear()
        self._redo_stack.clear()

    def _apply(self, snapshots: Dict[Tuple[int, int], SoilTuple]) -> None:
        if not snapshots:
            return
        for (row, col), (sand, silt, clay) in snapshots.items():
            self.terrain.sand[row][col] = sand
            self.terrain.silt[row][col] = silt
            self.terrain.clay[row][col] = clay
        self.terrain.is_soil_modified = True

        rows = [r for r, _ in snapshots]
        cols = [c for _, c in snapshots]
        row_min, row_max = min(rows), max(rows) + 1
        col_min, col_max = min(cols), max(cols) + 1
        self.renderer.update_colours_region(row_min, row_max, col_min, col_max)