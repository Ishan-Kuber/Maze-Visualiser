"""Binary-tree structures used by Tree Explorer."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TreeNode:
    """One node in a binary tree."""

    value: int
    left: TreeNode | None = None
    right: TreeNode | None = None


class BinaryTree:
    """A general binary tree built from an insertion sequence."""

    def __init__(self) -> None:
        """Create an empty binary tree."""
        self.root: TreeNode | None = None

    def insert(self, value: int) -> bool:
        """Insert at the first available slot in level order."""
        node = TreeNode(value)
        if self.root is None:
            self.root = node
            return True
        queue = [self.root]
        seen: set[int] = set()
        while queue:
            current = queue.pop(0)
            if current.value in seen:
                continue
            seen.add(current.value)
            if current.left is None:
                current.left = node
                return True
            if current.right is None:
                current.right = node
                return True
            queue.extend((current.left, current.right))
        return False

    def clear(self) -> None:
        """Remove every node."""
        self.root = None

    def height(self, node: TreeNode | None = None) -> int:
        """Return the number of levels below and including the root."""
        def measure(current: TreeNode | None) -> int:
            if current is None:
                return 0
            return 1 + max(measure(current.left), measure(current.right))

        return measure(self.root if node is None else node)

    def node_count(self) -> int:
        """Return the total number of nodes."""
        return len(self.preorder())

    def leaf_count(self) -> int:
        """Return the number of nodes with no children."""
        result = 0
        stack = [self.root] if self.root is not None else []
        while stack:
            node = stack.pop()
            if node.left is None and node.right is None:
                result += 1
            if node.left:
                stack.append(node.left)
            if node.right:
                stack.append(node.right)
        return result

    def preorder(self) -> list[int]:
        """Return preorder traversal values."""
        result: list[int] = []
        def visit(node: TreeNode | None) -> None:
            if node:
                result.append(node.value)
                visit(node.left)
                visit(node.right)
        visit(self.root)
        return result

    def inorder(self) -> list[int]:
        """Return inorder traversal values."""
        result: list[int] = []
        def visit(node: TreeNode | None) -> None:
            if node:
                visit(node.left)
                result.append(node.value)
                visit(node.right)
        visit(self.root)
        return result

    def postorder(self) -> list[int]:
        """Return postorder traversal values."""
        result: list[int] = []
        def visit(node: TreeNode | None) -> None:
            if node:
                visit(node.left)
                visit(node.right)
                result.append(node.value)
        visit(self.root)
        return result

    def level_order(self) -> list[int]:
        """Return values in breadth-first level order."""
        if self.root is None:
            return []
        result: list[int] = []
        queue = [self.root]
        while queue:
            node = queue.pop(0)
            result.append(node.value)
            if node.left:
                queue.append(node.left)
            if node.right:
                queue.append(node.right)
        return result


class BinarySearchTree(BinaryTree):
    """A binary search tree with duplicate values rejected."""

    def insert(self, value: int) -> bool:
        """Insert a value without allowing duplicates."""
        if self.search(value):
            return False
        node = TreeNode(value)
        if self.root is None:
            self.root = node
            return True
        current = self.root
        while True:
            if value < current.value:
                if current.left is None:
                    current.left = node
                    return True
                current = current.left
            else:
                if current.right is None:
                    current.right = node
                    return True
                current = current.right

    def search(self, value: int) -> TreeNode | None:
        """Find a node by value."""
        current = self.root
        while current:
            if value == current.value:
                return current
            current = current.left if value < current.value else current.right
        return None

    def delete(self, value: int) -> bool:
        """Delete a value, including nodes with one or two children."""
        def remove(node: TreeNode | None, key: int) -> tuple[TreeNode | None, bool]:
            if node is None:
                return None, False
            if key < node.value:
                node.left, removed = remove(node.left, key)
                return node, removed
            if key > node.value:
                node.right, removed = remove(node.right, key)
                return node, removed
            if node.left is None:
                return node.right, True
            if node.right is None:
                return node.left, True
            successor = node.right
            while successor.left:
                successor = successor.left
            node.value = successor.value
            node.right, _ = remove(node.right, successor.value)
            return node, True

        self.root, removed = remove(self.root, value)
        return removed

    def minimum(self) -> int | None:
        """Return the smallest value."""
        current = self.root
        while current and current.left:
            current = current.left
        return None if current is None else current.value

    def maximum(self) -> int | None:
        """Return the largest value."""
        current = self.root
        while current and current.right:
            current = current.right
        return None if current is None else current.value
