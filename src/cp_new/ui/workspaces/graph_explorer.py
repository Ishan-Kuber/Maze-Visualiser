"""Graph Explorer workspace placeholder.

Provides a ``render`` function that draws a title, description and an empty‑state
message for the graph visualisation workspace.
"""

import pygame
from .. import components


def render(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Render the Graph Explorer placeholder UI inside ``rect``.

    Uses shared UI components for consistent look‑and‑feel.
    """
    # Background
    pygame.draw.rect(surface, (45, 45, 60), rect)
    # Title
    font_title = pygame.font.SysFont(None, 32, bold=True)
    components.draw_text(
        surface,
        "Graph Explorer",
        (rect.x + 20, rect.y + 20),
        font_title,
    )
    # Description
    font_desc = pygame.font.SysFont(None, 22)
    components.draw_text(
        surface,
        "Create and explore graphs – adjacency matrices, lists, BFS, DFS, topological sort.",
        (rect.x + 20, rect.y + 70),
        font_desc,
    )
    # Empty‑state hint
    font_hint = pygame.font.SysFont(None, 20)
    components.draw_text(
        surface,
        "(Graph algorithms will appear here in later phases)",
        (rect.x + 20, rect.y + 120),
        font_hint,
        color=(180, 180, 190),
    )
