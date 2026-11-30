"""Event models used by algorithms to communicate with the UI.

Only a minimal set is needed for the maze generator at this stage.  Each
``Event`` is a lightweight ``@dataclass`` that the visualiser can consume and
animate.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

Coord = Tuple[int, int]


@dataclass(frozen=True)
class MazeCellVisit:
    """Event emitted when the generator visits a cell during generation."""

    coord: Coord


@dataclass(frozen=True)
class MazeWallRemoved:
    """Event emitted when a wall between two adjacent cells is removed."""

    a: Coord
    b: Coord


@dataclass(frozen=True)
class MazeBacktrack:
    """Event emitted when the algorithm backtracks to a previous cell."""

    coord: Coord
