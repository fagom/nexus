---
title: Uncoupling wagons
level: beginner
minutes: 11
summary: "A goods train in which every wagon only knows the next one. To turn the train round, you re-hook each wagon, and the order of the four hand movements decides whether you lose half the train."
outcomes:
  - Explain what a linked list can and can't do
  - Reverse a list safely in place
  - Use a dummy head so as to save special cases
  - Reverse only a part of a list
key_points:
  - Save the next one first, then re-hook, then move on.
  - "Always true: everything behind prev is already turned round, everything from cur isn't yet."
  - A dummy in front of the head saves special treatment for the first node.
  - Test with none, one and two nodes.
references:
  - {kind: docs, title: "VisuAlgo: Linked List", url: "https://visualgo.net/en/list", source: VisuAlgo, minutes: 10, why: "Insert, delete and follow the pointers, step by step."}
  - {kind: article, title: "Bags, Queues, and Stacks", url: "https://algs4.cs.princeton.edu/13stacks/", source: "Sedgewick, Wayne", minutes: 25, why: "Linked lists from scratch, with all standard operations."}
  - {kind: video, title: "Why Linked Lists vs Arrays isn't a real choice", url: "https://www.youtube.com/watch?v=34ky600VTN0", source: SimonDev, minutes: 9, why: "Measures instead of guessing. A healthy counterweight to the textbook."}
interview:
  - q: Reverse a linked list. What can go wrong?
    level: beginner
    a: "I need three pointers, prev, cur and next. If I redirect cur dot next before I've saved the next node, the rest of the list is lost. At the end I return prev and not cur, because cur is null. An empty list and a list with one node work without special treatment. It's O(n) time and O(1) memory. Recursively it's also possible, but then the stack is n deep."
  - q: When does a linked list make sense in practice?
    level: intermediate
    a: "When I already hold a reference to a node and want to remove or move it in O(1). The best-known example is the LRU cache, there a map points to the nodes of a doubly linked list. Otherwise arrays nearly always win, because they lie together in memory. The operating system also likes lists, because no copying is needed when they grow."
---
A goods yard in Nagpur. Every wagon has a hook at the back, and the next one hangs on it. **Each wagon knows only the one behind it.** Nobody has a list of all of them.

That's a linked list:

```python
class Node:
    def __init__(self, val, next=None):
        self.val, self.next = val, next
```

| | Array | Linked list |
|---|---|---|
| go to the 500th | O(1) | O(n), walk there |
| insert, once you're there | O(n) | **O(1)**, change two hooks |
| memory | together, fast | scattered, slow |

## Turning the train round

The last one is to be at the front. You don't move any wagon. You only **re-hook**: everyone shall hang on the one that was in front of it.

:::slides
title: "1 → 2 → 3 → 4 turned round"
frames:
  - {title: "Beginning", step: 1, text: "`cur` stands at the first, `prev` at nothing."}
  - {title: "1 now points to nothing", step: 2, text: "It becomes the last one. `prev` moves to 1, `cur` to 2."}
  - {title: "2 points to 1", step: 3, text: "Behind `prev` there's now a small train that's already right: 2 → 1."}
  - {title: "3 points to 2", step: 4, text: "3 → 2 → 1."}
  - {title: "4 points to 3", step: 5, text: "`cur` is now nothing. Finished."}
  - {title: "prev is the new head", step: 6, text: "**Not `cur`.** That's the most common mistake in the last line."}
:::

```python
def reverse(head):
    prev, cur = None, head
    while cur:
        nxt = cur.next        # 1. remember the rest
        cur.next = prev       # 2. re-hook
        prev = cur            # 3. move on
        cur = nxt             # 4. move on
    return prev
```

:::order
prompt: "Four hand movements per wagon. In which order?"
items:
  - "Hold on to the next wagon"
  - "Hook the current one to the one before it"
  - "prev moves to the current one"
  - "cur moves to the one held"
why: "If you re-hook first, nobody knows where the rest of the train is any more. In memory it's still there, but nobody can find it."
:::

The sentence that's always true: **behind `prev` everything's turned round, from `cur` on everything's still as it was.** In the end nothing's left with `cur`, so everything's turned round.

