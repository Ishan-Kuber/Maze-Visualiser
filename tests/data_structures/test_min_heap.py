import random
import unittest

from cp_new.core.data_structures import MinHeap


class TestMinHeap(unittest.TestCase):
    def test_insert_and_extract_in_sorted_order(self):
        values = [8, 3, 12, -1, 7, 3, 0]
        heap = MinHeap[int]()
        for value in values:
            heap.insert(value)

        self.assertEqual(heap.peek_min(), min(values))
        self.assertEqual(
            [heap.extract_min() for _ in range(len(values))],
            sorted(values),
        )
        self.assertTrue(heap.is_empty())
        with self.assertRaises(IndexError):
            heap.extract_min()
        with self.assertRaises(IndexError):
            heap.peek_min()

    def test_bottom_up_heapify_and_rebuild(self):
        values = [random.randint(-100, 100) for _ in range(200)]
        heap = MinHeap(values)
        self.assertEqual(
            [heap.extract_min() for _ in range(len(values))],
            sorted(values),
        )

        heap.heapify([9, 2, 6, 1])
        self.assertEqual(heap.to_list()[0], 1)
        self.assertEqual(
            [heap.extract_min() for _ in range(4)],
            [1, 2, 6, 9],
        )

    def test_heap_accepts_comparable_priority_tuples(self):
        heap = MinHeap([(3, "c"), (1, "b"), (1, "a")])
        self.assertEqual(
            [heap.extract_min() for _ in range(3)],
            [(1, "a"), (1, "b"), (3, "c")],
        )

    def test_clear_and_copy_of_internal_array(self):
        heap = MinHeap([4, 1, 3])
        items = heap.to_list()
        items.clear()
        self.assertEqual(len(heap), 3)
        heap.clear()
        self.assertTrue(heap.is_empty())


if __name__ == "__main__":
    unittest.main()
