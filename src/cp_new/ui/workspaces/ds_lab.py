"""Live inspector for the data structures used by the active maze search."""

import pygame
from typing import TYPE_CHECKING

from .. import components
from . import graph_explorer, maze_studio

if TYPE_CHECKING:
    from ...app import PathFinderApp

session = maze_studio.session
buttons: dict[str, pygame.Rect] = {}


def handle_event(event: pygame.event.Event, app: "PathFinderApp") -> None:
    """Dispatch shared search playback controls."""
    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        for label, rect in buttons.items():
            if rect.collidepoint(event.pos):
                graph_explorer._handle_button(label)
                return
    elif event.type == pygame.KEYDOWN:
        graph_explorer.handle_event(event, app)


def _layout(rect: pygame.Rect) -> tuple[pygame.Rect, pygame.Rect]:
    panel_width = max(250, min(325, rect.width // 3))
    return (
        pygame.Rect(rect.x, rect.y, rect.width - panel_width, rect.height),
        pygame.Rect(rect.right - panel_width, rect.y, panel_width, rect.height),
    )


def _cell_label(coord: tuple[int, int]) -> str:
    return f"({coord[0]},{coord[1]})"


def render(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Render the frontier, visited cells, scores, and parent mapping."""
    maze_studio.sync_canonical_state()
    canvas, panel = _layout(rect)
    pygame.draw.rect(surface, components.CONTENT_BG, canvas)
    pygame.draw.rect(surface, components.SIDEBAR_BG, panel)

    algorithm = session.algorithm
    frontier = list(session.frontier)
    font = pygame.font.SysFont(None, 18)
    if algorithm == "BFS":
        title = "Queue (front → rear)"
        entries = [_cell_label(item.coord) for item in frontier]
        columns = max(1, min(6, canvas.width // 100))
        for index, value in enumerate(entries):
            row, col = divmod(index, columns)
            box = pygame.Rect(canvas.x + 14 + col * 100, canvas.y + 48 + row * 50, 90, 38)
            pygame.draw.rect(surface, (90, 150, 220), box, border_radius=4)
            surface.blit(font.render(value, True, components.TEXT_COLOR), (box.x + 8, box.y + 10))
        if entries:
            components.draw_text(surface, "FRONT", (canvas.x + 14, canvas.y + 24), font, components.ACCENT)
            rear_index = len(entries) - 1
            rear_row, rear_col = divmod(rear_index, columns)
            components.draw_text(surface, "REAR", (canvas.x + 14 + rear_col * 100, canvas.y + 89 + rear_row * 50), font, components.ACCENT)
    elif algorithm == "DFS":
        title = "Stack (top → bottom)"
        entries = [_cell_label(item.coord) for item in frontier]
        for index, value in enumerate(entries):
            box = pygame.Rect(canvas.centerx - 55, canvas.y + 48 + index * 43, 110, 34)
            pygame.draw.rect(surface, (90, 150, 220), box, border_radius=4)
            surface.blit(font.render(value, True, components.TEXT_COLOR), (box.x + 12, box.y + 8))
            if index == 0:
                components.draw_text(surface, "TOP", (box.right + 8, box.y + 8), font, components.ACCENT)
    else:
        title = "Min-Heap / Priority Queue"
        ordered = sorted(frontier, key=lambda node: (float("inf") if node.priority is None else node.priority, node.coord))
        columns = max(1, min(5, canvas.width // 115))
        for index, item in enumerate(ordered):
            row, col = divmod(index, columns)
            box = pygame.Rect(canvas.x + 12 + col * 115, canvas.y + 48 + row * 48, 105, 36)
            pygame.draw.rect(surface, (90, 150, 220), box, border_radius=4)
            priority = "" if item.priority is None else f"  {item.priority:g}"
            surface.blit(font.render(_cell_label(item.coord) + priority, True, components.TEXT_COLOR), (box.x + 5, box.y + 9))
        components.draw_text(surface, "Active candidates ordered by priority", (canvas.x + 12, canvas.y + 25), font, components.SUBTEXT_COLOR)

    components.draw_text(surface, title, (canvas.x + 12, canvas.y + 8), pygame.font.SysFont(None, 23, bold=True))
    lower_y = canvas.y + canvas.height // 2
    pygame.draw.line(surface, (85, 85, 100), (canvas.x + 10, lower_y), (canvas.right - 10, lower_y), 1)

    visited = sorted(session.visited)
    parent_items = sorted(session.parents.items())
    small = pygame.font.SysFont(None, 16)
    components.draw_text(surface, f"Visited set ({len(visited)})", (canvas.x + 12, lower_y + 8), font, components.ACCENT)
    visited_text = ", ".join(_cell_label(coord) for coord in visited)
    components.draw_text(surface, visited_text[:100], (canvas.x + 12, lower_y + 32), small)
    components.draw_text(surface, f"Parent map ({len(parent_items)} links)", (canvas.x + 12, lower_y + 55), font, components.ACCENT)
    parent_text = "  ".join(f"{_cell_label(child)}←{_cell_label(parent)}" for child, parent in parent_items)
    components.draw_text(surface, parent_text[:125] or "No discoveries yet.", (canvas.x + 12, lower_y + 79), small)

    y = panel.y + 8
    labels = (f"Algorithm: {algorithm}", "Play", "Pause", "Step", "Reset", "Speed -", "Speed +")
    buttons.clear()
    for label in labels:
        button_rect = pygame.Rect(panel.x + 8, y, panel.width - 16, 24)
        buttons[label] = button_rect
        components.draw_button(surface, button_rect, label, mouse_pos=pygame.mouse.get_pos())
        y += 28

    metrics = [
        f"Current cell: {session.current}",
        f"Frontier size: {len(session.frontier)}",
        f"Visited: {len(session.visited)}",
        f"Parents: {len(session.parents)}",
        f"Events: {len(session.events)}",
    ]
    if algorithm in ("Dijkstra", "A*"):
        score_coords = sorted(session.g_scores)
        metrics.append("g: " + ", ".join(f"{_cell_label(c)}={session.g_scores[c]:g}" for c in score_coords[:5]))
    if algorithm == "A*":
        score_coords = sorted(session.h_scores)
        metrics.append("h: " + ", ".join(f"{_cell_label(c)}={session.h_scores[c]:g}" for c in score_coords[:5]))
        metrics.append("f: " + ", ".join(f"{_cell_label(c)}={session.f_scores[c]:g}" for c in score_coords[:5]))
    result = session.result
    if result:
        metrics.extend((f"Complete: {result.found}", f"Path cost: {result.total_cost}"))
    if session.error:
        metrics.append(f"Error: {session.error}")
    info = pygame.font.SysFont(None, 16)
    for line in metrics:
        if y >= panel.bottom - 16:
            break
        surface.blit(info.render(line[:40], True, components.TEXT_COLOR), (panel.x + 8, y))
        y += 18
