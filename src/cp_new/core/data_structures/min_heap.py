"""A manually implemented binary min-heap."""

from collections.abc import Iterable
from typing import Any, Generic, Protocol, TypeVar


class _SupportsLessThan(Protocol):
    """Protocol for values that can be ordered with ``<``."""

    def __lt__(self, other: Any, /) -> bool: ...


T = TypeVar("T", bound=_SupportsLessThan)


class MinHeap(Generic[T]):
    """Store comparable values with the smallest item at the root."""

    def __init__(self, items: Iterable[T] = ()) -> None:
        """Create a heap from ``items`` using bottom-up heap construction."""
        self._items = list(items)
        self.heapify()

    def insert(self, item: T) -> None:
        """Add ``item`` and restore the heap property by sifting upward."""
        self._items.append(item)
        self._sift_up(len(self._items) - 1)

    def peek_min(self) -> T:
        """Return the minimum item without removing it, raising ``IndexError`` if empty."""
        if not self._items:
            raise IndexError("peek from empty min-heap")
        return self._items[0]

    def extract_min(self) -> T:
        """Remove and return the minimum item, raising ``IndexError`` if empty."""
        if not self._items:
            raise IndexError("extract from empty min-heap")

        minimum = self._items[0]
        last = self._items.pop()
        if self._items:
            self._items[0] = last
            self._sift_down(0)
        return minimum

    def heapify(self, items: Iterable[T] | None = None) -> None:
        """Build a valid heap from ``items`` or rebuild the current array in O(n)."""
        if items is not None:
            self._items = list(items)
        for index in range(len(self._items) // 2 - 1, -1, -1):
            self._sift_down(index)

    def is_empty(self) -> bool:
        """Return whether the heap contains no items."""
        return not self._items

    def clear(self) -> None:
        """Remove every item from the heap."""
        self._items.clear()

    def to_list(self) -> list[T]:
        """Return a copy of the heap's internal array representation."""
        return self._items.copy()

    def __len__(self) -> int:
        """Return the number of items in the heap."""
        return len(self._items)

    def _sift_up(self, index: int) -> None:
        """Move the item at ``index`` toward the root while it is smaller."""
        while index > 0:
            parent = (index - 1) // 2
            if not self._items[index] < self._items[parent]:
                break
            self._items[index], self._items[parent] = (
                self._items[parent],
                self._items[index],
            )
            index = parent

    def _sift_down(self, index: int) -> None:
        """Move the item at ``index`` toward a leaf until the heap property holds."""
        size = len(self._items)
        while True:
            smallest = index
            left = 2 * index + 1
            right = left + 1
            if left < size and self._items[left] < self._items[smallest]:
                smallest = left
            if right < size and self._items[right] < self._items[smallest]:
                smallest = right
            if smallest == index:
                return
            self._items[index], self._items[smallest] = (
                self._items[smallest],
                self._items[index],
            )
            index = smallest
