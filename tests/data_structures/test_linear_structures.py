import unittest

from cp_new.core.data_structures import LinkedList, Queue, Stack


class TestStack(unittest.TestCase):
    def test_push_pop_peek_and_clear(self):
        stack = Stack[int]()
        self.assertTrue(stack.is_empty())
        with self.assertRaises(IndexError):
            stack.pop()
        with self.assertRaises(IndexError):
            stack.peek()

        stack.push(1)
        stack.push(2)
        self.assertEqual(len(stack), 2)
        self.assertEqual(stack.peek(), 2)
        self.assertEqual(list(stack), [2, 1])
        self.assertEqual(stack.pop(), 2)
        self.assertEqual(stack.pop(), 1)
        self.assertTrue(stack.is_empty())

        stack.push(3)
        stack.clear()
        self.assertEqual(len(stack), 0)


class TestQueue(unittest.TestCase):
    def test_enqueue_dequeue_peek_and_clear(self):
        queue = Queue[str]()
        self.assertTrue(queue.is_empty())
        with self.assertRaises(IndexError):
            queue.dequeue()
        with self.assertRaises(IndexError):
            queue.peek_front()
        with self.assertRaises(IndexError):
            queue.peek_rear()

        queue.enqueue("first")
        queue.enqueue("second")
        self.assertEqual(queue.peek_front(), "first")
        self.assertEqual(queue.peek_rear(), "second")
        self.assertEqual(list(queue), ["first", "second"])
        self.assertEqual(queue.dequeue(), "first")
        self.assertEqual(queue.dequeue(), "second")
        self.assertTrue(queue.is_empty())

        queue.enqueue("item")
        queue.clear()
        self.assertEqual(len(queue), 0)

    def test_queue_compaction_preserves_fifo_order(self):
        queue = Queue[int]()
        for value in range(100):
            queue.enqueue(value)
        self.assertEqual([queue.dequeue() for _ in range(75)], list(range(75)))
        self.assertEqual(list(queue), list(range(75, 100)))
        self.assertEqual([queue.dequeue() for _ in range(25)], list(range(75, 100)))
        self.assertTrue(queue.is_empty())


class TestLinkedList(unittest.TestCase):
    def test_insert_delete_search_and_traverse(self):
        linked_list = LinkedList[int]()
        linked_list.append(2)
        linked_list.insert_at_beginning(1)
        linked_list.insert_at(2, 4)
        linked_list.insert_at(2, 3)
        self.assertEqual(linked_list.traverse(), [1, 2, 3, 4])
        self.assertEqual(len(linked_list), 4)
        self.assertEqual(linked_list.search(3), 2)
        self.assertIsNone(linked_list.search(8))

        self.assertEqual(linked_list.delete_at(0), 1)
        self.assertEqual(linked_list.delete_value(3), 3)
        self.assertEqual(linked_list.traverse(), [2, 4])
        self.assertEqual(linked_list.delete_at(1), 4)
        self.assertEqual(linked_list.delete_at(0), 2)
        self.assertEqual(len(linked_list), 0)

    def test_linked_list_rejects_invalid_indexes_and_missing_values(self):
        linked_list = LinkedList[int]()
        with self.assertRaises(IndexError):
            linked_list.delete_at(0)
        with self.assertRaises(IndexError):
            linked_list.insert_at(1, 5)
        with self.assertRaises(ValueError):
            linked_list.delete_value(5)

        linked_list.append(1)
        with self.assertRaises(IndexError):
            linked_list.insert_at(-1, 2)
        with self.assertRaises(IndexError):
            linked_list.delete_at(1)
        linked_list.clear()
        self.assertEqual(linked_list.traverse(), [])


if __name__ == "__main__":
    unittest.main()
