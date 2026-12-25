---
title: A tree in which you can find things
level: intermediate
minutes: 12
summary: "Smaller to the left, larger to the right. With this one rule you find a contact among a thousand with ten questions. Provided that the tree hasn't turned into a chain."
outcomes:
  - Search, insert and delete in a search tree
  - Check whether a tree really is one
  - Explain why balance decides everything
  - Say when you'd take a tree rather than a hash map
key_points:
  - The rule applies to the whole subtree, not only to the direct children.
  - Check with limits that you pass down.
  - Everything costs O(height). That's log n if balanced, n if it's a chain.
  - Take a tree when the order matters. Ranges, neighbours, smallest.
references:
  - {kind: docs, title: "VisuAlgo: BST and AVL Tree", url: "https://visualgo.net/en/bst", source: VisuAlgo, minutes: 15, why: "Insert 1 to 10 once without and once with balancing. You'll never forget it."}
  - {kind: article, title: "Balanced Search Trees", url: "https://algs4.cs.princeton.edu/33balanced/", source: "Sedgewick, Wayne", minutes: 30, why: "Red-black trees explained from 2-3 trees, the most understandable way."}
  - {kind: docs, title: "PostgreSQL: B-Tree Indexes", url: "https://www.postgresql.org/docs/current/btree.html", source: PostgreSQL, minutes: 15, why: "The search tree behind almost every database index. Many children rather than two."}
  - {kind: article, title: "Tree rotation", url: "https://en.wikipedia.org/wiki/Tree_rotation", source: Wikipedia, minutes: 5, why: "The one move with which trees put themselves right."}
interview:
  - q: Check whether a binary tree is a search tree.
    level: intermediate
    a: "The typical mistake is to compare only with the direct children. A node deep in the left subtree might still be larger than the root. So I pass down an allowed range. The root may have anything. On the left, the upper limit becomes the node's value, on the right the lower one. Alternatively I go in-order and check that each value is larger than the previous one. Both are O(n)."
  - q: Hash map or balanced tree?
    level: intermediate
    a: "If I only look up exact keys, the hash map, O(1). If I need order, the tree. All between ten and twenty, the next larger one, the smallest, iterate sorted. A hash map can't do any of that without looking at everything. The tree also has no sudden pauses through growing, and no bad cases through collisions. That's why databases use trees for indexes by default."
---
1,000 contact cards. In a heap, you look through all of them. As a tree with this rule, you need about ten questions:

> Everything **smaller** is on the left. Everything **larger** is on the right.

:::slides
title: Looking for the 10
frames:
  - {title: "8: larger, so right", step: 2, text: "And with one glance, the whole left half is out."}
  - {title: "12: smaller, so left", step: 3, text: "Half of the rest."}
  - {title: "Found", step: 4, text: "Three questions for seven cards."}
:::

```python
class Node:
    def __init__(self, val, left=None, right=None):
        self.val, self.left, self.right = val, left, right

def find(node, x):
    while node and node.val != x:
        node = node.left if x < node.val else node.right
    return node

def insert(node, x):
    if node is None:
        return Node(x)
    if x < node.val:
        node.left = insert(node.left, x)
    elif x > node.val:
        node.right = insert(node.right, x)
    return node
```

That's binary search, only as a tree instead of an array. And unlike in an array, inserting costs no moving.

## Is it really one?

Check the rule. The obvious way: for every node, is the left child smaller and the right one larger?

That's **wrong**. Look here:

:::slides
title: The rule applies to the entire subtree
frames:
  - title: "Every parent agrees"
    text: "4 < 8 ✓, 12 > 8 ✓, 2 < 4 ✓, 9 > 4 ✓. Looks good?"
    viz:
      - {type: tree, values: [8, 4, 12, 2, 9], tones: {4: active}}
  - title: "But the 9 is to the left of the 8"
    text: "Whoever searches for 9 goes right at 8, and never finds it."
    viz:
      - {type: tree, values: [8, 4, 12, 2, 9], tones: {0: bad, 4: bad}}
  - {title: "So pass limits down", step: 5, text: "Each node may only lie in a certain **range**, which gets narrower on the way down."}
:::

```python
def valid(node, lo=float("-inf"), hi=float("inf")):
    if node is None:
        return True
    return (lo < node.val < hi
            and valid(node.left, lo, node.val)
            and valid(node.right, node.val, hi))
```

The other way: go through in-order. If the values come out strictly ascending, it's a search tree.

