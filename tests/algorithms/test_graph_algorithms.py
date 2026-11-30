import unittest

from cp_new.core.data_structures.graph import Graph
from cp_new.core.algorithms.graph_algorithms import (
    breadth_first_search,
    depth_first_search,
    dijkstra,
    topological_sort,
)


class TestGraphAlgorithms(unittest.TestCase):
    def setUp(self) -> None:
        self.graph = Graph[str](directed=False)
        for vertex in ("A", "B", "C", "D"):
            self.graph.add_vertex(vertex)
        self.graph.add_edge("A", "B", 1)
        self.graph.add_edge("A", "C", 4)
        self.graph.add_edge("B", "C", 2)
        self.graph.add_edge("C", "D", 1)

    def test_directed_and_undirected_representations(self) -> None:
        vertices, matrix = self.graph.adjacency_matrix()
        self.assertEqual(vertices, ["A", "B", "C", "D"])
        self.assertEqual(matrix[0][1], 1)
        self.assertEqual(matrix[1][0], 1)
        directed = Graph[str](directed=True)
        directed.add_vertex("A")
        directed.add_vertex("B")
        directed.add_edge("A", "B", 3)
        self.assertTrue(directed.has_edge("A", "B"))
        self.assertFalse(directed.has_edge("B", "A"))

    def test_bfs_and_dfs_event_generators(self) -> None:
        bfs = list(breadth_first_search(self.graph, "A"))
        dfs = list(depth_first_search(self.graph, "A"))
        self.assertIn("A", bfs[-1].order)
        self.assertIn("D", bfs[-1].order)
        self.assertIn("D", dfs[-1].order)

    def test_dijkstra_uses_weighted_edges(self) -> None:
        events = list(dijkstra(self.graph, "A", "D"))
        finished = events[-1]
        self.assertIn("4", finished.explanation)

    def test_topological_sort_rejects_undirected_and_cycles(self) -> None:
        with self.assertRaises(ValueError):
            list(topological_sort(self.graph))
        directed = Graph[str](directed=True)
        for vertex in ("A", "B"):
            directed.add_vertex(vertex)
        directed.add_edge("A", "B")
        directed.add_edge("B", "A")
        events = list(topological_sort(directed))
        self.assertEqual(events[-1].kind, "cycle")


if __name__ == "__main__":
    unittest.main()
