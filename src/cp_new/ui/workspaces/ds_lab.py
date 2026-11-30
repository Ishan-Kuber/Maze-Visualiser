"""Data Structure Lab workspace placeholder.

Provides a ``render`` function that draws a title, description and an empty‑state
message for the data‑structure visualisation workspace.
"""

import pygame
from .. import components


def render(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Render the Data Structure Lab placeholder UI inside ``rect``.

    Uses shared UI components for consistent look‑and‑feel.
    """
    pygame.draw.rect(surface, (45, 45, 60), rect)
    font_title = pygame.font.SysFont(None, 32, bold=True)
    components.draw_text(
        surface,
        "Data Structure Lab",
        (rect.x + 20, rect.y + 20),
        font_title,
    )
    font_desc = pygame.font.SysFont(None, 22)
    components.draw_text(
        surface,
        "Experiment with stacks, queues, linked lists and min‑heaps.",
        (rect.x + 20, rect.y + 70),
        font_desc,
    )
    font_hint = pygame.font.SysFont(None, 20)
    components.draw_text(
        surface,
        "(DS visualisations will appear here in later phases)",
        (rect.x + 20, rect.y + 120),
        font_hint,
        color=(180, 180, 190),
    )
