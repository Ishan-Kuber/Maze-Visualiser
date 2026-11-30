import os
import unittest
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame

from cp_new import app as app_module
from cp_new.ui.workspaces import maze_studio
from cp_new.core.data_structures.maze import MazeGrid


class TestMazeStudioInteractions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.app = app_module.PathFinderApp()
        self.app.active_workspace = "Maze Studio"
        self.reset_maze_studio()
        pygame.event.clear()
        self.app._render()

    def reset_maze_studio(self):
        maze_studio.maze = MazeGrid(
            maze_studio.DEFAULT_ROWS,
            maze_studio.DEFAULT_COLS,
        )
        maze_studio.start = (0, 0)
        maze_studio.end = (
            maze_studio.DEFAULT_ROWS - 1,
            maze_studio.DEFAULT_COLS - 1,
        )
        maze_studio.player_pos = maze_studio.start
        maze_studio._generator = None
        maze_studio._gen_running = False
        maze_studio._gen_paused = False
        maze_studio._gen_frame_counter = 0
        maze_studio._edit_mode = None
        maze_studio._selection_mode = None
        maze_studio._manual_move_enabled = True
        maze_studio._search_algorithm = "BFS"
        maze_studio._search_generator = None
        maze_studio._search_running = False
        maze_studio._search_paused = False
        maze_studio._search_frame_counter = 0
        maze_studio._search_frontier = ()
        maze_studio._search_visited = set()
        maze_studio._search_path = ()
        maze_studio._search_current = None
        maze_studio._search_result = None
        maze_studio._update_layout_cache(self.app.content_rect)

    def click(self, pos, button=1):
        pygame.event.post(
            pygame.event.Event(
                pygame.MOUSEBUTTONDOWN,
                {"pos": pos, "button": button},
            )
        )
        self.app._handle_events()

    def click_button(self, label):
        self.app._render()
        rect = maze_studio._button_rects[label]
        self.click(rect.center)

    def test_workspace_module_receives_events_from_event_queue(self):
        event = pygame.event.Event(
            pygame.KEYDOWN,
            {"key": pygame.K_x, "unicode": "x"},
        )
        with patch.object(maze_studio, "handle_event") as handler:
            pygame.event.post(event)
            self.app._handle_events()
        handler.assert_called_once_with(event, self.app)

    def test_sidebar_navigation_uses_click_event_coordinates(self):
        self.click((10, 41))
        self.assertEqual(self.app.active_workspace, "Graph Explorer")

    def test_button_hit_testing_uses_click_coordinates(self):
        self.click_button("Generate")
        self.assertTrue(maze_studio._gen_running)
        self.assertIsNotNone(maze_studio._generator)

    def test_start_and_end_buttons_arm_cell_selection(self):
        self.click_button("Set Start")
        self.assertEqual(maze_studio._selection_mode, "start")
        start_cell = maze_studio._cell_rect(
            (2, 3),
            maze_studio._last_canvas_rect,
            maze_studio._last_cell_size,
        )
        self.click(start_cell.center)
        self.assertEqual(maze_studio.start, (2, 3))
        self.assertEqual(maze_studio.player_pos, (2, 3))
        self.assertIsNone(maze_studio._selection_mode)

        self.click_button("Set End")
        end_cell = maze_studio._cell_rect(
            (10, 11),
            maze_studio._last_canvas_rect,
            maze_studio._last_cell_size,
        )
        self.click(end_cell.center)
        self.assertEqual(maze_studio.end, (10, 11))

    def test_mouse_draw_and_erase_update_both_sides_of_wall(self):
        cell = maze_studio._cell_rect(
            (1, 1),
            maze_studio._last_canvas_rect,
            maze_studio._last_cell_size,
        )
        wall_pos = (cell.centerx, cell.top)

        self.click(wall_pos, button=3)
        self.assertFalse(maze_studio.maze.cell_at((1, 1)).walls["top"])
        self.assertFalse(maze_studio.maze.cell_at((0, 1)).walls["bottom"])

        self.click(wall_pos, button=1)
        self.assertTrue(maze_studio.maze.cell_at((1, 1)).walls["top"])
        self.assertTrue(maze_studio.maze.cell_at((0, 1)).walls["bottom"])

    def test_keyboard_movement_respects_open_passages(self):
        maze_studio._clear_maze()
        event = pygame.event.Event(
            pygame.KEYDOWN,
            {"key": pygame.K_d, "unicode": "d"},
        )
        pygame.event.post(event)
        self.app._handle_events()
        self.assertEqual(maze_studio.player_pos, (0, 1))

    def test_generation_pause_step_resume_reset_and_clear(self):
        self.click_button("Generate")
        self.assertTrue(maze_studio._gen_running)

        self.click_button("Pause/Resume")
        self.assertTrue(maze_studio._gen_paused)
        self.click_button("Step")
        self.click_button("Step")
        self.assertFalse(
            all(
                all(cell.walls.values())
                for cell in maze_studio.maze.all_cells()
            )
        )

        previous_player = maze_studio.player_pos
        self.click_button("Pause/Resume")
        self.assertFalse(maze_studio._gen_paused)
        for _ in range(maze_studio._gen_speed):
            self.app._render()
        self.assertNotEqual(maze_studio.player_pos, previous_player)

        self.click_button("Reset")
        self.assertFalse(maze_studio._gen_running)
        self.assertTrue(
            all(
                all(cell.walls.values())
                for cell in maze_studio.maze.all_cells()
            )
        )

        self.click_button("Generate")
        self.click_button("Clear")
        self.assertFalse(maze_studio._gen_running)
        self.assertTrue(
            all(
                not any(cell.walls.values())
                for cell in maze_studio.maze.all_cells()
            )
        )

    def test_pathfinding_selector_pause_step_and_solution_render_state(self):
        maze_studio.maze = MazeGrid(1, 2)
        maze_studio.start = (0, 0)
        maze_studio.end = (0, 1)
        maze_studio._clear_maze()
        self.app._render()

        self.click_button("Algorithm: BFS")
        self.assertEqual(maze_studio._search_algorithm, "DFS")
        self.click_button("Find Path")
        self.assertTrue(maze_studio._search_running)
        self.click_button("Pause/Resume")
        self.assertTrue(maze_studio._search_paused)

        for _ in range(20):
            if not maze_studio._search_running:
                break
            self.click_button("Step")

        self.assertFalse(maze_studio._search_running)
        self.assertIsNotNone(maze_studio._search_result)
        self.assertTrue(maze_studio._search_result.found)
        self.assertEqual(maze_studio._search_path, ((0, 0), (0, 1)))
        self.assertEqual(maze_studio._search_result.path_length, 1)
        self.app._render()

    def test_pathfinding_algorithm_speed_and_clear_controls(self):
        for expected in ("DFS", "Dijkstra", "A*", "BFS"):
            self.click_button(f"Algorithm: {maze_studio._search_algorithm}")
            self.assertEqual(maze_studio._search_algorithm, expected)

        original_speed = maze_studio._gen_speed
        self.click_button("Speed +")
        self.assertEqual(maze_studio._gen_speed, original_speed - 1)
        self.click_button("Speed -")
        self.assertEqual(maze_studio._gen_speed, original_speed)

        self.click_button("Find Path")
        self.assertTrue(maze_studio._search_running)
        self.click_button("Clear Search")
        self.assertFalse(maze_studio._search_running)
        self.assertEqual(maze_studio._search_path, ())

    def test_manual_move_button_toggles_keyboard_movement(self):
        self.click_button("Manual Move")
        maze_studio._clear_maze()
        event = pygame.event.Event(
            pygame.KEYDOWN,
            {"key": pygame.K_d, "unicode": "d"},
        )
        pygame.event.post(event)
        self.app._handle_events()
        self.assertEqual(maze_studio.player_pos, (0, 0))

    def test_grid_fits_and_stays_centered_after_resize(self):
        for width, height in ((1000, 750), (700, 500), (500, 350)):
            content_rect = pygame.Rect(90, 50, width, height)
            maze_studio._update_layout_cache(content_rect)
            panel_width = int(width * maze_studio.PANEL_RATIO)
            canvas = pygame.Rect(
                content_rect.x,
                content_rect.y,
                width - panel_width,
                height,
            )
            grid = maze_studio._last_canvas_rect
            self.assertLessEqual(grid.left, grid.right)
            self.assertGreaterEqual(grid.left, canvas.left)
            self.assertGreaterEqual(grid.top, canvas.top)
            self.assertLessEqual(grid.right, canvas.right)
            self.assertLessEqual(grid.bottom, canvas.bottom)
            self.assertEqual(
                (grid.centerx, grid.centery),
                (canvas.centerx, canvas.centery),
            )
            for button in maze_studio._button_rects.values():
                self.assertGreaterEqual(button.left, canvas.right)
                self.assertLessEqual(button.right, content_rect.right)

    def test_resize_event_uses_current_surface_without_recreating_window(self):
        resized_surface = pygame.Surface((900, 650))
        with (
            patch("pygame.display.get_surface", return_value=resized_surface),
            patch("pygame.display.set_mode") as set_mode,
        ):
            pygame.event.post(
                pygame.event.Event(
                    pygame.VIDEORESIZE,
                    {"w": 900, "h": 650, "size": (900, 650)},
                )
            )
            self.app._handle_events()
        self.assertIs(self.app.screen, resized_surface)
        set_mode.assert_not_called()
        self.assertEqual(self.app.content_rect.size, (738, 600))


if __name__ == "__main__":
    unittest.main()
