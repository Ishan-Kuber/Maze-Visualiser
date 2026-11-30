"""Recursive Backtracking DFS maze generator.

The generator yields lightweight event objects defined in ``core.models.events``
so that a future visualiser can animate the algorithm step‑by‑step.

The algorithm works on a :class:`~cp_new.core.data_structures.maze.MazeGrid`
instance.  It uses the shared Stack implementation (LIFO) to avoid recursion depth limits
and to keep the implementation easy to follow for students.
"""

from __future__ import annotations

import random
from typing import Iterator

from ..data_structures.maze import MazeGrid, Coord
from ..data_structures.stack import Stack
from ..models.events import MazeCellVisit, MazeWallRemoved, MazeBacktrack


def generate_maze(grid: MazeGrid, start: Coord) -> Iterator[object]:
    """Yield events while generating a maze using recursive backtracking.

    Parameters
    ----------
    grid : MazeGrid
        The maze grid to carve passages in.  It must be initialised with all
        walls intact.
    start : Coord
        Starting cell coordinates (row, column).  Must be a valid coordinate.

    Yields
    ------
    MazeCellVisit
        When a cell becomes the current focus.
    MazeWallRemoved
        When a wall between the current cell and a chosen neighbour is removed.
    MazeBacktrack
        When the algorithm backtracks to the previous cell because the current
        one has no unvisited neighbours.
    """
    if not grid.in_bounds(start):
        raise ValueError("Start coordinate out of bounds")

    visited: set[Coord] = set()
    stack: Stack[Coord] = Stack()

    current = start
    visited.add(current)
    stack.push(current)
    yield MazeCellVisit(coord=current)

    while not stack.is_empty():
        # Look for unvisited neighbours of the current cell
        neighbours = [
            ncoord
            for _, ncoord in grid.neighbours(current)
            if ncoord not in visited
        ]
        if neighbours:
            # Choose a random neighbour, carve a passage and move forward
            next_cell = random.choice(neighbours)
            grid.remove_wall_between(current, next_cell)
            yield MazeWallRemoved(a=current, b=next_cell)
            current = next_cell
            visited.add(current)
            stack.push(current)
            yield MazeCellVisit(coord=current)
        else:
            # Backtrack – pop the current cell and continue with the previous one
            stack.pop()
            if not stack.is_empty():
                back_coord = stack.peek()
                yield MazeBacktrack(coord=back_coord)
                current = back_coord
            # If stack is empty the maze is complete
    # Generation finished – the caller may stop iterating

