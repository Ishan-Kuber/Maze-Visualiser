import unittest

from cp_new.core.algorithms.maze_pathfinding import (
    a_star_search,
    breadth_first_search,
    depth_first_search,
    dijkstra_search,
)
from cp_new.core.data_structures.maze import Coord, MazeGrid
from cp_new.core.models.events import (
    FrontierNode,
    PathSearchFinished,
    SearchFrontierChanged,
    SearchNodeExpanded,
    SearchPathFound,
)


def build_grid(rows: int, cols: int, edges: list[tuple[Coord, Coord]]) -> MazeGrid:
    grid = MazeGrid(rows, cols)
    for first, second in edges:
        grid.remove_wall_between(first, second)
    return grid


class TestMazePathfinding(unittest.TestCase):
    def setUp(self):
        self.algorithms = (
            breadth_first_search,
            depth_first_search,
            dijkstra_search,
            a_star_search,
        )

    def assert_path_is_open(
        self,
        grid: MazeGrid,
        path: tuple[Coord, ...],
        start: Coord,
        goal: Coord,
    ) -> None:
        self.assertEqual(path[0], start)
        self.assertEqual(path[-1], goal)
        for first, second in zip(path, path[1:]):
            self.assertTrue(grid.are_connected(first, second))

    def test_shortest_path_algorithms_find_optimal_open_grid_routes(self):
        grid = build_grid(
            2,
            2,
            [
                ((0, 0), (0, 1)),
                ((0, 0), (1, 0)),
                ((0, 1), (1, 1)),
                ((1, 0), (1, 1)),
            ],
        )
        start, goal = (0, 0), (1, 1)

        for search in (
            breadth_first_search,
            dijkstra_search,
            a_star_search,
        ):
            with self.subTest(algorithm=search.__name__):
                events = list(search(grid, start, goal))
                result = next(
                    event
                    for event in events
                    if isinstance(event, PathSearchFinished)
                )
                found = next(
                    event for event in events if isinstance(event, SearchPathFound)
                )
                self.assertTrue(result.found)
                self.assertEqual(result.path_length, 2)
                self.assertEqual(result.total_cost, 2.0)
                self.assertEqual(found.cost, 2.0)
                self.assert_path_is_open(grid, found.path, start, goal)

    def test_dfs_returns_a_valid_path(self):
        grid = build_grid(
            2,
            3,
            [
                ((0, 0), (0, 1)),
                ((0, 1), (0, 2)),
                ((0, 0), (1, 0)),
                ((1, 0), (1, 1)),
                ((1, 1), (1, 2)),
                ((1, 2), (0, 2)),
            ],
        )
        events = list(depth_first_search(grid, (0, 0), (0, 2)))
        path = next(event.path for event in events if isinstance(event, SearchPathFound))
        self.assert_path_is_open(grid, path, (0, 0), (0, 2))

    def test_disconnected_goal_reports_no_path_for_every_algorithm(self):
        grid = MazeGrid(1, 2)
        for search in self.algorithms:
            with self.subTest(algorithm=search.__name__):
                events = list(search(grid, (0, 0), (0, 1)))
                result = next(
                    event
                    for event in events
                    if isinstance(event, PathSearchFinished)
                )
                self.assertFalse(result.found)
                self.assertIsNone(result.path_length)
                self.assertIsNone(result.total_cost)
                self.assertFalse(
                    any(isinstance(event, SearchPathFound) for event in events)
                )

    def test_single_cell_start_equals_goal(self):
        grid = MazeGrid(1, 1)
        for search in self.algorithms:
            with self.subTest(algorithm=search.__name__):
                events = list(search(grid, (0, 0), (0, 0)))
                result = next(
                    event
                    for event in events
                    if isinstance(event, PathSearchFinished)
                )
                found = next(
                    event for event in events if isinstance(event, SearchPathFound)
                )
                self.assertTrue(result.found)
                self.assertEqual(found.path, ((0, 0),))
                self.assertEqual(result.path_length, 0)
                self.assertEqual(result.total_cost, 0.0)

    def test_invalid_endpoints_raise_value_error(self):
        grid = MazeGrid(1, 1)
        for search in self.algorithms:
            with self.subTest(algorithm=search.__name__):
                with self.assertRaises(ValueError):
                    list(search(grid, (-1, 0), (0, 0)))
                with self.assertRaises(ValueError):
                    list(search(grid, (0, 0), (1, 0)))

    def test_weighted_search_uses_terrain_costs(self):
        grid = build_grid(
            2,
            3,
            [
                ((0, 0), (0, 1)),
                ((0, 1), (0, 2)),
                ((0, 0), (1, 0)),
                ((1, 0), (1, 1)),
                ((1, 1), (1, 2)),
                ((1, 2), (0, 2)),
                ((0, 1), (1, 1)),
            ],
        )
        start, goal = (0, 0), (0, 2)
        terrain_costs = {(0, 1): 10.0}

        bfs_events = list(breadth_first_search(grid, start, goal))
        dijkstra_events = list(dijkstra_search(grid, start, goal, terrain_costs))
        a_star_events = list(a_star_search(grid, start, goal, terrain_costs))
        bfs_path = next(
            event.path
            for event in bfs_events
            if isinstance(event, SearchPathFound)
        )

        self.assertEqual(len(bfs_path) - 1, 2)
        for events in (dijkstra_events, a_star_events):
            path = next(
                event.path for event in events if isinstance(event, SearchPathFound)
            )
            result = next(
                event for event in events if isinstance(event, PathSearchFinished)
            )
            self.assert_path_is_open(grid, path, start, goal)
            self.assertEqual(result.total_cost, 4.0)
            self.assertEqual(result.path_length, 4)
            self.assertNotIn((0, 1), path)

    def test_a_star_priority_frontier_includes_manhattan_scores(self):
        grid = build_grid(1, 3, [((0, 0), (0, 1)), ((0, 1), (0, 2))])
        events = list(a_star_search(grid, (0, 0), (0, 2)))
        start_expansion = next(
            index
            for index, event in enumerate(events)
            if isinstance(event, SearchNodeExpanded) and event.coord == (0, 0)
        )
        frontier = next(
            event
            for event in events[start_expansion + 1:]
            if isinstance(event, SearchFrontierChanged)
        )
        self.assertEqual(
            frontier.nodes,
            (FrontierNode((0, 1), 2.0),),
        )

    def test_zero_cost_terrain_and_invalid_costs(self):
        grid = build_grid(1, 2, [((0, 0), (0, 1))])
        events = list(dijkstra_search(grid, (0, 0), (0, 1), {(0, 1): 0.0}))
        result = next(
            event for event in events if isinstance(event, PathSearchFinished)
        )
        self.assertEqual(result.total_cost, 0.0)

        for invalid_cost in (-1.0, float("inf"), float("nan")):
            with self.subTest(cost=invalid_cost):
                with self.assertRaises(ValueError):
                    list(dijkstra_search(grid, (0, 0), (0, 1), {(0, 1): invalid_cost}))
        with self.assertRaises(ValueError):
            list(a_star_search(grid, (0, 0), (0, 1), {(1, 0): 2.0}))


if __name__ == "__main__":
    unittest.main()
