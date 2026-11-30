"""Inspector for the actual parent tree of the active maze search."""

import pygame
from typing import TYPE_CHECKING

from .. import components
from . import graph_explorer
from . import maze_studio

if TYPE_CHECKING:
    from ...app import PathFinderApp

session = maze_studio.session
buttons: dict[str, pygame.Rect] = {}
scroll_offset = 0


def _handle_button(label: str) -> None:
    """Delegate controls to the shared pathfinding playback."""
    graph_explorer._handle_button(label)


def handle_event(event: pygame.event.Event, app: "PathFinderApp") -> None:
    """Handle shared playback controls for the search-tree view."""
    global scroll_offset
    if event.type == pygame.MOUSEBUTTONDOWN and event.button in (4, 5):
        scroll_offset = max(0, scroll_offset + (3 if event.button == 5 else -3))
    elif event.type == pygame.MOUSEWHEEL:
        scroll_offset = max(0, scroll_offset - event.y * 3)
    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        for label, rect in buttons.items():
            if rect.collidepoint(event.pos):
                _handle_button(label)
                return
    elif event.type == pygame.KEYDOWN:
        graph_explorer.handle_event(event, app)


def _layout(rect: pygame.Rect) -> tuple[pygame.Rect, pygame.Rect]:
    panel_width = max(245, min(315, rect.width // 3))
    return (
        pygame.Rect(rect.x, rect.y, rect.width - panel_width, rect.height),
        pygame.Rect(rect.right - panel_width, rect.y, panel_width, rect.height),
    )


def render(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Display discovered cells and their true parent-child relationships."""
    maze_studio.sync_canonical_state()
    canvas, panel = _layout(rect)
    pygame.draw.rect(surface, components.CONTENT_BG, canvas)
    pygame.draw.rect(surface, components.SIDEBAR_BG, panel)

    nodes = set(session.visited)
    nodes.update(item.coord for item in session.frontier)
    nodes.update(session.parents)
    nodes.update(session.parents.values())
    if session.start in session.depths:
        nodes.add(session.start)
    levels: dict[int, list[tuple[int, int]]] = {}
    for coord in nodes:
        levels.setdefault(session.depths.get(coord, 0), []).append(coord)
    for level in levels.values():
        level.sort()

    positions: dict[tuple[int, int], tuple[int, int]] = {}
    top = canvas.y + 35
    available_h = max(1, canvas.height - 70)
    level_gap = min(58, max(28, available_h // max(1, len(levels))))
    for depth, level_nodes in levels.items():
        y = top + (depth - scroll_offset) * level_gap
        gap = canvas.width / (len(level_nodes) + 1)
        for index, coord in enumerate(level_nodes):
            positions[coord] = (int(canvas.x + gap * (index + 1)), y)

    path_edges = set(zip(session.path, session.path[1:]))
    surface.set_clip(canvas)
    for child, parent in session.parents.items():
        if parent not in positions or child not in positions:
            continue
        color = (40, 190, 170) if (parent, child) in path_edges else (125, 135, 155)
        pygame.draw.line(surface, color, positions[parent], positions[child], 2)

    radius = max(7, min(15, canvas.width // max(16, 2 * max((len(v) for v in levels.values()), default=1))))
    font = pygame.font.SysFont(None, 14)
    for coord, center in positions.items():
        color = (75, 190, 125) if coord in session.visited else (230, 170, 55)
        if coord in session.path:
            color = (40, 190, 170)
        if coord == session.current:
            color = (235, 105, 50)
        if coord == session.start:
            color = (0, 200, 0)
        if coord == session.goal:
            color = (200, 0, 0)
        pygame.draw.circle(surface, color, center, radius)
        label = f"{coord[0]},{coord[1]}"
        rendered = font.render(label, True, components.TEXT_COLOR)
        surface.blit(rendered, (center[0] - rendered.get_width() // 2, center[1] + radius + 1))
    surface.set_clip(None)

    y = panel.y + 8
    labels = (f"Algorithm: {session.algorithm}", "Play", "Pause", "Step", "Reset", "Speed -", "Speed +")
    buttons.clear()
    for label in labels:
        button_rect = pygame.Rect(panel.x + 8, y, panel.width - 16, 24)
        buttons[label] = button_rect
        components.draw_button(surface, button_rect, label, mouse_pos=pygame.mouse.get_pos())
        y += 28

    result = session.result
    stats = [
        "Search tree (not a binary tree)",
        f"Discovered nodes: {len(nodes)}",
        f"Explored nodes: {len(session.visited)}",
        f"Tree edges: {len(session.parents)}",
        f"Current: {session.current}",
        f"Depth: {session.depths.get(session.current, '—') if session.current else '—'}",
        f"Destination found: {result.found if result else '—'}",
        f"Route: {' -> '.join(map(str, session.path)) if session.path else '—'}",
        "A node's parent is the cell that first discovered it.",
    ]
    info_font = pygame.font.SysFont(None, 16)
    for line in stats:
        if y >= panel.bottom - 17:
            break
        surface.blit(info_font.render(line, True, components.TEXT_COLOR), (panel.x + 8, y))
        y += 18
