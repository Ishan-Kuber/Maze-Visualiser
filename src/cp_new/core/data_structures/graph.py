"""Core graph data structure with no Pygame dependencies."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Generic, Hashable, TypeVar

T = TypeVar("T", bound=Hashable)


class Graph(Generic[T]):
    """A directed or undirected weighted graph."""

    def __init__(self, directed: bool = False) -> None:
        """Create an empty graph.

        Args:
            directed: Whether added edges have direction.
        """
        self.directed = directed
        self._adjacency: dict[T, dict[T, float]] = {}

    def add_vertex(self, vertex: T) -> None:
        """Add a vertex, preserving existing vertices."""
        self._adjacency.setdefault(vertex, {})

    def remove_vertex(self, vertex: T) -> None:
        """Remove a vertex and every incident edge."""
        if vertex not in self._adjacency:
            return
        del self._adjacency[vertex]
        for neighbors in self._adjacency.values():
            neighbors.pop(vertex, None)

    def add_edge(self, source: T, target: T, weight: float = 1.0) -> None:
        """Add or update an edge between two vertices."""
        if source not in self._adjacency or target not in self._adjacency:
            raise KeyError("Both vertices must exist")
        if source == target:
            raise ValueError("Loops are not supported")
        if weight < 0:
            raise ValueError("Graph edge weight must be non-negative")
        self._adjacency[source][target] = float(weight)
        if not self.directed:
            self._adjacency[target][source] = float(weight)

    def remove_edge(self, source: T, target: T) -> None:
        """Remove an edge between two vertices."""
        if source in self._adjacency:
            self._adjacency[source].pop(target, None)
        if not self.directed and target in self._adjacency:
            self._adjacency[target].pop(source, None)

    def has_edge(self, source: T, target: T) -> bool:
        """Return whether an edge exists."""
        return target in self._adjacency.get(source, {})

    def edge_weight(self, source: T, target: T) -> float | None:
        """Return an edge weight, or ``None`` if no edge exists."""
        return self._adjacency.get(source, {}).get(target)

    def vertices(self) -> list[T]:
        """Return vertices in insertion order."""
        return list(self._adjacency)

    def neighbors(self, vertex: T) -> Iterator[T]:
        """Iterate over neighbors of a vertex."""
        yield from self._adjacency.get(vertex, {})

    def adjacency_list(self) -> dict[T, list[tuple[T, float]]]:
        """Return the graph as an adjacency list."""
        return {
            vertex: list(neighbors.items())
            for vertex, neighbors in self._adjacency.items()
        }

    def adjacency_matrix(self) -> tuple[list[T], list[list[float | None]]]:
        """Return vertices and a corresponding weighted adjacency matrix."""
        vertices = self.vertices()
        matrix = [
            [self.edge_weight(source, target) for target in vertices]
            for source in vertices
        ]
        return vertices, matrix

    def clear(self) -> None:
        """Remove every vertex and edge."""
        self._adjacency.clear()

    def __len__(self) -> int:
        """Return the number of vertices."""
        return len(self._adjacency)