:::quiz
questions:
  - q: "What does the function do with an empty list?"
    options: ["Crashes", "Endless loop", "The loop never runs, it returns None. Right", "Returns an empty node"]
    answer: 3
    why: "Always check: none, one, two nodes. If these three work, the rest usually works too."
  - q: "What's wrong with `cur.next = prev; cur = cur.next`?"
    options: ["cur.next is now prev, so you walk backwards rather than forwards", "Nothing", "It's slower", "prev is missing"]
    answer: 1
    why: "This is exactly the lost train. You've just overwritten the way forward."
:::

## The dummy in front

Delete all nodes with value 7. In the middle it's easy: the one before now points to the one after. But the **first** node has nobody before it. So a special case?

Hang a dummy wagon in front. Now everyone has someone before them.

```python
def remove_all(head, val):
    dummy = Node(0, head)
    cur = dummy
    while cur.next:
        if cur.next.val == val:
            cur.next = cur.next.next      # stay here! the new next could be 7 too
        else:
            cur = cur.next
    return dummy.next
```

:::note
kind: tip
title: When do you need a dummy?
text: "Whenever the head could change: deleting, merging, inserting at the front, reversing a part. It costs one line and saves three `if`."
:::

## Only a part

"Reverse only places 2 to 4": `1 → 2 → 3 → 4 → 5` becomes `1 → 4 → 3 → 2 → 5`.

:::slides
title: Reversing the middle
frames:
  - title: "Go to the one before"
    text: "The dummy helps in case the part begins at the very front."
    viz:
      - {type: list, values: [D, 1, 2, 3, 4, 5], pointers: {before: 1, start: 2}, tones: {2: active, 3: active, 4: active}}
  - title: "Reverse the part"
    text: "The same loop as above, only exactly 3 times instead of to the end."
    viz:
      - {type: list, title: "turned round", values: [4, 3, 2], tones: {0: found, 1: found, 2: found}}
      - {type: list, title: "rest", values: [5]}
  - title: "Join both ends again"
    text: "`before` now points to 4. And the **old first one (2) is now the last**, so it points to 5."
    viz:
      - {type: list, values: [D, 1, 4, 3, 2, 5], tones: {2: found, 3: found, 4: found}}
:::

```python
def reverse_between(head, left, right):
    dummy = Node(0, head)
    before = dummy
    for _ in range(left - 1):
        before = before.next
    start = before.next
    prev, cur = None, start
    for _ in range(right - left + 1):
        cur.next, prev, cur = prev, cur, cur.next
    before.next = prev
    start.next = cur
    return dummy.next
```

:::sort
prompt: Linked list or array?
buckets: [Array, Linked list]
items:
  - {text: "Show results, jump to page 40", into: Array, why: "Jumping is only possible with an array."}
  - {text: "LRU cache: move an entry you already hold to the front", into: Linked list, why: "O(1), without touching the others."}
  - {text: "Walk through a million numbers and add them up", into: Array, why: "Both O(n), but the array is many times faster because of the cache."}
:::

:::video
youtube_id: G0_I-ZF0S38
title: "Reverse Linked List - Iterative AND Recursive - Leetcode 206 - Python"
channel: NeetCode
minutes: 11
why: "Draws the pointers, and shows the recursive version as well."
:::

:::think
prompt: |
  Check whether a linked list is a palindrome (1 → 2 → 2 → 1), with O(1) extra memory. You can't walk backwards. What can you do instead? And what do you owe your caller afterwards?
answer: |
  **Turn the second half round**, then walk through both halves at the same time from outside to inside.

  1. Find the middle (a slow and a fast pointer, next lesson).
  2. Reverse from the middle.
  3. Compare the first half with the reversed second one, value by value.
  4. **Turn the second half back again.**

  Step 4 is what you owe the caller. They only asked whether it's a palindrome, and don't expect their list to be broken afterwards. Many solutions leave this out. In an interview, mention it by yourself.

  O(n) time, O(1) memory. If memory doesn't matter: copy the values into an array and compare from both ends. Three lines, hardly any danger. I'd write that in real code.
:::
