"""Pathfinding playback and maze graph inspector."""

import pygame
from typing import TYPE_CHECKING

from .. import components
from . import maze_studio
from ...core.models.maze_session import SEARCHES

if TYPE_CHECKING:
    from ...app import PathFinderApp

session = maze_studio.session
buttons: dict[str, pygame.Rect] = {}
graph_row_start = 0
graph_col_start = 0

COMPLEXITY = {
    "BFS": ("O(V + E)", "O(V)"),
    "DFS": ("O(V + E)", "O(V)"),
    "Dijkstra": ("O(E log E)", "O(V + E)"),
    "A*": ("O(E log E) worst-case", "O(V + E)"),
}


def _layout(rect: pygame.Rect) -> tuple[pygame.Rect, pygame.Rect]:
    panel_width = max(250, min(330, rect.width // 3))
    return (
        pygame.Rect(rect.x, rect.y, rect.width - panel_width, rect.height),
        pygame.Rect(rect.right - panel_width, rect.y, panel_width, rect.height),
    )


def _handle_button(label: str) -> None:
    """Apply a playback or algorithm-selection action to the shared session."""
    if label.startswith("Algorithm:"):
        algorithms = tuple(SEARCHES)
        index = algorithms.index(session.algorithm)
        session.algorithm = algorithms[(index + 1) % len(algorithms)]
        session.reset_search()
    elif label == "Play":
        if session.running and session.paused:
            session.toggle_pause()
        else:
            try:
                session.start_search(session.algorithm)
            except ValueError as exc:
                # Endpoint errors are surfaced in the shared result/status panel.
                session.invalidate_search()
                session.error = str(exc)
    elif label == "Pause":
        if session.running and not session.paused:
            session.toggle_pause()
    elif label == "Step":
        if session.running:
            session.paused = True
            session.advance()
    elif label == "Reset":
        session.reset_search()
    elif label == "Speed -":
        session.speed = min(30, session.speed + 1)
    elif label == "Speed +":
        session.speed = max(1, session.speed - 1)


def handle_event(event: pygame.event.Event, app: "PathFinderApp") -> None:
    """Dispatch clicks and keyboard playback controls."""
    global graph_row_start, graph_col_start
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        for label, rect in buttons.items():
            if rect.collidepoint(event.pos):
                _handle_button(label)
                return
    elif event.type == pygame.KEYDOWN:
        vertex_count = session.maze.rows * session.maze.cols
        if event.key == pygame.K_UP:
            graph_row_start = max(0, graph_row_start - 4)
        elif event.key == pygame.K_DOWN:
            graph_row_start = min(max(0, vertex_count - 4), graph_row_start + 4)
        elif event.key == pygame.K_LEFT:
            graph_col_start = max(0, graph_col_start - 6)
        elif event.key == pygame.K_RIGHT:
            graph_col_start = min(max(0, vertex_count - 6), graph_col_start + 6)
        elif event.key == pygame.K_SPACE:
            if session.running:
                session.toggle_pause()
            else:
                _handle_button("Play")
        elif event.key == pygame.K_n and session.running:
            session.paused = True
            session.advance()
        elif event.key == pygame.K_r:
            session.reset_search()


def render(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Render the canonical maze, shared search, and its graph representation."""
    global graph_row_start, graph_col_start
    maze_studio.sync_canonical_state()
    canvas, panel = _layout(rect)
    pygame.draw.rect(surface, components.CONTENT_BG, canvas)
    pygame.draw.rect(surface, components.SIDEBAR_BG, panel)

    grid = session.maze
    margin = 12
    cell_size = max(1, min((canvas.width - 2 * margin) // grid.cols, (canvas.height - 2 * margin) // grid.rows))
    origin_x = canvas.x + (canvas.width - cell_size * grid.cols) // 2
    origin_y = canvas.y + (canvas.height - cell_size * grid.rows) // 2
    frontier_coords = {item.coord for item in session.frontier}
    path_coords = set(session.path)
    for cell in grid.all_cells():
        coord = (cell.row, cell.col)
        x = origin_x + cell.col * cell_size
        y = origin_y + cell.row * cell_size
        color = None
        if coord in session.visited:
            color = (75, 110, 150)
        if coord in frontier_coords:
            color = (230, 170, 55)
        if coord in path_coords:
            color = (40, 190, 170)
        if coord == session.current:
            color = (235, 105, 50)
        if coord == session.start:
            color = (0, 200, 0)
        if coord == session.goal:
            color = (200, 0, 0)
        if color is not None:
            pygame.draw.rect(surface, color, (x + 2, y + 2, max(1, cell_size - 4), max(1, cell_size - 4)))
        if coord in session.terrain_costs:
            font_cost = pygame.font.SysFont(None, 14)
            txt = font_cost.render(f"{session.terrain_costs[coord]:g}", True, (245, 220, 255))
            surface.blit(txt, (x + 2, y + 2))
        wall_color = (200, 200, 210)
        walls = cell.walls
        if walls["top"]:
            pygame.draw.line(surface, wall_color, (x, y), (x + cell_size, y), 2)
        if walls["right"]:
            pygame.draw.line(surface, wall_color, (x + cell_size, y), (x + cell_size, y + cell_size), 2)
        if walls["bottom"]:
            pygame.draw.line(surface, wall_color, (x, y + cell_size), (x + cell_size, y + cell_size), 2)
        if walls["left"]:
            pygame.draw.line(surface, wall_color, (x, y), (x, y + cell_size), 2)

    y = panel.y + 8
    labels = (f"Algorithm: {session.algorithm}", "Play", "Pause", "Step", "Reset", "Speed -", "Speed +")
    buttons.clear()
    for label in labels:
        button_rect = pygame.Rect(panel.x + 8, y, panel.width - 16, 24)
        buttons[label] = button_rect
        components.draw_button(surface, button_rect, label, mouse_pos=pygame.mouse.get_pos())
        y += 28

    font = pygame.font.SysFont(None, 17)
    result = session.result
    found = "—" if result is None else ("Yes" if result.found else "No")
    path_length = "—" if result is None or result.path_length is None else str(result.path_length)
    cost = "—" if result is None or result.total_cost is None else f"{result.total_cost:g}"
    state = "Running" if session.running and not session.paused else "Paused" if session.running else "Idle"
    complexity, space = COMPLEXITY[session.algorithm]
    lines = [
        f"Playback: {state}",
        f"Current cell: {session.current}",
        f"Explored: {len(session.visited)}",
        f"Frontier: {len(session.frontier)}",
        f"Found: {found}   Length: {path_length}",
        f"Path cost: {cost}",
        f"Elapsed: {session.elapsed_seconds:.3f}s",
        f"Complexity: {complexity} / {space}",
        f"Step: {len(session.events)}",
        f"Operation: {session.explanation}",
    ]
    error = getattr(session, "error", None)
    if error:
        lines.append(f"Error: {error}")
    for line in lines:
        if y >= panel.bottom - 18:
            break
        surface.blit(font.render(line[:38], True, components.TEXT_COLOR), (panel.x + 8, y))
        y += 18

    graph = session.graph()
    vertices = graph.vertices()
    adjacency = graph.adjacency_list()
    edge_total = sum(len(neighbors) for neighbors in adjacency.values())
    graph_row_start = min(graph_row_start, max(0, len(vertices) - 1))
    graph_col_start = min(graph_col_start, max(0, len(vertices) - 1))
    overlay = pygame.Rect(canvas.x + 8, canvas.y + 8, min(270, canvas.width - 16), min(230, canvas.height - 16))
    pygame.draw.rect(surface, (35, 35, 48), overlay, border_radius=5)
    components.draw_text(surface,     f"Maze graph: {len(vertices)} vertices, {edge_total // 2} edges", (overlay.x + 8, overlay.y + 6), pygame.font.SysFont(None, 17, bold=True))
    list_font = pygame.font.SysFont(None, 15)
    for index, vertex in enumerate(vertices[graph_row_start:graph_row_start + 6]):
        neighbors = ", ".join(f"{target}:{weight:g}" for target, weight in adjacency[vertex][:5])
        text = f"{vertex}: {neighbors or '—'}"
        surface.blit(list_font.render(text[:34], True, components.SUBTEXT_COLOR), (overlay.x + 8, overlay.y + 27 + index * 17))

    matrix_rows = vertices[graph_row_start:graph_row_start + 4]
    matrix_cols = vertices[graph_col_start:graph_col_start + 6]
    matrix_y = overlay.bottom - (len(matrix_rows) + 2) * 13 - 5
    surface.blit(list_font.render(f"Matrix r{graph_row_start + 1} c{graph_col_start + 1}; arrows browse", True, components.SUBTEXT_COLOR), (overlay.x + 8, matrix_y))
    for row, source in enumerate(matrix_rows):
        values = " ".join(
            "·" if graph.edge_weight(source, target) is None
            else f"{graph.edge_weight(source, target):g}"
            for target in matrix_cols
        )
        surface.blit(list_font.render(f"{source} {values}", True, components.TEXT_COLOR), (overlay.x + 8, matrix_y + 13 + row * 13))
