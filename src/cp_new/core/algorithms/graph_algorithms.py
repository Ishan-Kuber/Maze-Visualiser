"""Event-producing graph algorithms."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from ..data_structures.graph import Graph
from ..data_structures.min_heap import MinHeap
from ..data_structures.queue import Queue
from ..data_structures.stack import Stack


@dataclass(frozen=True)
class GraphEvent:
    """One state change emitted by a graph traversal."""

    kind: str
    vertex: object | None = None
    edge: tuple[object, object] | None = None
    order: tuple[object, ...] = ()
    explanation: str = ""


def breadth_first_search(graph: Graph, start: object) -> Iterator[GraphEvent]:
    """Produce BFS events using the shared Queue."""
    if start not in graph.vertices():
        raise ValueError("Starting vertex does not exist")
    queue: Queue[object] = Queue()
    queue.enqueue(start)
    visited = {start}
    order: list[object] = []
    yield GraphEvent("start", start, explanation="Initialize BFS queue with the start vertex")
    while not queue.is_empty():
        vertex = queue.dequeue()
        order.append(vertex)
        yield GraphEvent("visit", vertex, order=tuple(order), explanation=f"Dequeue and visit {vertex}")
        for neighbor in graph.neighbors(vertex):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.enqueue(neighbor)
                yield GraphEvent("edge", vertex, (vertex, neighbor), tuple(order), f"Discover {neighbor}")
    yield GraphEvent("finished", order=tuple(order), explanation="BFS is complete")


def depth_first_search(graph: Graph, start: object) -> Iterator[GraphEvent]:
    """Produce DFS events using the shared Stack."""
    if start not in graph.vertices():
        raise ValueError("Starting vertex does not exist")
    stack: Stack[object] = Stack()
    stack.push(start)
    visited: set[object] = set()
    order: list[object] = []
    yield GraphEvent("start", start, explanation="Push the start vertex onto the stack")
    while not stack.is_empty():
        vertex = stack.pop()
        if vertex in visited:
            continue
        visited.add(vertex)
        order.append(vertex)
        yield GraphEvent("visit", vertex, order=tuple(order), explanation=f"Pop and visit {vertex}")
        for neighbor in reversed(graph.adjacency_list().get(vertex, [])):
            neighbor_vertex = neighbor[0]
            if neighbor_vertex not in visited:
                stack.push(neighbor_vertex)
                yield GraphEvent("edge", vertex, (vertex, neighbor_vertex), tuple(order), f"Explore edge to {neighbor_vertex}")
    yield GraphEvent("finished", order=tuple(order), explanation="DFS is complete")


def dijkstra(graph: Graph, start: object, goal: object | None = None) -> Iterator[GraphEvent]:
    """Produce Dijkstra events using the shared MinHeap."""
    if start not in graph.vertices():
        raise ValueError("Starting vertex does not exist")
    if goal is not None and goal not in graph.vertices():
        raise ValueError("Destination vertex does not exist")
    for source in graph.vertices():
        for target in graph.neighbors(source):
            weight = graph.edge_weight(source, target)
            if weight is not None and weight < 0:
                raise ValueError("Dijkstra requires non-negative edge weights")

    heap: MinHeap[tuple[float, int, object]] = MinHeap()
    sequence = 0
    heap.insert((0.0, sequence, start))
    distances = {start: 0.0}
    visited: set[object] = set()
    order: list[object] = []
    while not heap.is_empty():
        distance, _, vertex = heap.extract_min()
        if vertex in visited:
            continue
        visited.add(vertex)
        order.append(vertex)
        yield GraphEvent("visit", vertex, order=tuple(order), explanation=f"Settle {vertex} at cost {distance:g}")
        if goal is not None and vertex == goal:
            break
        for neighbor in graph.neighbors(vertex):
            weight = graph.edge_weight(vertex, neighbor) or 0.0
            candidate = distance + weight
            if candidate < distances.get(neighbor, float("inf")):
                distances[neighbor] = candidate
                sequence += 1
                heap.insert((candidate, sequence, neighbor))
                yield GraphEvent("edge", vertex, (vertex, neighbor), tuple(order), f"Improve route to {neighbor}: {candidate:g}")
    yield GraphEvent("finished", order=tuple(order), explanation=f"Shortest distances: {distances}")


def topological_sort(graph: Graph) -> Iterator[GraphEvent]:
    """Produce a topological sort or report a cycle."""
    if not graph.directed:
        raise ValueError("Topological sorting requires a directed graph")
    indegree = {vertex: 0 for vertex in graph.vertices()}
    for source in graph.vertices():
        for target in graph.neighbors(source):
            indegree[target] += 1
    queue: Queue[object] = Queue()
    for vertex, degree in indegree.items():
        if degree == 0:
            queue.enqueue(vertex)
    order: list[object] = []
    while not queue.is_empty():
        vertex = queue.dequeue()
        order.append(vertex)
        yield GraphEvent("visit", vertex, order=tuple(order), explanation=f"Append {vertex}; indegree now zero")
        for neighbor in graph.neighbors(vertex):
            indegree[neighbor] -= 1
            if indegree[neighbor] == 0:
                queue.enqueue(neighbor)
                yield GraphEvent("edge", vertex, (vertex, neighbor), tuple(order), f"{neighbor} is ready")
    if len(order) != len(graph.vertices()):
        yield GraphEvent("cycle", explanation="Cycle detected: topological order is not possible")
    else:
        yield GraphEvent("finished", order=tuple(order), explanation="Topological sort is complete")
