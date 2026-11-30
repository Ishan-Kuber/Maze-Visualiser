"""Maze Studio workspace – interactive maze editing, search, generation, and play.

This module implements the full interactive functionality required for Phase 4.
It ties together:
- ``MazeGrid`` (core data‑structure) for the underlying model.
- Maze generation and pathfinding generators which yield core model events.
- UI rendering helpers from ``ui.components``.
- Keyboard and mouse handling for editing, generation control and manual
  player movement.

All rendering stays within the provided ``rect`` (the content area allocated by
``PathFinderApp``).  The layout consists of a left‑hand canvas for the maze and a
right‑hand panel with buttons and status information.
"""

import pygame
from typing import TYPE_CHECKING, Callable, Iterator, Optional, Tuple

from .. import components
from ..components import draw_button
from ...core.data_structures.maze import MazeGrid, Coord
from ...core.algorithms.maze_generator import generate_maze
from ...core.algorithms.maze_pathfinding import (
    a_star_search,
    breadth_first_search,
    depth_first_search,
    dijkstra_search,
)
from ...core.models.events import (
    FrontierNode,
    MazeBacktrack,
    MazeCellVisit,
    MazeWallRemoved,
    PathSearchEvent,
    PathSearchFinished,
    PathSearchStarted,
    SearchFrontierChanged,
    SearchNodeExpanded,
    SearchPathFound,
)
from ...core.models.maze_session import MazeSession

if TYPE_CHECKING:
    from ...app import PathFinderApp

# ---------------------------------------------------------------------------
# Configuration constants (theme colours, layout ratios)
# ---------------------------------------------------------------------------
DEFAULT_ROWS = 15
DEFAULT_COLS = 15
PANEL_RATIO = 0.25  # fraction of content width used for the right‑hand panel
WALL_COLOR = (200, 200, 200)
START_COLOR = (0, 200, 0)
END_COLOR = (200, 0, 0)
PLAYER_COLOR = (0, 120, 255)
VISITED_COLOR = (75, 110, 150)
FRONTIER_COLOR = (230, 170, 55)
CURRENT_COLOR = (235, 105, 50)
PATH_COLOR = (40, 190, 170)

SEARCH_ALGORITHMS: dict[
    str, Callable[[MazeGrid, Coord, Coord], Iterator[PathSearchEvent]]
] = {
    "BFS": breadth_first_search,
    "DFS": depth_first_search,
    "Dijkstra": dijkstra_search,
    "A*": a_star_search,
}

# ---------------------------------------------------------------------------
# Global mutable state for the workspace (kept simple for the prototype)
# ---------------------------------------------------------------------------
maze: MazeGrid = MazeGrid(DEFAULT_ROWS, DEFAULT_COLS)
start: Coord = (0, 0)
end: Coord = (DEFAULT_ROWS - 1, DEFAULT_COLS - 1)
player_pos: Coord = start
session = MazeSession(maze, start, end, player_pos)

# Generation state
_generator: Optional[Iterator[object]] = None
_gen_running: bool = False
_gen_paused: bool = False
_gen_speed: int = 5  # frames between processing a generator event
_gen_frame_counter: int = 0
_search_algorithm = "BFS"
_search_generator: Optional[Iterator[PathSearchEvent]] = None
_search_running = False
_search_paused = False
_search_frame_counter = 0
_search_frontier: Tuple[FrontierNode, ...] = ()
_search_visited: set[Coord] = set()
_search_path: Tuple[Coord, ...] = ()
_search_current: Optional[Coord] = None
_search_result: Optional[PathSearchFinished] = None

# Editing state
_edit_mode: Optional[str] = None  # "draw" or "erase" while mouse button held
_selection_mode: Optional[str] = None
_manual_move_enabled = True

# Button rectangles – populated each render call
_button_rects: dict[str, pygame.Rect] = {}
_terrain_costs: dict[Coord, float] = {}
_undo_stack: list[tuple[dict[Coord, dict[str, bool]], dict[Coord, float]]] = []
_redo_stack: list[tuple[dict[Coord, dict[str, bool]], dict[Coord, float]]] = []

