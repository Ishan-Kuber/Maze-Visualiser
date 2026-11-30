"""Reusable UI components for PATHFINDER.

All functions receive a ``pygame.Surface`` to draw on and the rectangle
(`pygame.Rect`) that defines the area they should occupy.  They are deliberately
lightweight – no class hierarchy – to keep the rendering code simple and easy
to test.
"""

import pygame
from typing import Callable, List, Tuple

from .rendering.constants import (
    BG_COLOR,
    SIDEBAR_BG,
    HEADER_BG,
    CONTENT_BG,
    ACCENT,
    TEXT_COLOR,
    SUBTEXT_COLOR,
)

# ---------------------------------------------------------------------------
# Layout helpers
# ---------------------------------------------------------------------------

def draw_text(
    surface: pygame.Surface,
    text: str,
    pos: Tuple[int, int],
    font: pygame.font.Font,
    color: Tuple[int, int, int] = TEXT_COLOR,
) -> None:
    """Render ``text`` at ``pos`` using ``font``.

    ``pos`` is the top‑left coordinate.  The function does not return anything
    and deliberately does not blit a background – callers are expected to have
    filled the area already.
    """
    txt_surface = font.render(text, True, color)
    surface.blit(txt_surface, pos)

# ---------------------------------------------------------------------------
# Sidebar navigation
# ---------------------------------------------------------------------------

def draw_sidebar(
    surface: pygame.Surface,
    rect: pygame.Rect,
    options: List[str],
    active: str,
    on_click: Callable[[str], None],
    mouse_pos: Tuple[int, int],
) -> None:
    """Draw a vertical navigation sidebar.

    * ``options`` – list of workspace names.
    * ``active`` – the currently selected workspace.
    * ``on_click`` – callback invoked with the option name when the user clicks
      inside its item rectangle.
    * ``mouse_pos`` – current mouse coordinates (used for hover state).
    """
    pygame.draw.rect(surface, SIDEBAR_BG, rect)
    font = pygame.font.SysFont(None, 24)
    item_height = 40
    for idx, name in enumerate(options):
        item_rect = pygame.Rect(
            rect.x,
            rect.y + idx * item_height,
            rect.width,
            item_height,
        )
        # Hover / active colours
        if name == active:
            bg = ACCENT
        elif item_rect.collidepoint(mouse_pos):
            bg = tuple(min(c + 20, 255) for c in SIDEBAR_BG)
        else:
            bg = SIDEBAR_BG
        pygame.draw.rect(surface, bg, item_rect)
        # Text centre‑aligned vertically
        txt = name.replace("_", " ").title()
        txt_surf = font.render(txt, True, TEXT_COLOR)
        txt_x = item_rect.x + 10
        txt_y = item_rect.centery - txt_surf.get_height() // 2
        surface.blit(txt_surf, (txt_x, txt_y))
        # Click handling is performed in the main app loop.

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

def draw_header(
    surface: pygame.Surface,
    rect: pygame.Rect,
    title: str,
) -> None:
    """Draw the workspace header at the top of the content area."""
    pygame.draw.rect(surface, HEADER_BG, rect)
    font = pygame.font.SysFont(None, 28, bold=True)
    draw_text(
        surface,
        title,
        (rect.x + 10, rect.y + rect.height // 2 - 12),
        font,
        TEXT_COLOR,
    )

# ---------------------------------------------------------------------------
# Content panel (placeholder area)
# ---------------------------------------------------------------------------

def draw_content_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    render_fn: Callable[[pygame.Surface, pygame.Rect], None],
) -> None:
    """Draw a bounded content panel and delegate the interior rendering.

    ``render_fn`` is called with the same ``surface`` and ``rect`` to draw the
    workspace‑specific placeholder UI.
    """
    pygame.draw.rect(surface, CONTENT_BG, rect)
    render_fn(surface, rect)

# ---------------------------------------------------------------------------
# Simple button (future extension)
# ---------------------------------------------------------------------------

def draw_button(
    surface: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    enabled: bool = True,
    mouse_pos: Tuple[int, int] | None = None,
) -> None:
    """Render a rectangular button with a label.

    The button colour changes on hover when ``mouse_pos`` is supplied.
    """
    base = ACCENT if enabled else (100, 100, 110)
    if mouse_pos and rect.collidepoint(mouse_pos):
        base = tuple(min(c + 30, 255) for c in base)
    pygame.draw.rect(surface, base, rect, border_radius=4)
    font = pygame.font.SysFont(None, 20)
    txt_surf = font.render(label, True, TEXT_COLOR)
    txt_x = rect.x + (rect.width - txt_surf.get_width()) // 2
    txt_y = rect.y + (rect.height - txt_surf.get_height()) // 2
    surface.blit(txt_surf, (txt_x, txt_y))


def draw_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    title: str,
    mouse_pos: Tuple[int, int] | None = None,
) -> pygame.Rect:
    """Draw a titled control panel and return its content area."""
    pygame.draw.rect(surface, SIDEBAR_BG, rect, border_radius=6)
    font = pygame.font.SysFont(None, 22, bold=True)
    draw_text(surface, title, (rect.x + 10, rect.y + 8), font)
    return pygame.Rect(rect.x + 10, rect.y + 36, rect.width - 20, rect.height - 46)


def draw_input(
    surface: pygame.Surface,
    rect: pygame.Rect,
    value: str,
    label: str,
    active: bool = False,
) -> None:
    """Draw a labeled text input and return no value."""
    label_font = pygame.font.SysFont(None, 18)
    draw_text(surface, label, (rect.x, rect.y - 18), label_font, SUBTEXT_COLOR)
    border = ACCENT if active else (120, 120, 135)
    pygame.draw.rect(surface, (35, 35, 48), rect, border_radius=4)
    pygame.draw.rect(surface, border, rect, 2, border_radius=4)
    font = pygame.font.SysFont(None, 20)
    display = value if value else " "
    txt = font.render(display, True, TEXT_COLOR)
    surface.blit(txt, (rect.x + 7, rect.y + (rect.height - txt.get_height()) // 2))
