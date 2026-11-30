import unittest

from cp_new.core.data_structures.binary_tree import BinarySearchTree, BinaryTree


class TestBinaryTree(unittest.TestCase):
    def test_general_tree_traversals(self) -> None:
        tree = BinaryTree()
        for value in (1, 2, 3, 4, 5):
            tree.insert(value)
        self.assertEqual(tree.preorder(), [1, 2, 4, 5, 3])
        self.assertEqual(tree.inorder(), [4, 2, 5, 1, 3])
        self.assertEqual(tree.postorder(), [4, 5, 2, 3, 1])
        self.assertEqual(tree.level_order(), [1, 2, 3, 4, 5])
        self.assertEqual(tree.height(), 3)
        self.assertEqual(tree.node_count(), 5)
        self.assertEqual(tree.leaf_count(), 3)

    def test_bst_insert_search_min_max(self) -> None:
        tree = BinarySearchTree()
        for value in (8, 3, 10, 1, 6):
            self.assertTrue(tree.insert(value))
        self.assertFalse(tree.insert(6))
        self.assertIsNotNone(tree.search(6))
        self.assertIsNone(tree.search(99))
        self.assertEqual(tree.minimum(), 1)
        self.assertEqual(tree.maximum(), 10)

    def test_bst_delete_leaf_one_child_and_two_children(self) -> None:
        tree = BinarySearchTree()
        for value in (8, 3, 10, 1, 6, 14, 13):
            tree.insert(value)
        self.assertTrue(tree.delete(1))
        self.assertTrue(tree.delete(14))
        self.assertTrue(tree.delete(8))
        self.assertEqual(tree.inorder(), [3, 6, 10, 13])


if __name__ == "__main__":
    unittest.main()
