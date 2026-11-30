"""Entry point for PATHFINDER.

Running ``uv run python -m cp_new.entrypoint`` starts the full Pygame
application with the navigation sidebar and workspace placeholders.
"""

import pygame

from .app import PathFinderApp


def main() -> None:
    """Launch the full Pygame application.

    The previous CLI required a ``--workspace`` flag, but the new UI handles
    navigation internally, so the entry point simply starts the app.
    """
    pygame.init()
    try:
        PathFinderApp().run()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
