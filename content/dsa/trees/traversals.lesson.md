---
title: Three ways through a family tree
level: beginner
minutes: 11
summary: "Before, between or after the children? The path through the tree is always the same. What changes is the moment at which you do your work, and that decides what you can do with it."
outcomes:
  - Write the three depth-first orders from memory
  - Choose the right order for a task
  - Traverse a tree without recursion
  - Rebuild a tree from two orders
key_points:
  - The walk is always the same. Only the moment of the work changes.
  - Before means passing something down. After means collecting something from below.
  - In between, a search tree yields sorted values.
  - The memory depends on the height, not on the number of nodes.
references:
  - {kind: article, title: "Tree traversal", url: "https://en.wikipedia.org/wiki/Tree_traversal", source: Wikipedia, minutes: 12, why: "All orders with pictures, including the one that needs no extra memory (Morris)."}
  - {kind: docs, title: "VisuAlgo: Binary Search Tree", url: "https://visualgo.net/en/bst", source: VisuAlgo, minutes: 10, why: "Let pre-, in- and post-order run on a tree of your own."}
  - {kind: article, title: "Binary Search Trees", url: "https://algs4.cs.princeton.edu/32bst/", source: "Sedgewick, Wayne", minutes: 20, why: "Trees as they're used in a library."}
interview:
  - q: When do you use pre-, in- and post-order?
    level: beginner
    a: "Pre-order when the parent has to come before the children, such as copying a tree or writing it to a file. Post-order when I need the results of the children, such as height, size, or when deleting. In-order with search trees, since it yields the values sorted. When I'm unsure I ask, does information flow downwards or upwards? Downwards is pre, upwards is post."
  - q: Iterative in-order. How does it work?
    level: intermediate
    a: "I keep a stack and a pointer. As long as the pointer isn't null, I put the node on the stack and go left. If it's null, I take the top one off, that's the next one in the order, and go to its right child. Each node is put on once and taken off once, so O(n), and the stack is at most as high as the tree. Useful if I want to stop after k elements, for example for the k-th smallest."
---
A family tree: one person at the top, their children below, and theirs again below that. In code, each node has at most two children:

```python
class Node:
    def __init__(self, val, left=None, right=None):
        self.val, self.left, self.right = val, left, right
```

How do you visit everyone? With recursion it's almost disappointingly short, because **every child is itself the top of a smaller tree**:

```python
def walk(node):
    if node is None:
        return
    # HERE: before the children (pre-order)
    walk(node.left)
    # HERE: in between (in-order)
    walk(node.right)
    # HERE: after the children (post-order)
```

One walk, three moments. That's all there is to the three names.

## The same tree, three results

:::slides
title: "4 at the top, 2 and 6 below, then 1 3 5 7"
frames:
  - {title: "Pre: me first", step: 3, text: "**4, 2, 1, 3, 6, 5, 7.** The boss comes before their people."}
  - {title: "In: left, me, right", step: 5, text: "**1, 2, 3, 4, 5, 6, 7.** Sorted! That's no coincidence but because in this tree everything smaller is on the left."}
  - {title: "Post: me last", step: 7, text: "**1, 3, 2, 5, 7, 6, 4.** Nobody's finished until all their children are."}
:::

## Which one do I need?

Ask in which direction the information flows:

:::compare
title: Down or up?
tabs:
  - label: Downwards (pre)
    text: |
      The parent knows something that the children need.

      Example: the depth of each node. "I'm at 3, so you're at 4."

      ```python
      def depths(node, d=0):
          if node:
              print(node.val, d)
              depths(node.left, d + 1)
              depths(node.right, d + 1)
      ```
  - label: Upwards (post)
    text: |
      The parent can only calculate when the children are finished.

      Example: the height.

      ```python
      def height(node):
          if node is None:
              return 0
          return 1 + max(height(node.left), height(node.right))
      ```
  - label: Sorted (in)
    text: |
      For search trees. "The k-th smallest", "is it sorted?", "print from small to large".
:::

:::sort
prompt: Which order?
buckets: [Pre, In, Post]
items:
  - {text: "Size of a folder including all subfolders", into: Post, why: "Only when the subfolders are added up can you calculate."}
  - {text: "Show a table of contents, indented", into: Pre, why: "The heading comes before its subsections."}
  - {text: "Print a search tree in order", into: In, why: "Left the smaller ones, then me, then the larger ones."}
  - {text: "Delete a folder with everything in it", into: Post, why: "It has to be empty first."}
  - {text: "Copy a tree", into: Pre, why: "First create the node, then hang the children on it."}