# Cached layout values required by mouse handling
_last_canvas_rect: pygame.Rect = pygame.Rect(0, 0, 0, 0)
_last_cell_size: int = 0

# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _cell_rect(coord: Coord, canvas_origin: pygame.Rect, cell_sz: int) -> pygame.Rect:
    """Return a ``pygame.Rect`` for ``coord`` inside the maze canvas."""
    r, c = coord
    x = canvas_origin.x + c * cell_sz
    y = canvas_origin.y + r * cell_sz
    return pygame.Rect(x, y, cell_sz, cell_sz)


def _coord_from_mouse(pos: Tuple[int, int], canvas_origin: pygame.Rect, cell_sz: int) -> Optional[Coord]:
    """Convert a mouse position to a grid coordinate, or ``None`` if outside."""
    if cell_sz <= 0:
        return None
    mx, my = pos
    if not canvas_origin.collidepoint(mx, my):
        return None
    col = (mx - canvas_origin.x) // cell_sz
    row = (my - canvas_origin.y) // cell_sz
    if 0 <= row < maze.rows and 0 <= col < maze.cols:
        return (row, col)
    return None


def _reset_maze() -> None:
    """Reset the maze to its initial state (all walls present)."""
    maze.reset()
    global player_pos, _generator, _gen_running, _gen_paused, _selection_mode
    player_pos = start
    _generator = None
    _gen_running = False
    _gen_paused = False
    _selection_mode = None
    _terrain_costs.clear()
    _undo_stack.clear()
    _redo_stack.clear()
    _publish_maze_state()
    _clear_search_state()


def _clear_maze() -> None:
    """Remove all walls – completely open maze (useful for editing)."""
    global player_pos, _generator, _gen_running, _gen_paused, _selection_mode
    for cell in maze.all_cells():
        cell.walls = {"top": False, "right": False, "bottom": False, "left": False}
    player_pos = start
    _generator = None
    _gen_running = False
    _gen_paused = False
    _selection_mode = None
    _publish_maze_state()
    _clear_search_state()


def _snapshot() -> tuple[dict[Coord, dict[str, bool]], dict[Coord, float]]:
    walls = {
        (cell.row, cell.col): dict(cell.walls)
        for cell in maze.all_cells()
    }
    return walls, dict(_terrain_costs)


def _restore(snapshot: tuple[dict[Coord, dict[str, bool]], dict[Coord, float]]) -> None:
    walls, costs = snapshot
    for coord, wall_state in walls.items():
        maze.cell_at(coord).walls = dict(wall_state)
    _terrain_costs.clear()
    _terrain_costs.update(costs)
    _clear_search_state()


def _push_edit_history() -> None:
    _undo_stack.append(_snapshot())
    if len(_undo_stack) > 100:
        _undo_stack.pop(0)
    _redo_stack.clear()


def _undo_edit() -> None:
    if not _undo_stack:
        return
    _redo_stack.append(_snapshot())
    _restore(_undo_stack.pop())
    _publish_maze_state()


def _redo_edit() -> None:
    if not _redo_stack:
        return
    _undo_stack.append(_snapshot())
    _restore(_redo_stack.pop())
    _publish_maze_state()


def _clear_search_state() -> None:
    """Stop path playback and remove its visualization state."""
    global _search_generator, _search_running, _search_paused
    global _search_frame_counter, _search_frontier, _search_visited
    global _search_path, _search_current, _search_result
    _search_generator = None
    _search_running = False
    _search_paused = False
    _search_frame_counter = 0
    _search_frontier = ()
    _search_visited = set()
    _search_path = ()
    _search_current = None
    _search_result = None
    session.reset_search()


def _publish_maze_state() -> None:
    """Publish Maze Studio's canonical edits to every workspace."""
    session.maze = maze
    session.start = start
    session.goal = end
    session.player = player_pos
    session.terrain_costs = dict(_terrain_costs)
    session.invalidate_search()


