"""Maze data structures.

Provides a `Cell` class representing a single grid cell with four walls and a
`MazeGrid` class that holds a rectangular grid of cells and utility methods for
manipulating walls and querying neighbours.

The implementation is deliberately lightweight and contains no pygame
dependencies – it lives in the ``core.data_structures`` package as per the
project architecture.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Tuple, Iterable

# Type alias for coordinate pair (row, col)
Coord = Tuple[int, int]


@dataclass
class Cell:
    """A single cell in the maze grid.

    Attributes
    ----------
    row, col : int
        Position of the cell in the grid.
    walls : dict[str, bool]
        Presence of walls on each side. Keys are ``"top"``, ``"right"``,
        ``"bottom"`` and ``"left"``. ``True`` means the wall exists.
    """

    row: int
    col: int
    walls: dict[str, bool] = field(default_factory=lambda: {
        "top": True,
        "right": True,
        "bottom": True,
        "left": True,
    })

    def __repr__(self) -> str:
        return f"Cell({self.row}, {self.col})"

    def has_wall(self, direction: str) -> bool:
        """Return whether the wall in ``direction`` exists.

        ``direction`` must be one of ``"top"``, ``"right"``, ``"bottom"`` or
        ``"left"``.
        """
        return self.walls[direction]

    def remove_wall(self, direction: str) -> None:
        """Remove the wall in ``direction`` (set to ``False``)."""
        self.walls[direction] = False

    def add_wall(self, direction: str) -> None:
        """Add a wall in ``direction`` (set to ``True``)."""
        self.walls[direction] = True


class MazeGrid:
    """Rectangular maze grid storing ``Cell`` objects.

    Parameters
    ----------
    rows, cols : int
        Number of rows and columns in the grid.
    """

    def __init__(self, rows: int, cols: int) -> None:
        if rows <= 0 or cols <= 0:
            raise ValueError("Maze dimensions must be positive integers")
        self.rows: int = rows
        self.cols: int = cols
        # Create a 2‑D list of Cell objects
        self._grid: List[List[Cell]] = [
            [Cell(r, c) for c in range(cols)] for r in range(rows)
        ]

    # ---------------------------------------------------------------------
    # Basic helpers
    # ---------------------------------------------------------------------
    def cell_at(self, coord: Coord) -> Cell:
        """Return the ``Cell`` at ``coord`` (row, col)."""
        row, col = coord
        return self._grid[row][col]

    def in_bounds(self, coord: Coord) -> bool:
        """Return ``True`` if ``coord`` lies inside the grid bounds."""
        row, col = coord
        return 0 <= row < self.rows and 0 <= col < self.cols

    # ---------------------------------------------------------------------
    # Neighbour handling
    # ---------------------------------------------------------------------
    _DIRS = [
        ("top", (-1, 0)),
        ("right", (0, 1)),
        ("bottom", (1, 0)),
        ("left", (0, -1)),
    ]

    def neighbours(self, coord: Coord) -> List[Tuple[str, Coord]]:
        """Return a list of ``(direction, neighbour_coord)`` tuples for valid
        neighbours of ``coord``.
        """
        result: List[Tuple[str, Coord]] = []
        for direction, (dr, dc) in self._DIRS:
            nr, nc = coord[0] + dr, coord[1] + dc
            if self.in_bounds((nr, nc)):
                result.append((direction, (nr, nc)))
        return result

    def opposite(self, direction: str) -> str:
        """Return the opposite direction string.

        ``"top"`` ↔ ``"bottom"`` and ``"right"`` ↔ ``"left"``.
        """
        opposites = {"top": "bottom", "bottom": "top", "right": "left", "left": "right"}
        return opposites[direction]

    # ---------------------------------------------------------------------
    # Wall manipulation
    # ---------------------------------------------------------------------
    def remove_wall_between(self, a: Coord, b: Coord) -> None:
        """Remove the wall between adjacent cells ``a`` and ``b``.

        Raises ``ValueError`` if the cells are not adjacent.
        """
        if not (self.in_bounds(a) and self.in_bounds(b)):
            raise ValueError("Coordinates out of bounds")
        ar, ac = a
        br, bc = b
        dr, dc = br - ar, bc - ac
        # Determine direction from a to b
        direction = None
        if dr == -1 and dc == 0:
            direction = "top"
        elif dr == 1 and dc == 0:
            direction = "bottom"
        elif dr == 0 and dc == 1:
            direction = "right"
        elif dr == 0 and dc == -1:
            direction = "left"
        else:
            raise ValueError("Cells are not adjacent")
        opp = self.opposite(direction)
        self.cell_at(a).remove_wall(direction)
        self.cell_at(b).remove_wall(opp)

    def are_connected(self, a: Coord, b: Coord) -> bool:
        """Return ``True`` if there is no wall separating ``a`` and ``b``.

        Cells must be adjacent; otherwise ``False`` is returned.
        """
        if not (self.in_bounds(a) and self.in_bounds(b)):
            return False
        ar, ac = a
        br, bc = b
        dr, dc = br - ar, bc - ac
        if dr == -1 and dc == 0:
            return not self.cell_at(a).has_wall("top")
        if dr == 1 and dc == 0:
            return not self.cell_at(a).has_wall("bottom")
        if dr == 0 and dc == -1:
            return not self.cell_at(a).has_wall("left")
        if dr == 0 and dc == 1:
            return not self.cell_at(a).has_wall("right")
        return False

    def reset(self) -> None:
        """Reset all cells to have all four walls (useful for regeneration)."""
        for row in self._grid:
            for cell in row:
                cell.walls = {"top": True, "right": True, "bottom": True, "left": True}

    # ---------------------------------------------------------------------
    # Utility for debugging / tests
    # ---------------------------------------------------------------------
    def all_cells(self) -> Iterable[Cell]:
        """Yield every ``Cell`` in row‑major order."""
        for row in self._grid:
            for cell in row:
                yield cell

    # ---------------------------------------------------------------------
    # Accessible neighbour retrieval (used by the generator)
    # ---------------------------------------------------------------------
    def accessible_neighbours(self, coord: Coord) -> List[Coord]:
        """Return neighbour coordinates that are reachable from ``coord``
        (i.e., the wall between them has been removed).
        """
        result: List[Coord] = []
        for direction, ncoord in self.neighbours(coord):
            if not self.cell_at(coord).has_wall(direction):
                result.append(ncoord)
        return result

    # ---------------------------------------------------------------------
    # String representation (useful for debugging)
    # ---------------------------------------------------------------------
    def __str__(self) -> str:
        rows = []
        for r in range(self.rows):
            top = ""
            middle = ""
            for c in range(self.cols):
                cell = self._grid[r][c]
                top += "+" + ("---" if cell.walls["top"] else "   ")
                middle += ("|" if cell.walls["left"] else " ") + "   "
            top += "+"
            middle += "|" if self._grid[r][-1].walls["right"] else " "
            rows.append(top)
            rows.append(middle)
        # bottom line
        bottom = "+" + "---+" * self.cols
        rows.append(bottom)
        return "\n".join(rows)
