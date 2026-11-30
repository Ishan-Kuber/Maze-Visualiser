"""A manually implemented first-in, first-out queue."""

from collections.abc import Iterator
from typing import Generic, TypeVar

T = TypeVar("T")


class Queue(Generic[T]):
    """Store items so the earliest enqueued item is removed first."""

    def __init__(self) -> None:
        """Create an empty queue."""
        self._items: list[T] = []
        self._front = 0

    def enqueue(self, item: T) -> None:
        """Add ``item`` to the rear of the queue."""
        self._items.append(item)

    def dequeue(self) -> T:
        """Remove and return the front item, raising ``IndexError`` if empty."""
        if self.is_empty():
            raise IndexError("dequeue from empty queue")

        item = self._items[self._front]
        self._front += 1
        if self._front == len(self._items):
            self.clear()
        elif self._front >= 32 and self._front * 2 >= len(self._items):
            del self._items[:self._front]
            self._front = 0
        return item

    def peek_front(self) -> T:
        """Return the front item without removing it, raising ``IndexError`` if empty."""
        if self.is_empty():
            raise IndexError("peek from empty queue")
        return self._items[self._front]

    def peek_rear(self) -> T:
        """Return the rear item without removing it, raising ``IndexError`` if empty."""
        if self.is_empty():
            raise IndexError("peek from empty queue")
        return self._items[-1]

    def is_empty(self) -> bool:
        """Return whether the queue contains no items."""
        return self._front == len(self._items)

    def clear(self) -> None:
        """Remove every item from the queue."""
        self._items.clear()
        self._front = 0

    def __len__(self) -> int:
        """Return the number of items in the queue."""
        return len(self._items) - self._front

    def __iter__(self) -> Iterator[T]:
        """Iterate from the front of the queue to its rear."""
        return iter(self._items[self._front:])
