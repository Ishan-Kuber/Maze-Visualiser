import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from cp_new import app as app_module
from cp_new.core.data_structures.maze import MazeGrid
from cp_new.ui.workspaces import ds_lab, graph_explorer, maze_studio, tree_explorer


def _open_grid(rows: int, cols: int) -> MazeGrid:
    grid = MazeGrid(rows, cols)
    for row in range(rows):
        for col in range(cols):
            coord = (row, col)
            if col + 1 < cols:
                grid.remove_wall_between(coord, (row, col + 1))
            if row + 1 < rows:
                grid.remove_wall_between(coord, (row + 1, col))
    return grid


class TestUnifiedMazeWorkspaces(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def setUp(self) -> None:
        grid = _open_grid(2, 2)
        maze_studio.maze = grid
        maze_studio.start = (0, 0)
        maze_studio.end = (1, 1)
        maze_studio.player_pos = (0, 0)
        maze_studio._terrain_costs.clear()
        maze_studio.sync_canonical_state()
        maze_studio.session.algorithm = "BFS"
        maze_studio.session.speed = 1
        maze_studio.session.reset_search()
        self.app = app_module.PathFinderApp()
        pygame.event.clear()

    def test_sidebar_labels_and_module_sessions_are_unified(self) -> None:
        self.assertIs(graph_explorer.session, maze_studio.session)
        self.assertIs(tree_explorer.session, maze_studio.session)
        self.assertIs(ds_lab.session, maze_studio.session)
        expected = ("Maze Studio", "Pathfinding", "Search Tree", "Data Structures")
        for index, name in enumerate(expected):
            self.app._render()
            self.assertIn(name, str(app_module.WORKSPACE_LABELS.values()))
            self.app._process_sidebar_click((10, index * 40 + 10))
            self.assertEqual(self.app.active_workspace, list(app_module.WORKSPACES)[index])

    def test_application_loop_starts_and_handles_quit(self) -> None:
        pygame.event.clear()
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        self.app.run()
        self.assertFalse(self.app.running)

    def test_maze_graph_updates_with_wall_edits(self) -> None:
        session = maze_studio.session
        graph = session.graph()
        self.assertEqual(len(graph.vertices()), 4)
        self.assertTrue(graph.has_edge((0, 0), (0, 1)))
        session.maze.cell_at((0, 0)).walls["right"] = True
        session.maze.cell_at((0, 1)).walls["left"] = True
        updated = session.graph()
        self.assertFalse(updated.has_edge((0, 0), (0, 1)))
        self.assertFalse(updated.has_edge((0, 1), (0, 0)))

    def test_all_pathfinding_algorithms_share_execution_and_tree_history(self) -> None:
        session = maze_studio.session
        for algorithm in ("BFS", "DFS", "Dijkstra", "A*"):
            session.start_search(algorithm)
            session.advance()
            session.advance()
            self.assertTrue(session.events)
            self.assertEqual(session.algorithm, algorithm)
            self.assertIs(graph_explorer.session, tree_explorer.session)
            while session.running:
                session.advance()
            self.assertTrue(session.result and session.result.found)
            self.assertEqual(session.path[0], session.start)
            self.assertEqual(session.path[-1], session.goal)
            self.assertTrue(session.parents)
            self.assertEqual(len(session.path) - 1, session.result.path_length)
            for parent, child in zip(session.path, session.path[1:]):
                self.assertEqual(session.parents[child], parent)

    def test_weighted_terrain_changes_dijkstra_and_astar_cost(self) -> None:
        maze_studio.maze = _open_grid(2, 3)
        maze_studio.start = (0, 0)
        maze_studio.end = (0, 2)
        maze_studio._terrain_costs.clear()
        maze_studio._terrain_costs[(0, 1)] = 10.0
        maze_studio.sync_canonical_state()
        for algorithm in ("Dijkstra", "A*"):
            maze_studio.session.start_search(algorithm)
            while maze_studio.session.running:
                maze_studio.session.advance()
            self.assertEqual(maze_studio.session.result.total_cost, 4.0)
            self.assertNotIn((0, 1), maze_studio.session.path)

    def test_shared_reset_clears_search_tree_and_frontier(self) -> None:
        session = maze_studio.session
        session.start_search("BFS")
        while session.running:
            session.advance()
            if session.visited:
                break
        self.assertTrue(session.visited)
        session.reset_search()
        self.assertFalse(session.visited)
        self.assertFalse(session.parents)
        self.assertFalse(session.frontier)
        self.assertIsNone(session.result)
        self.assertFalse(session.events)

    def test_maze_clear_invalidates_all_search_views(self) -> None:
        session = maze_studio.session
        session.start_search("BFS")
        session.advance()
        session.advance()
        self.assertTrue(session.events)
        maze_studio._clear_maze()
        self.assertFalse(session.events)
        self.assertFalse(session.frontier)
        self.assertFalse(session.parents)
        self.assertTrue(session.graph().has_edge((0, 0), (0, 1)))

    def test_workspace_controls_operate_on_one_execution(self) -> None:
        self.app.active_workspace = "Graph Explorer"
        self.app._render()
        play = graph_explorer.buttons["Play"]
        pygame.event.post(pygame.event.Event(
            pygame.MOUSEBUTTONDOWN,
            {"pos": play.center, "button": 1},
        ))
        self.app._handle_events()
        self.assertTrue(maze_studio.session.running)
        self.assertIsNotNone(maze_studio.session._generator)

        self.app.active_workspace = "Tree Explorer"
        self.app._render()
        self.assertTrue(maze_studio.session.events)
        first_event_count = len(maze_studio.session.events)
        self.assertEqual(tree_explorer.session.events, maze_studio.session.events)
        self.app.active_workspace = "Data Structure Lab"
        self.app._render()
        self.assertGreater(len(maze_studio.session.events), first_event_count)
        self.assertEqual(ds_lab.session.frontier, maze_studio.session.frontier)


if __name__ == "__main__":
    unittest.main()
