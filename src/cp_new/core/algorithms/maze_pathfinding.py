"""Event-generating path searches over passages in a :class:`MazeGrid`."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from itertools import count
from math import isfinite

from ..data_structures.maze import Coord, MazeGrid
from ..data_structures.min_heap import MinHeap
from ..data_structures.queue import Queue
from ..data_structures.stack import Stack
from ..models.events import (
    FrontierNode,
    PathSearchEvent,
    PathSearchFinished,
    PathSearchStarted,
    SearchFrontierChanged,
    SearchNodeExpanded,
    SearchPathFound,
)

TerrainCosts = Mapping[Coord, float]
_HeapEntry = tuple[float, int, Coord]


def breadth_first_search(
    grid: MazeGrid,
    start: Coord,
    goal: Coord,
) -> Iterator[PathSearchEvent]:
    """Search passages in breadth-first order using a Queue.

    Every edge has unit cost. The yielded events expose queue changes, expanded
    cells, the reconstructed path, and the final search result.

    Args:
        grid: Maze whose open passages form the search graph.
        start: In-bounds starting cell.
        goal: In-bounds destination cell.

    Yields:
        Search lifecycle, frontier, expansion, path, and completion events.
    """
    _validate_endpoints(grid, start, goal)
    yield PathSearchStarted("BFS", start, goal)

    frontier: Queue[Coord] = Queue()
    frontier.enqueue(start)
    discovered = {start}
    parents: dict[Coord, Coord] = {}
    distances = {start: 0}
    explored: set[Coord] = set()
    yield SearchFrontierChanged((FrontierNode(start),))

    while not frontier.is_empty():
        current = frontier.dequeue()
        yield _queue_snapshot(frontier)
        explored.add(current)
        yield SearchNodeExpanded(current, float(distances[current]))

        if current == goal:
            path = _reconstruct_path(parents, start, goal)
            cost = float(distances[goal])
            yield SearchPathFound(path, cost)
            yield PathSearchFinished(True, len(explored), len(path) - 1, cost)
            return

        for neighbor in grid.accessible_neighbours(current):
            if neighbor in discovered:
                continue
            discovered.add(neighbor)
            parents[neighbor] = current
            distances[neighbor] = distances[current] + 1
            frontier.enqueue(neighbor)
            yield _queue_snapshot(frontier)

    yield PathSearchFinished(False, len(explored), None, None)


def depth_first_search(
    grid: MazeGrid,
    start: Coord,
    goal: Coord,
) -> Iterator[PathSearchEvent]:
    """Search passages depth-first using a Stack.

    DFS returns a valid path when one exists but does not guarantee a shortest
    path. The yielded events expose stack changes and explored cells.

    Args:
        grid: Maze whose open passages form the search graph.
        start: In-bounds starting cell.
        goal: In-bounds destination cell.

    Yields:
        Search lifecycle, frontier, expansion, path, and completion events.
    """
    _validate_endpoints(grid, start, goal)
    yield PathSearchStarted("DFS", start, goal)

    frontier: Stack[Coord] = Stack()
    frontier.push(start)
    discovered = {start}
    parents: dict[Coord, Coord] = {}
    depths = {start: 0}
    explored: set[Coord] = set()
    yield _stack_snapshot(frontier)

    while not frontier.is_empty():
        current = frontier.pop()
        yield _stack_snapshot(frontier)
        explored.add(current)
        yield SearchNodeExpanded(current, float(depths[current]))

        if current == goal:
            path = _reconstruct_path(parents, start, goal)
            cost = float(depths[goal])
            yield SearchPathFound(path, cost)
            yield PathSearchFinished(True, len(explored), len(path) - 1, cost)
            return

        for neighbor in reversed(grid.accessible_neighbours(current)):
            if neighbor in discovered:
                continue
            discovered.add(neighbor)
            parents[neighbor] = current
            depths[neighbor] = depths[current] + 1
            frontier.push(neighbor)
            yield _stack_snapshot(frontier)

    yield PathSearchFinished(False, len(explored), None, None)


def dijkstra_search(
    grid: MazeGrid,
    start: Coord,
    goal: Coord,
    terrain_costs: TerrainCosts | None = None,
) -> Iterator[PathSearchEvent]:
    """Find a minimum-cost path with Dijkstra's algorithm and a Min-Heap.

    Entering a cell costs ``terrain_costs.get(cell, 1.0)``. All supplied costs
    must be finite and non-negative. Omitting the mapping gives uniform costs.

    Args:
        grid: Maze whose open passages form the search graph.
        start: In-bounds starting cell.
        goal: In-bounds destination cell.
        terrain_costs: Optional cell-entry costs; unspecified cells cost 1.

    Yields:
        Search lifecycle, priority-frontier, expansion, path, and result events.
    """
    yield from _best_first_search(
        grid,
        start,
        goal,
        algorithm="Dijkstra",
        terrain_costs=terrain_costs,
        use_heuristic=False,
    )


def a_star_search(
    grid: MazeGrid,
    start: Coord,
    goal: Coord,
    terrain_costs: TerrainCosts | None = None,
) -> Iterator[PathSearchEvent]:
    """Find an optimal path using A* and a Manhattan-distance heuristic.

    The heuristic is scaled by the minimum cell-entry cost, keeping it
    admissible for non-negative terrain costs. Events expose the priority
    frontier and the final path.

    Args:
        grid: Maze whose open passages form the search graph.
        start: In-bounds starting cell.
        goal: In-bounds destination cell.
        terrain_costs: Optional cell-entry costs; unspecified cells cost 1.

    Yields:
        Search lifecycle, priority-frontier, expansion, path, and result events.
    """
    yield from _best_first_search(
        grid,
        start,
        goal,
        algorithm="A*",
        terrain_costs=terrain_costs,
        use_heuristic=True,
    )


def _best_first_search(
    grid: MazeGrid,
    start: Coord,
    goal: Coord,
    algorithm: str,
    terrain_costs: TerrainCosts | None,
    use_heuristic: bool,
) -> Iterator[PathSearchEvent]:
    _validate_endpoints(grid, start, goal)
    costs = _validated_costs(grid, terrain_costs)
    minimum_cost = min(
        (costs.get((row, col), 1.0) for row in range(grid.rows) for col in range(grid.cols)),
        default=1.0,
    )

    def heuristic(coord: Coord) -> float:
        if not use_heuristic:
            return 0.0
        distance = abs(coord[0] - goal[0]) + abs(coord[1] - goal[1])
        return distance * minimum_cost

    yield PathSearchStarted(algorithm, start, goal)
    sequence = count()
    frontier: MinHeap[_HeapEntry] = MinHeap()
    frontier.insert((heuristic(start), next(sequence), start))
    active_frontier = {start}
    priorities = {start: heuristic(start)}
    distances = {start: 0.0}
    parents: dict[Coord, Coord] = {}
    explored: set[Coord] = set()
    yield _priority_snapshot(active_frontier, priorities)

    while not frontier.is_empty():
        priority, _, current = frontier.extract_min()
        if current in explored or priority != priorities.get(current):
            continue

        active_frontier.remove(current)
        priorities.pop(current)
        yield _priority_snapshot(active_frontier, priorities)
        explored.add(current)
        current_distance = distances[current]
        yield SearchNodeExpanded(current, current_distance)

        if current == goal:
            path = _reconstruct_path(parents, start, goal)
            yield SearchPathFound(path, current_distance)
            yield PathSearchFinished(
                True,
                len(explored),
                len(path) - 1,
                current_distance,
            )
            return

        for neighbor in grid.accessible_neighbours(current):
            if neighbor in explored:
                continue
            candidate_distance = current_distance + costs.get(neighbor, 1.0)
            if candidate_distance >= distances.get(neighbor, float("inf")):
                continue

            distances[neighbor] = candidate_distance
            parents[neighbor] = current
            priorities[neighbor] = candidate_distance + heuristic(neighbor)
            active_frontier.add(neighbor)
            frontier.insert(
                (priorities[neighbor], next(sequence), neighbor)
            )
            yield _priority_snapshot(active_frontier, priorities)

    yield PathSearchFinished(False, len(explored), None, None)


def _queue_snapshot(frontier: Queue[Coord]) -> SearchFrontierChanged:
    return SearchFrontierChanged(
        tuple(FrontierNode(coord) for coord in frontier)
    )


def _stack_snapshot(frontier: Stack[Coord]) -> SearchFrontierChanged:
    return SearchFrontierChanged(
        tuple(FrontierNode(coord) for coord in frontier)
    )


def _priority_snapshot(
    frontier: set[Coord],
    priorities: dict[Coord, float],
) -> SearchFrontierChanged:
    ordered = sorted(frontier, key=lambda coord: (priorities[coord], coord))
    return SearchFrontierChanged(
        tuple(FrontierNode(coord, priorities[coord]) for coord in ordered)
    )


def _validate_endpoints(grid: MazeGrid, start: Coord, goal: Coord) -> None:
    if not grid.in_bounds(start):
        raise ValueError(f"Start coordinate out of bounds: {start}")
    if not grid.in_bounds(goal):
        raise ValueError(f"Goal coordinate out of bounds: {goal}")


def _validated_costs(
    grid: MazeGrid,
    terrain_costs: TerrainCosts | None,
) -> dict[Coord, float]:
    if terrain_costs is None:
        return {}

    costs: dict[Coord, float] = {}
    for coord, raw_cost in terrain_costs.items():
        if not grid.in_bounds(coord):
            raise ValueError(f"Terrain coordinate out of bounds: {coord}")
        cost = float(raw_cost)
        if not isfinite(cost) or cost < 0:
            raise ValueError("Terrain costs must be finite and non-negative")
        costs[coord] = cost
    return costs


def _reconstruct_path(
    parents: dict[Coord, Coord],
    start: Coord,
    goal: Coord,
) -> tuple[Coord, ...]:
    path = [goal]
    while path[-1] != start:
        path.append(parents[path[-1]])
    path.reverse()
    return tuple(path)