def sync_canonical_state() -> None:
    """Reconcile direct Maze Studio state replacements with the shared session."""
    if (
        session.maze is not maze
        or session.start != start
        or session.goal != end
        or session.terrain_costs != _terrain_costs
    ):
        _publish_maze_state()
    session.player = player_pos


def _sync_view_from_session() -> None:
    """Refresh Maze Studio's compatibility view of shared playback state."""
    global _search_frontier, _search_visited, _search_path, _search_current
    global _search_result, _search_running, _search_paused, _search_generator
    global _search_algorithm
    _search_frontier = session.frontier
    _search_visited = set(session.visited)
    _search_path = session.path
    _search_current = session.current
    _search_result = session.result
    _search_running = session.running
    _search_paused = session.paused
    _search_generator = session._generator
    _search_algorithm = session.algorithm


def _start_generation() -> None:
    """Create a new recursive‑backtracking generator and start it."""
    global _generator, _gen_running, _gen_paused, _gen_frame_counter
    _clear_search_state()
    _generator = generate_maze(maze, start)
    _gen_running = True
    _gen_paused = False
    _gen_frame_counter = 0


def _process_generation_step() -> None:
    """Advance the maze‑generation generator by one event."""
    global _generator, _gen_running, _gen_paused, player_pos
    if _generator is None:
        return
    try:
        ev = next(_generator)
        if isinstance(ev, MazeCellVisit):
            player_pos = ev.coord  # visual cue for the current cell
            session.player = player_pos
        elif isinstance(ev, MazeWallRemoved):
            # walls are already removed by the generator logic
            pass
        elif isinstance(ev, MazeBacktrack):
            player_pos = ev.coord
            session.player = player_pos
    except StopIteration:
        _gen_running = False
        _gen_paused = False
        _generator = None


def _start_path_search() -> None:
    """Start the selected pathfinding algorithm on the current maze."""
    _stop_generation()
    global _search_generator, _search_running, _search_paused
    global _search_frame_counter
    _clear_search_state()
    _publish_maze_state()
    session.start_search(_search_algorithm)
    _search_generator = session._generator
    _search_running = True
    _search_paused = False
    _search_frame_counter = 0


def _stop_generation() -> None:
    """Stop maze generation without changing the maze itself."""
    global _generator, _gen_running, _gen_paused, _gen_frame_counter
    _generator = None
    _gen_running = False
    _gen_paused = False
    _gen_frame_counter = 0


def _process_path_search_step() -> None:
    """Consume one event from the current pathfinding algorithm."""
    global _search_generator, _search_running, _search_paused
    global _search_frontier, _search_current, _search_result, _search_path
    global _search_visited
    if _search_generator is None:
        return
    event = session.advance()
    if event is None:
        _sync_view_from_session()
        return
    _sync_view_from_session()

    if isinstance(event, PathSearchStarted):
        _search_frontier = ()
        _search_visited = set()
        _search_path = ()
        _search_current = None
        _search_result = None
    elif isinstance(event, SearchFrontierChanged):
        _search_frontier = event.nodes
    elif isinstance(event, SearchNodeExpanded):
        _search_current = event.coord
        _search_visited.add(event.coord)
    elif isinstance(event, SearchPathFound):
        _search_path = event.path
    elif isinstance(event, PathSearchFinished):
        _search_result = event
        _search_running = False
        _search_paused = False
        _search_generator = None


def _button_labels() -> Tuple[str, ...]:
    """Return labels for the current Maze Studio control buttons."""
    return (
        f"Algorithm: {_search_algorithm}",
        "Find Path",
        "Generate",
        "Pause/Resume",
        "Step",
        "Reset",
        "Clear",
        "Set Start",
        "Set End",
        "Manual Move",
        "Speed -",
        "Speed +",
        "Clear Search",
        "Undo",
        "Redo",
        "Terrain +",
        "Terrain -",
        f"Size: {maze.rows}x{maze.cols}",
    )


