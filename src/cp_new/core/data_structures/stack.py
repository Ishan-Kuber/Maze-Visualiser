"""A small manually implemented last-in, first-out stack."""

from collections.abc import Iterator
from typing import Generic, TypeVar

T = TypeVar("T")


class Stack(Generic[T]):
    """Store items so the most recently added item is removed first."""

    def __init__(self) -> None:
        """Create an empty stack."""
        self._items: list[T] = []

    def push(self, item: T) -> None:
        """Add ``item`` to the top of the stack."""
        self._items.append(item)

    def pop(self) -> T:
        """Remove and return the top item, raising ``IndexError`` if empty."""
        if not self._items:
            raise IndexError("pop from empty stack")
        return self._items.pop()

    def peek(self) -> T:
        """Return the top item without removing it, raising ``IndexError`` if empty."""
        if not self._items:
            raise IndexError("peek from empty stack")
        return self._items[-1]

    def is_empty(self) -> bool:
        """Return whether the stack contains no items."""
        return not self._items

    def clear(self) -> None:
        """Remove every item from the stack."""
        self._items.clear()

    def __len__(self) -> int:
        """Return the number of items in the stack."""
        return len(self._items)

    def __iter__(self) -> Iterator[T]:
        """Iterate from the top of the stack down to its bottom."""
        return reversed(self._items)
