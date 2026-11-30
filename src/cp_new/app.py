"""Application core for PATHFINDER.

This module defines :class:`PathFinderApp` which owns the main pygame window,
handles the event loop, maintains the selected workspace and delegates all
rendering to the UI components.

The design follows the architecture laid out in ``ARCHITECTURE.md`` – the
application logic lives here, rendering lives in ``ui/rendering`` and the UI
components are reusable helpers.
"""

import pygame
from typing import Callable, Tuple

from .ui.components import draw_sidebar, draw_header, draw_content_panel
from .ui.workspaces import (
    maze_studio,
    graph_explorer,
    tree_explorer,
    ds_lab,
)

# Constants for layout proportions (relative to window size)
SIDEBAR_RATIO = 0.18  # 18% of width for the left navigation pane
HEADER_HEIGHT = 50    # Fixed height for the workspace header
MIN_WIDTH = 800
MIN_HEIGHT = 600

WORKSPACES = {
    "Maze Studio": maze_studio.render,
    "Graph Explorer": graph_explorer.render,
    "Tree Explorer": tree_explorer.render,
    "Data Structure Lab": ds_lab.render,
}


class PathFinderApp:
    """Top‑level pygame application.

    Attributes
    ----------
    screen: pygame.Surface
        The main display surface.
    clock: pygame.time.Clock
        Clock used to cap the frame‑rate.
    running: bool
        Flag controlling the main loop.
    active_workspace: str
        Name of the currently selected workspace.
    """

    def __init__(self) -> None:
        pygame.display.set_caption("PATHFINDER – Data Structures & Algorithms Visualiser")
        self.screen = pygame.display.set_mode((1440, 900), pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.running = True
        # Default workspace on start‑up
        self.active_workspace = "Maze Studio"

    # ---------------------------------------------------------------------
    # Event handling
    # ---------------------------------------------------------------------
    def _handle_events(self) -> None:
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.VIDEORESIZE:
                # Enforce minimum size
                w = max(event.w, MIN_WIDTH)
                h = max(event.h, MIN_HEIGHT)
                self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                # Left click – check if a sidebar item was clicked
                self._process_sidebar_click(mouse_pos)
        # Store mouse position for hover rendering (used by components)
        self._mouse_pos = mouse_pos

    def _process_sidebar_click(self, mouse_pos: Tuple[int, int]) -> None:
        width, height = self.screen.get_size()
        sidebar_width = int(width * SIDEBAR_RATIO)
        # Calculate which item index was clicked based on y coordinate
        item_height = 40  # matches the component implementation
        rel_y = mouse_pos[1]
        if 0 <= rel_y < len(WORKSPACES) * item_height and mouse_pos[0] <= sidebar_width:
            idx = rel_y // item_height
            workspace_name = list(WORKSPACES.keys())[idx]
            self.active_workspace = workspace_name

    # ---------------------------------------------------------------------
    # Rendering
    # ---------------------------------------------------------------------
    def _render(self) -> None:
        # Fill background
        from .ui.rendering.constants import BG_COLOR
        self.screen.fill(BG_COLOR)

        width, height = self.screen.get_size()
        sidebar_width = int(width * SIDEBAR_RATIO)
        content_x = sidebar_width
        content_width = width - sidebar_width

        # Sidebar rectangle
        sidebar_rect = pygame.Rect(0, 0, sidebar_width, height)
        draw_sidebar(
            self.screen,
            sidebar_rect,
            list(WORKSPACES.keys()),
            self.active_workspace,
            on_click=lambda name: None,  # click handling done elsewhere
            mouse_pos=self._mouse_pos,
        )

        # Header rectangle (top of content area)
        header_rect = pygame.Rect(content_x, 0, content_width, HEADER_HEIGHT)
        draw_header(self.screen, header_rect, self.active_workspace)

        # Content panel rectangle (below header)
        content_rect = pygame.Rect(
            content_x,
            HEADER_HEIGHT,
            content_width,
            height - HEADER_HEIGHT,
        )
        # Delegate workspace‑specific rendering
        render_fn: Callable[[pygame.Surface, pygame.Rect], None] = WORKSPACES[self.active_workspace]
        draw_content_panel(self.screen, content_rect, render_fn)

        pygame.display.flip()

    # ---------------------------------------------------------------------
    # Main loop
    # ---------------------------------------------------------------------
    def run(self) -> None:
        """Run the application until the user quits.

        The loop caps the frame‑rate at 60 FPS to keep CPU usage modest.
        """
        while self.running:
            self._handle_events()
            self._render()
            self.clock.tick(60)  # 60 FPS cap
