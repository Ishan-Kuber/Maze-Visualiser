"""Application core for PATHFINDER.

This module defines :class:`PathFinderApp` which owns the main pygame window,
handles the event loop, maintains the selected workspace and delegates all
rendering to the UI components.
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

# Layout constants
SIDEBAR_RATIO = 0.18  # 18% of width for the left navigation pane
HEADER_HEIGHT = 50    # Fixed height for the workspace header

# Mapping of workspace names to their modules.
WORKSPACES = {
    "Maze Studio": maze_studio,
    "Graph Explorer": graph_explorer,
    "Tree Explorer": tree_explorer,
    "Data Structure Lab": ds_lab,
}

WORKSPACE_LABELS = {
    "Maze Studio": "Maze Studio",
    "Graph Explorer": "Pathfinding",
    "Tree Explorer": "Search Tree",
    "Data Structure Lab": "Data Structures",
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
        Currently selected workspace name.
    """

    def __init__(self) -> None:
        pygame.display.set_caption("PATHFINDER – Data Structures & Algorithms Visualiser")
        display = pygame.display.Info()
        init_w = min(1280, max(1, display.current_w - 80))
        init_h = min(800, max(1, display.current_h - 80))
        self.screen = pygame.display.set_mode((init_w, init_h), pygame.RESIZABLE)
        self.clock = pygame.time.Clock()
        self.running = True
        self.active_workspace = "Maze Studio"
        self._mouse_pos = pygame.mouse.get_pos()
        self._search_frame_counter = 0

    @property
    def content_rect(self) -> pygame.Rect:
        """Return the workspace area using the current display dimensions."""
        width, height = self.screen.get_size()
        sidebar_width = int(width * SIDEBAR_RATIO)
        return pygame.Rect(
            sidebar_width,
            HEADER_HEIGHT,
            width - sidebar_width,
            height - HEADER_HEIGHT,
        )

    # ---------------------------------------------------------------------
    # Event handling
    # ---------------------------------------------------------------------
    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.VIDEORESIZE:
                resized_screen = pygame.display.get_surface()
                if resized_screen is not None:
                    self.screen = resized_screen
            else:
                if hasattr(event, "pos"):
                    self._mouse_pos = event.pos
                if (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and event.button == 1
                    and self._process_sidebar_click(event.pos)
                ):
                    continue
                workspace = WORKSPACES[self.active_workspace]
                handler = getattr(workspace, "handle_event", None)
                if callable(handler):
                    handler(event, self)

    def _process_sidebar_click(self, mouse_pos: Tuple[int, int]) -> bool:
        width, _ = self.screen.get_size()
        sidebar_width = int(width * SIDEBAR_RATIO)
        item_height = 40  # matches the component implementation
        rel_y = mouse_pos[1]
        if (
            0 <= mouse_pos[0] < sidebar_width
            and 0 <= rel_y < len(WORKSPACES) * item_height
        ):
            idx = rel_y // item_height
            workspace_name = list(WORKSPACES.keys())[idx]
            self.active_workspace = workspace_name
            return True
        return False

    # ---------------------------------------------------------------------
    # Rendering
    # ---------------------------------------------------------------------
    def _render(self) -> None:
        from .ui.rendering.constants import BG_COLOR
        maze_studio.sync_canonical_state()
        if maze_studio.session.running and not maze_studio.session.paused:
            self._search_frame_counter += 1
            if self._search_frame_counter >= maze_studio.session.speed:
                maze_studio.session.advance()
                self._search_frame_counter = 0
        else:
            self._search_frame_counter = 0
        self.screen.fill(BG_COLOR)

        width, height = self.screen.get_size()
        sidebar_width = int(width * SIDEBAR_RATIO)
        # Sidebar
        sidebar_rect = pygame.Rect(0, 0, sidebar_width, height)
        draw_sidebar(
            self.screen,
            sidebar_rect,
            [WORKSPACE_LABELS[name] for name in WORKSPACES],
            WORKSPACE_LABELS[self.active_workspace],
            on_click=lambda _name: None,
            mouse_pos=self._mouse_pos,
        )

        # Header
        header_rect = pygame.Rect(
            sidebar_width, 0, width - sidebar_width, HEADER_HEIGHT
        )
        draw_header(
            self.screen,
            header_rect,
            WORKSPACE_LABELS[self.active_workspace],
        )

        # Content panel (workspace area)
        content_rect = self.content_rect
        render_fn: Callable[[pygame.Surface, pygame.Rect], None] = (
            WORKSPACES[self.active_workspace].render
        )
        draw_content_panel(self.screen, content_rect, render_fn)

        pygame.display.flip()

    # ---------------------------------------------------------------------
    # Main loop
    # ---------------------------------------------------------------------
    def run(self) -> None:
        """Run the application until the user quits.

        The loop caps the frame‑rate at 60 FPS.
        """
        while self.running:
            self._handle_events()
            self._render()
            self.clock.tick(60)