:::quiz
questions:
  - q: "You want the k-th smallest value. What's simplest?"
    options: ["In-order, and stop at the k-th", "Put all in an array and sort", "Go left k times", "Breadth-first search"]
    answer: 1
    why: "O(height + k). If it's asked very often: store in each node how many are below it. Then it's O(height)."
  - q: "Two nodes, p and q. Where do they meet first (lowest common ancestor) in a search tree?"
    options: ["Always at the root", "At the larger one", "At the first node, coming from the top, whose value lies between the two", "You have to search both paths"]
    answer: 3
    why: "As long as both are smaller, go left, both larger, go right. As soon as they part, you're there."
:::

## Deleting

Deleting has three cases, and only one is interesting:

:::compare
title: Whom do you delete?
tabs:
  - label: A leaf
    text: |
      Just remove it.
  - label: One child
    text: |
      The child moves up into its place.
  - label: Two children
    text: |
      Who can take its place without breaking the rule? The **next larger one**: once right, then as far left as possible.

      It's larger than everything on the left and smaller than everything else on the right. Copy its value up, and delete it down there. It has no left child, so it's one of the easy cases.
:::

## When the tree becomes a chain

Insert `1, 2, 3, 4` in this order:

:::slides
title: Same rule, two trees
frames:
  - {title: "Sorted input", step: 7, text: "Everything on the right. That's a linked list. Searching: **O(n)**."}
  - title: "The same numbers, balanced"
    text: "Height 3 for 7 nodes. For a million: 20."
    viz:
      - {type: tree, values: [4, 2, 6, 1, 3, 5, 7]}
:::

And sorted input isn't rare, it's **normal**: customer numbers, dates, IDs.

So real trees put themselves right. After every insertion they check whether one side is too deep, and **rotate** if necessary:

:::slides
title: A rotation
frames:
  - title: "1, 2, 3 hang on the right"
    text: "Three nodes, three levels. The 1 is too heavy on one side."
    viz:
      - {type: tree, values: [1, null, 2, null, 3], tones: {0: bad}}
  - title: "The middle one moves up"
    text: "Two levels. From left to right the order is still 1, 2, 3, **so the rule still applies**. Only two pointers have changed."
    viz:
      - {type: tree, values: [2, 1, 3], tones: {0: found}}
:::

The two best-known sorts are **AVL** (very strict) and **red-black** (a bit looser, cheaper when changing). Java's `TreeMap` is a red-black tree. You practically never write one yourself.

:::note
kind: insight
title: Why databases use trees with hundreds of children
text: "Every step down could be a trip to the disk. With two children, 100 million entries need 27 steps. With 300 children per node, four. That's a B-tree, the standard index in almost every database."
:::

## Tree or hash map?

:::sort
prompt: What do you take?
buckets: [Sorted tree, Hash map]
items:
  - {text: "User by email", into: Hash map, why: "Exact, O(1)."}
  - {text: "All bookings between 10 and 12 o'clock", into: Sorted tree, why: "A range. Go to the 10, then on in order."}
  - {text: "Does a new appointment collide with an existing one?", into: Sorted tree, why: "Only the neighbour before and after matter."}
  - {text: "Count words", into: Hash map, why: "No order needed."}
  - {text: "The next free price above ₹500", into: Sorted tree, why: "\"Next larger one\" is only possible with order."}
:::

Python has no tree in its standard library. There you often take a sorted list with `bisect` (inserting is O(n) but very fast up to about 100,000), or the package `sortedcontainers`.

:::video
youtube_id: s6ATEkipzow
title: "Validate Binary Search Tree - Depth First Search - Leetcode 98"
channel: NeetCode
minutes: 9
why: "Shows the wrong solution first, and then the one with limits."
:::

:::think
prompt: |
  A calendar for one meeting room: `book(start, end)` returns True if the slot is free, and enters it. Up to 100,000 bookings. A list that you go through each time is O(n) per booking. What does a sorted structure do for you, and which neighbours do you have to check?
answer: |
  Keep the bookings **sorted by start**. They never overlap (you make sure of that). So if a new one fits, it only touches two:

  - the one **before** it: must be over by `start`
  - the one **after** it: must not begin before `end`

  ```python
  from bisect import bisect_left, insort

  class Calendar:
      def __init__(self):
          self.b = []
      def book(self, start, end):
          i = bisect_left(self.b, (start, end))
          if i > 0 and self.b[i - 1][1] > start:
              return False
          if i < len(self.b) and self.b[i][0] < end:
              return False
          self.b.insert(i, (start, end))
          return True
  ```

  Searching O(log n). The insert into the Python list is O(n) in theory, but moving 100,000 pointers takes some tens of microseconds. In Java you'd use a `TreeMap` with `floorEntry` and `ceilingEntry`: O(log n) for everything.

  Why don't any others have to be checked? Everyone further to the left ends even earlier, because they don't overlap among themselves. **Order plus "no overlap" makes a question about everybody into a question about two neighbours.**
:::
