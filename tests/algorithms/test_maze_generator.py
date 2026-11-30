import unittest
import random
from cp_new.core.data_structures.maze import MazeGrid, Coord
from cp_new.core.algorithms.maze_generator import generate_maze
from cp_new.core.models.events import MazeCellVisit, MazeWallRemoved, MazeBacktrack

class TestMazeGeneration(unittest.TestCase):
    def setUp(self):
        random.seed(0)  # deterministic for each test
        self.rows, self.cols = 5, 5
        self.grid = MazeGrid(self.rows, self.cols)
        self.start = (0, 0)

    def test_grid_creation(self):
        self.assertEqual(self.grid.rows, self.rows)
        self.assertEqual(self.grid.cols, self.cols)
        # All walls present initially
        for cell in self.grid.all_cells():
            self.assertTrue(all(cell.walls.values()))

    def test_coordinate_validation(self):
        self.assertTrue(self.grid.in_bounds((0,0)))
        self.assertTrue(self.grid.in_bounds((self.rows-1, self.cols-1)))
        self.assertFalse(self.grid.in_bounds((-1,0)))
        self.assertFalse(self.grid.in_bounds((self.rows, 0)))

    def test_neighbour_retrieval(self):
        # Corner cell (0,0) should have two neighbours
        neighbours = self.grid.neighbours((0,0))
        self.assertEqual(len(neighbours), 2)
        dirs = {d for d,_ in neighbours}
        self.assertSetEqual(dirs, {"right", "bottom"})
        # Center cell should have four neighbours
        centre = (self.rows//2, self.cols//2)
        self.assertEqual(len(self.grid.neighbours(centre)), 4)

    def test_maze_generation_connectivity(self):
        # Run generator fully and collect events
        events = list(generate_maze(self.grid, self.start))
        # Ensure we visited every cell
        visited_cells = {e.coord for e in events if isinstance(e, MazeCellVisit)}
        self.assertEqual(len(visited_cells), self.rows * self.cols)
        # After generation, every cell should be reachable from start via accessible neighbours
        # Perform a BFS using the accessible neighbours method
        from collections import deque
        seen = set()
        q = deque([self.start])
        while q:
            cur = q.popleft()
            if cur in seen:
                continue
            seen.add(cur)
            for nb in self.grid.accessible_neighbours(cur):
                if nb not in seen:
                    q.append(nb)
        self.assertEqual(len(seen), self.rows * self.cols)

    def test_wall_consistency(self):
        # Run generator
        list(generate_maze(self.grid, self.start))
        # For each pair of adjacent cells, walls should be consistent
        for r in range(self.rows):
            for c in range(self.cols):
                cell = self.grid.cell_at((r,c))
                # Right neighbour
                if c + 1 < self.cols:
                    right = self.grid.cell_at((r, c+1))
                    self.assertEqual(cell.walls["right"], right.walls["left"])  # both should be same
                # Bottom neighbour
                if r + 1 < self.rows:
                    bottom = self.grid.cell_at((r+1, c))
                    self.assertEqual(cell.walls["bottom"], bottom.walls["top"])

if __name__ == "__main__":
    unittest.main()
