---
title: Report upwards, note on the side
level: advanced
minutes: 11
summary: "Every branch reports one number to its boss, but the best answer may lie completely inside a branch. Once you separate what you return and what you write down, the hard tree tasks look alike."
outcomes:
  - Combine the results of the children into your own
  - Separate return value and record
  - Return several values if one isn't enough
key_points:
  - Children first, then me. So post-order.
  - "Return what the parent can continue with."
  - "Write down what would end here."
  - With negative branches, take 0, so leave them out.
references:
  - {kind: course, title: "DP on Trees - Introduction", url: "https://usaco.guide/gold/dp-trees", source: USACO Guide, minutes: 30, why: "Several values per node, with exercises."}
  - {kind: paper, title: "Algorithms, chapter 3: Dynamic Programming", url: "https://jeffe.cs.illinois.edu/teaching/algorithms/book/03-dynprog.pdf", source: Jeff Erickson, minutes: 60, why: "Contains a section on trees, with the largest set of independent nodes."}
  - {kind: video, title: "Diameter of Binary Tree - Leetcode 543 - Python", url: "https://www.youtube.com/watch?v=K81C31ytOZE", source: NeetCodeIO, minutes: 7, why: "A shorter second version of the main example."}
interview:
  - q: Maximum path sum in a binary tree. What does the function return?
    level: advanced
    a: "The best sum of a path that starts at this node and goes down on one side only, because only that can the parent extend. In addition I note, in each node, the sum of left plus me plus right, as a candidate for the overall answer. That path has its bend here and can't be continued upwards. Negative sides I set to zero, so I leave them out. The best value starts at minus infinity, not at zero, as all the values could be negative."
  - q: How do you check in O(n) whether a tree is balanced?
    level: intermediate
    a: "With one pass that returns the height, or a special value such as minus one if something below isn't balanced. If I calculated the height separately at each node, it would be n squared for a chain, because the lower nodes are counted again and again. In one pass, each node is visited once."
---
A company. The CEO wants to know: **how many levels does the deepest branch have?** They don't count themselves. They ask their two managers, take the larger answer and add one. The managers do the same.

:::slides
title: The height, from below upwards
frames:
  - {title: "A leaf reports 1", step: 2, text: "Below it is nothing: 1 + max(0, 0)."}
  - {title: "11 has two reports", step: 4, text: "1 and 1. So it reports 2."}
  - {title: "4 has only one side", step: 5, text: "2 and 0. Reports 3."}
  - {title: "The root", step: 9, text: "3 and 2. The answer: **4**."}
:::

You know that already. Now comes the task on which many fail.

## The longest way between any two

**Diameter:** the longest path between two arbitrary nodes, counted in edges. It doesn't have to go through the root.

Try it: what should the function return? "The diameter of my subtree"? With that, the parent can't do anything. It would need to know how **deep** it goes down on each side, so as to connect both.

The solution is to keep two things apart:

> **Return** what the parent can continue with: the height.
> **Write down** what bends here and so ends: left + right.

:::slides
title: Two different numbers at one node
frames:
  - {title: "In each node: left + right", step: 10, text: "At the root 3 + 2 = 5 edges: 7 → 11 → 4 → 5 → 8 → 4. That's the longest."}
  - title: "Not always through the root"
    text: "Here the longest path is inside the left branch (4 edges), while the root manages only 3. **So write it down at every node, not only at the top.**"
    viz:
      - {type: tree, values: [1, 2, null, 3, 4, 5, null, null, 6], tones: {5: found, 3: found, 1: found, 4: found, 8: found}, notes: {1: "2 + 2 = 4", 0: "3 + 0"}}
:::

```python
def diameter(root):
    best = 0
    def height(node):
        nonlocal best
        if node is None:
            return 0
        l, r = height(node.left), height(node.right)
        best = max(best, l + r)            # write down: it bends here
        return 1 + max(l, r)               # return: only one side can go on up
    height(root)
    return best
```

A path that comes from the left and turns off to the right **can't** go on to the parent. It would have to fork. That's why only one side may be reported.

:::order
prompt: "The thoughts for every task of this kind."
items:
  - "What does the parent need from me in order to carry on?"
  - "What does an empty branch return?"
  - "How do I combine left and right into what I report?"
  - "Which candidate for the overall answer has its highest point in me?"
