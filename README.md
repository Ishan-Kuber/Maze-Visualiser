# PATHFINDER

PATHFINDER is an educational Python and Pygame CE application centered on one
interactive maze. Generation, pathfinding, the search tree, and the algorithm's
data structures all inspect the same maze and playback.

## Current implementation

- **Maze Studio:** generate and edit the canonical maze, adjust dimensions,
  set start/destination, add weighted terrain, and move the player.
- **Pathfinding:** inspect the same maze as a weighted graph and animate BFS,
  DFS, Dijkstra, or A*. Playback supports play, pause, step, reset, and speed.
- **Search Tree:** inspect the actual parent-child discovery tree of the active
  run. This is a general search tree with no binary-child restriction.
- **Data Structures:** watch the active algorithm's queue, stack, or priority
  frontier together with its visited set, parents, and scores.
- **Maze graph:** adjacency lists and a matrix are derived from open passages;
  directed arc weights equal the cost of entering the destination terrain cell.
- **Core data structures:** manually implemented MazeGrid, Graph, Stack, Queue,
  and Min-Heap. BFS/DFS and Dijkstra/A* use the shared Queue/Stack and Min-Heap
  implementations respectively.

The structures are implemented in `src/cp_new/core/data_structures/` without
third-party DSA libraries. Their intended costs are: Stack push/pop O(1);
Queue enqueue O(1) and amortized dequeue O(1); Linked List head insertion and
tail append O(1), indexed operations O(n); Min-Heap insert/extract O(log n) and
bottom-up heapify O(n).

`MazeSession` owns the shared maze and one event-driven pathfinding execution.
All tabs observe its live frontier, explored cells, parent mapping, scores,
solution, and completion result. Editing or resizing the maze invalidates that
execution. BFS guarantees a shortest path when passages have unit cost; DFS
does not guarantee a shortest path. Dijkstra and A* use non-negative terrain
entry costs; A* uses Manhattan distance scaled by the minimum entry cost.

## Requirements and launch

The project requires Python 3.15 or newer as declared in `pyproject.toml`, uv,
and Pygame CE. From the repository root:

```powershell
uv sync
uv run python -m cp_new.entrypoint
```

The application opens in Maze Studio. Use the sidebar to move between Maze
Studio, Pathfinding, Search Tree, and Data Structures; the active search is
shared across all four.

## Tests

Run the complete test suite from the repository root:

```powershell
uv run python -m unittest discover -s tests -p "test_*.py" -v
```