def _update_layout_cache(content_rect: pygame.Rect) -> None:
    """Calculate and store layout values needed by event handling functions.

    ``content_rect`` is the full area passed from ``PathFinderApp``.
    """
    global _last_canvas_rect, _last_cell_size, _button_rects
    panel_w = int(content_rect.width * PANEL_RATIO)
    canvas = pygame.Rect(content_rect.x, content_rect.y, content_rect.width - panel_w, content_rect.height)
    margin = 10
    max_w = max(1, (canvas.width - 2 * margin) // maze.cols)
    max_h = max(1, (canvas.height - 2 * margin) // maze.rows)
    cell_sz = min(max_w, max_h)
    off_x = canvas.x + (canvas.width - cell_sz * maze.cols) // 2
    off_y = canvas.y + (canvas.height - cell_sz * maze.rows) // 2
    _last_canvas_rect = pygame.Rect(off_x, off_y, cell_sz * maze.cols, cell_sz * maze.rows)
    _last_cell_size = cell_sz
    panel_rect = pygame.Rect(
        content_rect.x + canvas.width,
        content_rect.y,
        panel_w,
        content_rect.height,
    )
    button_y = panel_rect.y + 10
    button_height = 26
    button_spacing = 31
    button_width = max(0, panel_rect.width - 20)
    _button_rects = {
        label: pygame.Rect(
            panel_rect.x + 10,
            button_y + index * button_spacing,
            button_width,
            button_height,
        )
        for index, label in enumerate(_button_labels())
    }

# ---------------------------------------------------------------------------
# Event handling – called by ``PathFinderApp`` for this workspace
# ---------------------------------------------------------------------------

def handle_event(event: pygame.event.Event, app: "PathFinderApp") -> None:
    """Process mouse and keyboard events for the Maze Studio.

    ``app`` is the ``PathFinderApp`` instance that owns the active workspace.
    """
    global _edit_mode, _selection_mode, start, end, player_pos
    global _gen_running, _gen_paused, _search_running, _search_paused

    _update_layout_cache(app.content_rect)
    if event.type == pygame.MOUSEBUTTONDOWN:
        if event.button == 1:
            button = next(
                (
                    label
                    for label, rect in _button_rects.items()
                    if rect.collidepoint(event.pos)
                ),
                None,
            )
            if button is not None:
                _handle_button(button)
                return

            coord = _coord_from_mouse(event.pos, _last_canvas_rect, _last_cell_size)
            if coord is not None and _selection_mode is not None:
                if _selection_mode == "start":
                    start = coord
                    player_pos = start
                elif _selection_mode == "end":
                    end = coord
                elif _selection_mode == "terrain":
                    _push_edit_history()
                    _terrain_costs[coord] = 5.0
                    _publish_maze_state()
                    _clear_search_state()
                elif _selection_mode == "eraseterrain":
                    if coord in _terrain_costs:
                        _push_edit_history()
                        _terrain_costs.pop(coord)
                        _publish_maze_state()
                        _clear_search_state()
                _selection_mode = None
                _stop_generation()
                _publish_maze_state()
                _clear_search_state()
                return

            _edit_mode = "draw"
            _edit_wall_at(event.pos)
        elif event.button == 3:
            _edit_mode = "erase"
            _edit_wall_at(event.pos)
    elif event.type == pygame.MOUSEBUTTONUP:
        _edit_mode = None
    elif event.type == pygame.MOUSEMOTION:
        if _edit_mode:
            _edit_wall_at(event.pos)
    elif event.type == pygame.KEYDOWN:
        if event.key == pygame.K_z and (event.mod & (pygame.KMOD_CTRL | pygame.KMOD_META)):
            _undo_edit()
        elif event.key == pygame.K_y and (event.mod & (pygame.KMOD_CTRL | pygame.KMOD_META)):
            _redo_edit()
        elif event.key in (pygame.K_w, pygame.K_UP) and _manual_move_enabled:
            _move_player((-1, 0))
        elif event.key in (pygame.K_s, pygame.K_DOWN) and _manual_move_enabled:
            _move_player((1, 0))
        elif event.key in (pygame.K_a, pygame.K_LEFT) and _manual_move_enabled:
            _move_player((0, -1))
        elif event.key in (pygame.K_d, pygame.K_RIGHT) and _manual_move_enabled:
            _move_player((0, 1))
        elif event.key == pygame.K_SPACE:
            if _search_running:
                session.toggle_pause()
                _sync_view_from_session()
            elif _gen_running:
                _gen_paused = not _gen_paused
        elif event.key == pygame.K_n:
            if _search_running and _search_paused:
                _process_path_search_step()
            elif _gen_running and _gen_paused:
                _process_generation_step()


def _edit_wall_at(pos: Tuple[int, int]) -> None:
    """Draw or erase the nearest cell boundary at ``pos`` while editing."""
    coord = _coord_from_mouse(pos, _last_canvas_rect, _last_cell_size)
    if coord is None:
        return

    mx, my = pos
    cell_origin_x = _last_canvas_rect.x + coord[1] * _last_cell_size
    cell_origin_y = _last_canvas_rect.y + coord[0] * _last_cell_size
    rel_x = mx - cell_origin_x
    rel_y = my - cell_origin_y
    if rel_y < _last_cell_size * 0.2:
        direction = "top"
    elif rel_y > _last_cell_size * 0.8:
        direction = "bottom"
    elif rel_x < _last_cell_size * 0.2:
        direction = "left"
    elif rel_x > _last_cell_size * 0.8:
        direction = "right"
    else:
        return

    dr, dc = {
        "top": (-1, 0),
        "bottom": (1, 0),
        "left": (0, -1),
        "right": (0, 1),
    }[direction]
    nr, nc = coord[0] + dr, coord[1] + dc
    neighbor = (nr, nc) if 0 <= nr < maze.rows and 0 <= nc < maze.cols else None
    has_wall = _edit_mode == "draw"
    cell = maze.cell_at(coord)
    if cell.walls[direction] == has_wall:
        return
    _push_edit_history()
    _stop_generation()
    _clear_search_state()
    cell.walls[direction] = has_wall
    if neighbor is not None:
        opposite = maze.opposite(direction)
        maze.cell_at(neighbor).walls[opposite] = has_wall
        # Additional shortcuts could be added here.
    _publish_maze_state()

# ---------------------------------------------------------------------------
# Player movement helper
# ---------------------------------------------------------------------------

def _move_player(delta: Tuple[int, int]) -> None:
    """Move the player by ``delta`` if no wall blocks the way."""
    global player_pos
    r, c = player_pos
    dr, dc = delta
    nr, nc = r + dr, c + dc
    if not (0 <= nr < maze.rows and 0 <= nc < maze.cols):
        return
    cur = maze.cell_at((r, c))
    if dr == -1 and cur.walls["top"]:
        return
    if dr == 1 and cur.walls["bottom"]:
        return
    if dc == -1 and cur.walls["left"]:
        return
    if dc == 1 and cur.walls["right"]:
        return
    player_pos = (nr, nc)
    if player_pos == end:
        print("[Maze Studio] Destination reached!")

# ---------------------------------------------------------------------------
# Button actions
# ---------------------------------------------------------------------------

def _handle_button(label: str) -> None:
    """Execute the command associated with a control‑panel button."""
    global _gen_running, _gen_paused, _gen_speed
    global _selection_mode, _manual_move_enabled, _search_algorithm
    global _search_paused, _search_running, maze, start, end, player_pos
    if label == "Generate":
        _reset_maze()
        _start_generation()
    elif label.startswith("Size:"):
        sizes = ((10, 10), (15, 15), (20, 20), (10, 20))
        current = (maze.rows, maze.cols)
        next_index = (sizes.index(current) + 1) % len(sizes) if current in sizes else 0
        rows, cols = sizes[next_index]
        maze = MazeGrid(rows, cols)
        start = (0, 0)
        end = (rows - 1, cols - 1)
        player_pos = start
        _terrain_costs.clear()
        _undo_stack.clear()
        _redo_stack.clear()
        _stop_generation()
        _publish_maze_state()
        _clear_search_state()
    elif label.startswith("Algorithm:"):
        algorithms = tuple(SEARCH_ALGORITHMS)
        next_index = (algorithms.index(_search_algorithm) + 1) % len(algorithms)
        _search_algorithm = algorithms[next_index]
        session.algorithm = _search_algorithm
        _clear_search_state()
    elif label == "Find Path":
        _start_path_search()
    elif label == "Pause/Resume":
        if _search_running:
            session.toggle_pause()
            _sync_view_from_session()
        elif _gen_running:
            _gen_paused = not _gen_paused
    elif label == "Step":
        if _search_running and _search_paused:
            _process_path_search_step()
        elif _gen_running and _gen_paused:
            _process_generation_step()
    elif label == "Reset":
        _reset_maze()
    elif label == "Clear":
        _clear_maze()
    elif label == "Set Start":
        _stop_generation()
        _clear_search_state()
        _selection_mode = "start"
    elif label == "Set End":
        _stop_generation()
        _clear_search_state()
        _selection_mode = "end"
    elif label == "Manual Move":
        _manual_move_enabled = not _manual_move_enabled
    elif label == "Speed -":
        _gen_speed = min(60, _gen_speed + 1)
        session.speed = _gen_speed
    elif label == "Speed +":
        _gen_speed = max(1, _gen_speed - 1)
        session.speed = _gen_speed
    elif label == "Clear Search":
        _clear_search_state()
    elif label == "Undo":
        _undo_edit()
    elif label == "Redo":
        _redo_edit()
    elif label == "Terrain +":
        _selection_mode = "terrain"
    elif label == "Terrain -":
        _selection_mode = "eraseterrain"

# ---------------------------------------------------------------------------
# Rendering – draws maze canvas and right‑hand control panel
# ---------------------------------------------------------------------------

def render(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Render the whole workspace.

    ``rect`` is the full content area (excluding the header).  The function
    updates the layout cache, runs generation steps if active, and then draws the
    maze and UI controls.
    """
    sync_canonical_state()
    _sync_view_from_session()
    # Update layout cache (needed for mouse handling and button clicks)
    _update_layout_cache(rect)

    # Run generation step according to speed & pause state
    global _gen_frame_counter
    if _gen_running and not _gen_paused:
        _gen_frame_counter += 1
        if _gen_frame_counter >= _gen_speed:
            _process_generation_step()
            _gen_frame_counter = 0
    # Split rect into maze canvas and control panel
    panel_w = int(rect.width * PANEL_RATIO)
    canvas_rect = pygame.Rect(rect.x, rect.y, rect.width - panel_w, rect.height)
    panel_rect = pygame.Rect(rect.x + canvas_rect.width, rect.y, panel_w, rect.height)

    # ---------- Maze canvas ----------
    pygame.draw.rect(surface, components.CONTENT_BG, canvas_rect)
    cell_sz = _last_cell_size
    frontier_coords = {node.coord for node in _search_frontier}
    # Draw walls for each cell
    for cell in maze.all_cells():
        cx, cy = cell.col, cell.row
        x = _last_canvas_rect.x + cx * cell_sz
        y = _last_canvas_rect.y + cy * cell_sz
        coord = (cell.row, cell.col)
        fill_colour = None
        if coord in _search_visited:
            fill_colour = VISITED_COLOR
        if coord in frontier_coords:
            fill_colour = FRONTIER_COLOR
        if coord in _search_path:
            fill_colour = PATH_COLOR
        if coord == _search_current:
            fill_colour = CURRENT_COLOR
        if coord == start:
            fill_colour = START_COLOR
        if coord == end:
            fill_colour = END_COLOR
        if coord == player_pos:
            fill_colour = PLAYER_COLOR
        if fill_colour is not None:
            padding = min(3, cell_sz // 8)
            fill_rect = pygame.Rect(
                x + padding,
                y + padding,
                max(1, cell_sz - 2 * padding),
                max(1, cell_sz - 2 * padding),
            )
            pygame.draw.rect(surface, fill_colour, fill_rect)
        if coord in _terrain_costs:
            marker_radius = max(2, min(6, cell_sz // 5))
            marker = (x + cell_sz - marker_radius - 2, y + marker_radius + 2)
            pygame.draw.circle(surface, (190, 125, 225), marker, marker_radius)
            if cell_sz >= 24:
                marker_font = pygame.font.SysFont(None, 12)
                cost_label = marker_font.render(f"{_terrain_costs[coord]:g}", True, (245, 230, 255))
                surface.blit(cost_label, (x + 2, y + 2))
        if cell.walls["top"]:
            pygame.draw.line(surface, WALL_COLOR, (x, y), (x + cell_sz, y), 2)
        if cell.walls["right"]:
            pygame.draw.line(surface, WALL_COLOR, (x + cell_sz, y), (x + cell_sz, y + cell_sz), 2)
        if cell.walls["bottom"]:
            pygame.draw.line(surface, WALL_COLOR, (x, y + cell_sz), (x + cell_sz, y + cell_sz), 2)
        if cell.walls["left"]:
            pygame.draw.line(surface, WALL_COLOR, (x, y), (x, y + cell_sz), 2)

    # ---------- Control panel ----------
    pygame.draw.rect(surface, components.SIDEBAR_BG, panel_rect)
    font = pygame.font.SysFont(None, 20)
    for label, button_rect in _button_rects.items():
        draw_button(surface, button_rect, label, mouse_pos=pygame.mouse.get_pos())

    search_state = (
        "Running"
        if _search_running and not _search_paused
        else "Paused"
        if _search_running
        else "Stopped"
    )
    path_length = (
        str(_search_result.path_length)
        if _search_result is not None and _search_result.found
        else "none"
    )
    total_cost = (
        f"{_search_result.total_cost:g}"
        if _search_result is not None and _search_result.total_cost is not None
        else "none"
    )
    status_y = panel_rect.y + 10 + len(_button_labels()) * 31 + 8
    status = [
        f"Algorithm: {_search_algorithm}",
        f"Search: {search_state}",
        f"Explored: {len(_search_visited)}",
        f"Frontier: {len(_search_frontier)}",
        f"Path length: {path_length}",
        f"Cost: {total_cost}",
        f"Speed: {_gen_speed} frames/event",
        f"Gen: {'Running' if _gen_running else 'Stopped'}",
        f"Moves: {abs(player_pos[0] - start[0]) + abs(player_pos[1] - start[1])}",
    ]
    if _search_result is not None and not _search_result.found:
        status.append("No path found")
    if _search_frontier:
        frontier_name = (
            "Queue"
            if _search_algorithm == "BFS"
            else "Stack"
            if _search_algorithm == "DFS"
            else "Priority queue"
        )
        status.append(f"{frontier_name} (first 3):")
        for node in _search_frontier[:3]:
            row, col = node.coord
            priority = "" if node.priority is None else f"  p={node.priority:g}"
            status.append(f"({row}, {col}){priority}")
        remaining = len(_search_frontier) - 3
        if remaining > 0:
            status.append(f"... {remaining} more")
    if _selection_mode is not None:
        status.append(f"Click a cell to set {_selection_mode}")

    max_status_lines = max(0, (panel_rect.bottom - status_y) // 18)
    for i, line in enumerate(status[:max_status_lines]):
        txt_surf = font.render(line, True, components.TEXT_COLOR)
        surface.blit(txt_surf, (panel_rect.x + 10, status_y + i * 18))

# Exported symbols for the app dispatcher
__all__ = ["render", "handle_event"]
