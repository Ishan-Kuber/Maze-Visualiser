"""Event models used by algorithms to communicate with the UI."""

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


@dataclass(frozen=True)
class PathSearchStarted:
    """Event emitted before a path search begins."""

    algorithm: str
    start: Coord
    goal: Coord


@dataclass(frozen=True)
class FrontierNode:
    """A pending coordinate and its optional algorithm priority."""

    coord: Coord
    priority: float | None = None


@dataclass(frozen=True)
class SearchFrontierChanged:
    """Snapshot of the queue, stack, or priority queue after an operation."""

    nodes: Tuple[FrontierNode, ...]


@dataclass(frozen=True)
class SearchNodeExpanded:
    """Event emitted when a pending node is removed and explored."""

    coord: Coord
    distance: float


@dataclass(frozen=True)
class SearchPathFound:
    """Event emitted when the goal is reached and a path is reconstructed."""

    path: Tuple[Coord, ...]
    cost: float


@dataclass(frozen=True)
class PathSearchFinished:
    """Final search result, including an explicit no-path result."""

    found: bool
    nodes_explored: int
    path_length: int | None
    total_cost: float | None


PathSearchEvent = (
    PathSearchStarted
    | SearchFrontierChanged
    | SearchNodeExpanded
    | SearchPathFound
    | PathSearchFinished
)