:::

:::quiz
questions:
  - q: "Mirror a tree (swap left and right in each node). Which moment?"
    options: ["Only pre", "Pre or post, both work. In-between goes wrong", "Only post", "Only in"]
    answer: 2
    why: "If you swap between the two calls, the left child already done ends up on the right, and gets visited again. The other side never does."
  - q: "How much memory does the recursion need for a tree with n nodes?"
    options: ["O(height): about log n if balanced, n if it's a chain", "O(1)", "Always O(n)", "O(n²)"]
    answer: 1
    why: "On the stack there are only ever the ancestors of the current node."
:::

## Without recursion

If the tree is a chain of 100,000 nodes, the recursion breaks. So with a stack of your own. For in-order:

:::order
prompt: "What does the loop do?"
items:
  - "As far left as possible, put every node on the way onto the stack"
  - "Take the top one off, that's the next one"
  - "Go to its right child"
  - "And from there as far left as possible again"
why: "On the stack lie exactly those whose left side is under way but who haven't had their own turn yet."
:::

```python
def inorder(root):
    stack, node = [], root
    while stack or node:
        while node:
            stack.append(node)
            node = node.left
        node = stack.pop()
        yield node.val
        node = node.right
```

The nice thing about `yield`: whoever only wants the **third smallest** takes three, and the rest of the tree is never touched.

Pre-order is even simpler: put the root on, take off, print, first put the **right** child on and then the left (so that the left is on top).

## Rebuilding a tree

You're given only two lists: pre-order `4 2 1 3 6 5 7` and in-order `1 2 3 4 5 6 7`. Can you rebuild the tree?

:::slides
title: Two lists become a tree
frames:
  - title: "The first in pre is the root"
    text: "4. In the in-order list, it separates left from right."
    viz:
      - {type: array, title: "pre", values: [4, 2, 1, 3, 6, 5, 7], tones: {0: found}}
      - {type: array, title: "in", values: [1, 2, 3, 4, 5, 6, 7], tones: {0: blue, 1: blue, 2: blue, 3: found, 4: amber, 5: amber, 6: amber}}
  - title: "Three on the left"
    text: "So the next three in pre (2 1 3) also belong to the left. The rest to the right. **And now the same again for each half.**"
    viz:
      - {type: array, title: "pre", values: [4, 2, 1, 3, 6, 5, 7], tones: {0: found, 1: blue, 2: blue, 3: blue, 4: amber, 5: amber, 6: amber}}
      - {type: tree, values: [4, 2, 6], tones: {1: blue, 2: amber}}
:::

```python
def build(pre, ino):
    place = {v: i for i, v in enumerate(ino)}      # instead of searching each time
    it = iter(pre)
    def make(lo, hi):
        if lo > hi:
            return None
        v = next(it)
        m = place[v]
        return Node(v, make(lo, m - 1), make(m + 1, hi))
    return make(0, len(ino) - 1)
```

Without the map, searching in the in-order list would cost O(n) each time, O(n²) in all for a chain. And it only works if all values are different.

:::video
youtube_id: OnSn2XEQ4MY
title: "Invert Binary Tree - Depth First Search - Leetcode 226"
channel: NeetCode
minutes: 3
why: "The simplest real tree task. Four lines, once you trust the recursion."
:::

:::think
prompt: |
  You want to save a tree in a text file and load it again later. Why isn't pre-order alone enough (`4 2 1`)? What do you have to write down as well so that one list is enough?
answer: |
  `4 2 1` could be a chain to the left, or 4 with the children 2 and 1, or others. The order alone doesn't say **where something is missing**.

  So write down the gaps too: `4 2 1 # # # #`.

  ```python
  def save(node):
      if node is None:
          return ["#"]
      return [str(node.val)] + save(node.left) + save(node.right)

  def load(items):
      it = iter(items)
      def make():
          v = next(it)
          if v == "#":
              return None
          node = Node(int(v))
          node.left = make()
          node.right = make()
          return node
      return make()
  ```

  Reading runs in exactly the same order as writing. Because every gap's written down, each call knows when its part ends. One list, unambiguous.

  A tree with n nodes always has n + 1 gaps, so the file only doubles.

  With **in-order** it doesn't work, even with gaps: you don't know which of the values was the root. In pre-order it's always the next one.
:::
