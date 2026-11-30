"""Shared maze state and pathfinding playback for all workspaces."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, field
from math import isfinite
from time import perf_counter

from ..algorithms.maze_pathfinding import (
    a_star_search,
    breadth_first_search,
    depth_first_search,
    dijkstra_search,
)
from ..data_structures.graph import Graph
from ..data_structures.maze import Coord, MazeGrid
from .events import (
    FrontierNode,
    PathSearchEvent,
    PathSearchFinished,
    PathSearchStarted,
    SearchFrontierChanged,
    SearchNodeExpanded,
    SearchPathFound,
)

SEARCHES = {
    "BFS": breadth_first_search,
    "DFS": depth_first_search,
    "Dijkstra": dijkstra_search,
    "A*": a_star_search,
}


@dataclass
class MazeSession:
    """Own the maze and the single shared pathfinding execution.

    UI workspaces access this object rather than maintaining independent
    searches or copies of the maze.
    """

    maze: MazeGrid
    start: Coord
    goal: Coord
    player: Coord
    terrain_costs: dict[Coord, float] = field(default_factory=dict)
    algorithm: str = "BFS"
    frontier: tuple[FrontierNode, ...] = ()
    visited: set[Coord] = field(default_factory=set)
    parents: dict[Coord, Coord] = field(default_factory=dict)
    depths: dict[Coord, int] = field(default_factory=dict)
    distances: dict[Coord, float] = field(default_factory=dict)
    g_scores: dict[Coord, float] = field(default_factory=dict)
    h_scores: dict[Coord, float] = field(default_factory=dict)
    f_scores: dict[Coord, float] = field(default_factory=dict)
    path: tuple[Coord, ...] = ()
    current: Coord | None = None
    result: PathSearchFinished | None = None
    events: list[PathSearchEvent] = field(default_factory=list)
    running: bool = False
    paused: bool = False
    speed: int = 5
    elapsed_seconds: float = 0.0
    error: str | None = None
    explanation: str = "Select an algorithm and start a search."
    _generator: Iterator[PathSearchEvent] | None = field(default=None, repr=False)
    _started_at: float | None = field(default=None, repr=False)

    def graph(self) -> Graph[Coord]:
        """Build a directed weighted graph view from current open maze passages.

        Arc weights represent the cost of entering the destination cell, so
        terrain costs match Dijkstra and A*.
        """
        graph = Graph[Coord](directed=True)
        for row in range(self.maze.rows):
            for col in range(self.maze.cols):
                graph.add_vertex((row, col))
        for row in range(self.maze.rows):
            for col in range(self.maze.cols):
                coord = (row, col)
                for neighbor in self.maze.accessible_neighbours(coord):
                    graph.add_edge(coord, neighbor, self.terrain_costs.get(neighbor, 1.0))
        return graph

    def invalidate_search(self) -> None:
        """Discard execution and result state after a maze change."""
        self._generator = None
        self._started_at = None
        self.running = False
        self.paused = False
        self.frontier = ()
        self.visited.clear()
        self.parents.clear()
        self.depths.clear()
        self.distances.clear()
        self.g_scores.clear()
        self.h_scores.clear()
        self.f_scores.clear()
        self.path = ()
        self.current = None
        self.result = None
        self.events.clear()
        self.elapsed_seconds = 0.0
        self.error = None
        self.explanation = "Search reset."

    def start_search(self, algorithm: str | None = None) -> None:
        """Start one shared path search, replacing prior execution."""
        if algorithm is not None:
            if algorithm not in SEARCHES:
                raise ValueError(f"Unknown pathfinding algorithm: {algorithm}")
            self.algorithm = algorithm
        self.invalidate_search()
        if not self.maze.in_bounds(self.start) or not self.maze.in_bounds(self.goal):
            raise ValueError("Start or destination is outside the current maze")
        for cost in self.terrain_costs.values():
            if not isfinite(float(cost)) or cost < 0:
                raise ValueError("Terrain costs must be finite and non-negative")
        search = SEARCHES[self.algorithm]
        if self.algorithm in ("Dijkstra", "A*"):
            self._generator = search(self.maze, self.start, self.goal, self.terrain_costs)
        else:
            self._generator = search(self.maze, self.start, self.goal)
        self.running = True
        self.paused = False
        self._started_at = perf_counter()

    def advance(self) -> PathSearchEvent | None:
        """Consume and publish exactly one event from the active search."""
        if self._generator is None:
            return None
        try:
            event = next(self._generator)
        except StopIteration:
            self.running = False
            self.paused = False
            self._generator = None
            return None
        except ValueError as exc:
            self.error = str(exc)
            self.running = False
            self.paused = False
            self._generator = None
            self.result = PathSearchFinished(False, len(self.visited), None, None)
            return None
        if self._started_at is not None:
            self.elapsed_seconds = perf_counter() - self._started_at
        self.events.append(event)
        if isinstance(event, PathSearchStarted):
            self.explanation = f"{event.algorithm} begins at {event.start} and targets {event.goal}."
            self.frontier = ()
            self.visited.clear()
            self.parents.clear()
            self.depths = {event.start: 0}
            self.distances = {event.start: 0.0}
            self.g_scores = {event.start: 0.0}
            self.h_scores = {event.start: self._heuristic(event.start)}
            self.f_scores = {event.start: self.h_scores[event.start]}
            self.path = ()
            self.current = None
            self.result = None
        elif isinstance(event, SearchFrontierChanged):
            self.explanation = f"Update the {self._frontier_name()} with {len(event.nodes)} active cells."
            old_frontier = {node.coord: node.priority for node in self.frontier}
            current = self.current
            for node in event.nodes:
                if (
                    current is not None
                    and node.coord != current
                    and (node.coord not in old_frontier or old_frontier[node.coord] != node.priority)
                ):
                    self.parents[node.coord] = current
                    self.depths[node.coord] = self.depths.get(current, 0) + 1
                if node.priority is not None:
                    if self.algorithm == "A*":
                        heuristic = self._heuristic(node.coord)
                        self.g_scores[node.coord] = node.priority - heuristic
                        self.h_scores[node.coord] = heuristic
                        self.f_scores[node.coord] = node.priority
                    else:
                        self.g_scores[node.coord] = node.priority
                        self.h_scores[node.coord] = 0.0
                        self.f_scores[node.coord] = node.priority
                elif node.coord in self.depths:
                    self.g_scores[node.coord] = float(self.depths[node.coord])
                    self.h_scores[node.coord] = 0.0
                    self.f_scores[node.coord] = self.g_scores[node.coord]
            self.frontier = event.nodes
        elif isinstance(event, SearchNodeExpanded):
            self.explanation = f"Explore {event.coord} at accumulated cost {event.distance:g}."
            self.current = event.coord
            self.visited.add(event.coord)
            self.distances[event.coord] = event.distance
            self.g_scores[event.coord] = event.distance
        elif isinstance(event, SearchPathFound):
            self.explanation = f"Destination reached; reconstruct a path of {len(event.path)} cells."
            self.path = event.path
        elif isinstance(event, PathSearchFinished):
            self.explanation = (
                f"Search complete: cost {event.total_cost:g}."
                if event.found and event.total_cost is not None
                else "Search complete: destination is unreachable."
            )
            self.result = event
            self.running = False
            self.paused = False
            self._generator = None
            if self._started_at is not None:
                self.elapsed_seconds = perf_counter() - self._started_at
        return event

    def toggle_pause(self) -> None:
        """Pause or resume the active search."""
        if self.running:
            self.paused = not self.paused

    def reset_search(self) -> None:
        """Reset execution state while preserving maze and algorithm choice."""
        self.invalidate_search()

    def history_snapshot(self) -> dict[str, object]:
        """Return a lightweight current view of algorithm state."""
        return {
            "frontier": self.frontier,
            "visited": frozenset(self.visited),
            "parents": dict(self.parents),
            "depths": dict(self.depths),
            "distances": dict(self.distances),
            "g_scores": dict(self.g_scores),
            "h_scores": dict(self.h_scores),
            "f_scores": dict(self.f_scores),
            "path": self.path,
            "current": self.current,
            "result": self.result,
        }

    def _heuristic(self, coord: Coord) -> float:
        """Return the same cost-scaled Manhattan estimate as A*."""
        if self.algorithm != "A*":
            return 0.0
        minimum_cost = min(
            self.terrain_costs.get((row, col), 1.0)
            for row in range(self.maze.rows)
            for col in range(self.maze.cols)
        )
        return (
            abs(coord[0] - self.goal[0]) + abs(coord[1] - self.goal[1])
        ) * minimum_cost

    def _frontier_name(self) -> str:
        """Return the shared data structure used by the selected search."""
        if self.algorithm == "BFS":
            return "queue"
        if self.algorithm == "DFS":
            return "stack"
        return "priority queue"