why: "The first and fourth questions have different answers. Whoever wants to answer both with one number gets stuck."
:::

## With values, some negative

Now every node has an amount, some of them negative. The largest sum of a path?

The same frame with one change: if a branch brings in less than 0, **leave it out**.

```python
def max_path_sum(root):
    best = float("-inf")                    # not 0!
    def gain(node):
        nonlocal best
        if node is None:
            return 0
        l = max(0, gain(node.left))         # negative? then rather nothing
        r = max(0, gain(node.right))
        best = max(best, node.val + l + r)
        return node.val + max(l, r)
    gain(root)
    return best
```

:::quiz
questions:
  - q: "Why does best start at −∞ and not at 0?"
    options: ["For speed", "Convention", "Because of Python", "If all the values are negative, the answer is e.g. −3. With 0, a path would be reported that doesn't exist"]
    answer: 4
    why: "The path must contain at least one node. A tree with only the node −3 is the best test."
  - q: "You accidentally return `node.val + l + r`. What does the parent then get?"
    options: ["The right thing", "Too little", "A value for a path that forks. The parent would extend something that isn't a path", "None"]
    answer: 3
    why: "The result gets too large, and only for trees in which both sides are positive. A typical error that simple examples don't show."
:::

## Two numbers per node

Now with a rule: thieves in a neighbourhood that's built like a tree. If two **directly connected** houses are robbed on the same night, the alarm goes off. What's the most?

"The best for my subtree" isn't enough for the parent. It has to know whether **I** was robbed. So report two numbers:

:::compare
title: What does each report?
tabs:
  - label: With me
    text: |
      My money + from each child the value **without** it.
  - label: Without me
    text: |
      From each child the **better** of both. The child may be robbed, but doesn't have to be.
  - label: Code
    text: |
      ```python
      def rob(root):
          def go(node):
              if node is None:
                  return 0, 0
              l_with, l_without = go(node.left)
              r_with, r_without = go(node.right)
              return (node.val + l_without + r_without,
                      max(l_with, l_without) + max(r_with, r_without))
          return max(go(root))
      ```
:::

This is dynamic programming on a tree. If one number isn't enough, report as many as the parent has to **distinguish cases**.

:::sort
prompt: What does the function have to return?
buckets: [One number, One number and a record, Several numbers]
items:
  - {text: "Number of nodes in the subtree", into: One number, why: "1 + left + right. The parent can continue with it, and at the top it's the answer."}
  - {text: "Longest path with equal values", into: One number and a record, why: "Return how far it goes down with my value, write down left + right."}
  - {text: "Is every subtree a search tree, and how large is the largest that's one?", into: Several numbers, why: "Is it one, smallest, largest, size."}
  - {text: "Fewest cameras so that every node is watched", into: Several numbers, why: "Has a camera, is watched, isn't watched yet. Three states."}
:::

:::note
kind: warning
title: Don't walk through again at every node
text: "Calling `height()` separately in every node is O(n²) for a chain, since the lower ones are counted again each time. **One** pass that brings everything it needs along is enough."
:::

:::video
youtube_id: bkxqA8Rfv04
title: "Diameter of a Binary Tree - Leetcode 543 - Python"
channel: NeetCode
minutes: 15
why: "Compares the slow with the fast version, and draws both numbers at each node."
:::

:::think
prompt: |
  A folder tree. You're to find the subtrees that occur **several times** (same shape, same names), so as to store them only once. Comparing each with each is O(n²) or worse. What does every node report upwards so that equality can be seen in O(1)?
answer: |
  Each node reports an **ID for its shape**. Two subtrees get the same ID exactly when they're identical.

  ```python
  def duplicates(root):
      ids, seen, out = {}, {}, []
      def go(node):
          if node is None:
              return 0
          key = (node.val, go(node.left), go(node.right))
          i = ids.setdefault(key, len(ids) + 1)
          seen[i] = seen.get(i, 0) + 1
          if seen[i] == 2:
              out.append(node)
          return i
      go(root)
      return out
  ```

  The key consists of the own value and the **IDs** of both children, so always just three numbers. If you used the whole subtree as text instead, the strings would get long, and in a chain it'd be O(n²).

  That's the canonical label from "Labels for trays", only from below upwards.

  You know this idea from two big systems: **Git** stores every folder under the hash of its content (including the hashes of the subfolders), and with **Merkle trees** databases compare two copies without transferring everything.
:::
