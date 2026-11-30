"""A singly linked list with indexed insertion and deletion."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Generic, TypeVar

T = TypeVar("T")


@dataclass(slots=True)
class _Node(Generic[T]):
    """One private link in a singly linked list."""

    value: T
    next: _Node[T] | None = None


class LinkedList(Generic[T]):
    """A singly linked list that keeps references to its head and tail."""

    def __init__(self) -> None:
        """Create an empty linked list."""
        self._head: _Node[T] | None = None
        self._tail: _Node[T] | None = None
        self._size = 0

    def insert_at_beginning(self, value: T) -> None:
        """Insert ``value`` before the current head."""
        node = _Node(value, self._head)
        self._head = node
        if self._tail is None:
            self._tail = node
        self._size += 1

    def append(self, value: T) -> None:
        """Add ``value`` after the current tail."""
        node = _Node(value)
        if self._tail is None:
            self._head = node
        else:
            self._tail.next = node
        self._tail = node
        self._size += 1

    def insert_at(self, index: int, value: T) -> None:
        """Insert ``value`` at ``index``; valid positions range from zero to length."""
        if index < 0 or index > self._size:
            raise IndexError("linked-list insertion index out of range")
        if index == 0:
            self.insert_at_beginning(value)
            return
        if index == self._size:
            self.append(value)
            return

        previous = self._node_at(index - 1)
        previous.next = _Node(value, previous.next)
        self._size += 1

    def delete_at(self, index: int) -> T:
        """Remove and return the item at ``index`` or raise ``IndexError``."""
        if index < 0 or index >= self._size:
            raise IndexError("linked-list deletion index out of range")

        if index == 0:
            assert self._head is not None
            removed = self._head
            self._head = removed.next
            if self._head is None:
                self._tail = None
        else:
            previous = self._node_at(index - 1)
            assert previous.next is not None
            removed = previous.next
            previous.next = removed.next
            if removed is self._tail:
                self._tail = previous

        self._size -= 1
        return removed.value

    def delete_value(self, value: T) -> T:
        """Remove and return the first matching value or raise ``ValueError``."""
        previous: _Node[T] | None = None
        current = self._head
        while current is not None:
            if current.value == value:
                if previous is None:
                    self._head = current.next
                else:
                    previous.next = current.next
                if current is self._tail:
                    self._tail = previous
                self._size -= 1
                return current.value
            previous = current
            current = current.next
        raise ValueError(f"{value!r} is not in the linked list")

    def search(self, value: T) -> int | None:
        """Return the first matching index, or ``None`` if ``value`` is absent."""
        for index, item in enumerate(self):
            if item == value:
                return index
        return None

    def traverse(self) -> list[T]:
        """Return the list values in head-to-tail order."""
        return list(self)

    def clear(self) -> None:
        """Remove every node from the list."""
        self._head = None
        self._tail = None
        self._size = 0

    def __len__(self) -> int:
        """Return the number of nodes in the list."""
        return self._size

    def __iter__(self) -> Iterator[T]:
        """Iterate through the list from head to tail."""
        current = self._head
        while current is not None:
            yield current.value
            current = current.next

    def _node_at(self, index: int) -> _Node[T]:
        """Return the node at a known-valid index."""
        current = self._head
        for _ in range(index):
            assert current is not None
            current = current.next
        assert current is not None
        return current
