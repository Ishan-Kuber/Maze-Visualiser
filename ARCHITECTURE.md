# Architecture

PATHFINDER separates reusable algorithms and data structures from Pygame
rendering and input handling.

## Core

- `core/data_structures/` contains MazeGrid, the weighted graph representation,
  and reusable Stack, Queue, Linked List, and Min-Heap implementations. These
  modules do not import Pygame.
- `core/algorithms/` contains algorithms that operate on core structures and
  yield model events. `maze_generator.py` uses the shared Stack and emits
  visit, wall-removal, and backtrack events. `maze_pathfinding.py` implements
  BFS, DFS, Dijkstra, and A* over traversable maze passages; its events expose
  frontier, expansion, path, and completion changes.
- `core/models/maze_session.py` is the single source of truth for maze
  dimensions, walls, endpoints, player position, terrain, and pathfinding
  playback. It retains event history, current frontier, visited cells, parent
  links, scores, and results. Its graph view is derived from traversable
  passages, with destination-cell terrain costs.
- `core/models/events.py` contains lightweight event dataclasses consumed by
  the shared session and UI.

## UI

- `app.py` owns the decorated, resizable Pygame window, event loop, sidebar,
  active workspace, shared content layout, and advances the one session search
  once per frame regardless of the active tab.
- `ui/components.py` and `ui/rendering/` contain reusable controls and theme
  values.
- `ui/workspaces/maze_studio.py` edits the canonical maze and publishes edits
  to the shared session.
- `ui/workspaces/graph_explorer.py` renders the maze graph and controls the
  shared pathfinding playback.
- `ui/workspaces/tree_explorer.py` renders the discovered cell-parent tree from
  that same run; it is not an unrelated binary tree.
- `ui/workspaces/ds_lab.py` inspects the active search's frontier, visited set,
  parent links, and algorithm scores from the same run.

## Tests

`tests/` mirrors the algorithm, data-structure, and UI areas. Test subfolders
are Python packages so `unittest discover` can recurse into them from the
repository root.
