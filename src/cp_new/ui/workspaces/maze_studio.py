"""Maze Studio workspace placeholder.

Provides a ``render`` function that draws a title, description and an empty‑state
message.
"""

import pygame
from .. import components  # import shared UI components


def render(surface: pygame.Surface, rect: pygame.Rect) -> None:
    """Render the Maze Studio placeholder UI inside ``rect``.

    The function uses the shared UI components utilities for text rendering.
    """
    # Fill with a subtle background (reuse CONTENT_BG from constants via components)
    pygame.draw.rect(surface, (45, 45, 60), rect)
    # Title
    font_title = pygame.font.SysFont(None, 32, bold=True)
    components.draw_text(
        surface,
        "Maze Studio",
        (rect.x + 20, rect.y + 20),
        font_title,
    )
    # Description
    font_desc = pygame.font.SysFont(None, 22)
    components.draw_text(
        surface,
        "Explore maze generation and path‑finding algorithms.",
        (rect.x + 20, rect.y + 70),
        font_desc,
    )
    # Empty‑state hint
    font_hint = pygame.font.SysFont(None, 20)
    components.draw_text(
        surface,
        "(Algorithms will be displayed here in later phases)",
        (rect.x + 20, rect.y + 120),
        font_hint,
        color=(180, 180, 190),
    )
