---
title: Two queues, one door
level: intermediate
minutes: 10
summary: "Two sorted lists become one, without moving a single value. The frame of dummy and tail then also adds numbers and merges a hundred lists at once."
outcomes:
  - Merge two sorted lists by re-hooking
  - Add digit by digit with a carry
  - Merge k lists in O(n log k)
key_points:
  - Dummy at the front, tail at the back, always append at the tail.
  - When one list is empty, append the rest of the other in one go.
  - With numbers, don't forget the last carry.
  - With k lists, a heap always knows which one is smallest at the front.
references:
  - {kind: article, title: "k-way merge algorithm", url: "https://en.wikipedia.org/wiki/K-way_merge_algorithm", source: Wikipedia, minutes: 8, why: "Heap and tournament tree, and why this matters for sorting on disk."}
  - {kind: docs, title: "heapq.merge", url: "https://docs.python.org/3/library/heapq.html", source: Python, minutes: 6, why: "The finished function. It reads lazily, so it can also handle files that don't fit in memory."}
  - {kind: article, title: "Mergesort", url: "https://algs4.cs.princeton.edu/22mergesort/", source: "Sedgewick, Wayne", minutes: 20, why: "For lists, merge sort needs no second array. Here's why."}
interview:
  - q: Merge k sorted lists. Compare the ways.
    level: intermediate
    a: "One after another into a result is O(n times k), because the first elements are touched again each time. With a heap that contains the front node of each list, it's n log k. In pairs, like a tournament, it's n log k too, without a heap. For lists in memory I'd take pairs, since I've already got merging two. For streams or files I'd take the heap, because it only needs one element of each at a time."
  - q: Where do you see k-way merging in real systems?
    level: advanced
    a: "Everywhere sorted pieces come together. A search engine merges the results of its shards. An LSM database such as RocksDB merges sorted files during compaction and when reading a range. And external sorting works like this, sort pieces that fit in memory, write them to disk, and merge them at the end, reading each only from front to back."
---
A bank in Kochi. Two queues, each sorted by token number. The manager wants **one** queue. They look only at the two at the front, and send the smaller one on.

You know this from merge sort. With linked lists there's a bonus: nobody has to be copied. You only **re-hook**.

## Always take the smaller front one

:::slides
title: "[1, 4, 7] and [2, 3, 8]"
frames:
  - {title: "1 or 2?", step: 2, text: "The 1. It's hung behind the **tail**, and list a moves up."}
  - {title: "4 or 2?", step: 3, text: "The 2."}
  - {title: "4 or 3?", step: 4, text: "The 3."}
  - {title: "4 or 8?", step: 5, text: "The 4."}
  - {title: "7 or 8?", step: 6, text: "The 7. Now a is empty."}
  - {title: "The rest", step: 7, text: "What's left of b is already sorted and **hangs together**. One hook, done. No loop."}
:::

```python
def merge(a, b):
    dummy = tail = Node(0)
    while a and b:
        if a.val <= b.val:
            tail.next, a = a, a.next
        else:
            tail.next, b = b, b.next
        tail = tail.next
    tail.next = a or b
    return dummy.next
```

The frame **dummy, tail, append, move the tail on** is worth memorising. It fits every task in which a new list is built.

:::quiz
questions:
  - q: "What does `tail.next = a or b` do if both are empty from the beginning?"
    options: ["Crash", "tail.next becomes None, and the result is an empty list", "Endless loop", "Returns the dummy"]
    answer: 2
    why: "Thanks to the dummy you don't need to check at the front whether one of the lists is empty."
  - q: "How much extra memory does this need?"
    options: ["O(n), a new list", "O(log n)", "O(n²)", "O(1), only a dummy and pointers"]
    answer: 4
    why: "The existing nodes are re-hooked. The original lists are gone afterwards, though. Say that."
:::

## Adding numbers

Two numbers as lists, with **the ones first**: 342 is `2 → 4 → 3`, 465 is `5 → 6 → 4`. Add them.

It's written addition as at school, from right to left. That the ones are at the front is a gift.

:::slides
title: "342 + 465"
frames:
  - title: "2 + 5 = 7"
    text: "Write 7, carry 0."
    viz:
      - {type: list, title: "342", values: [2, 4, 3], tones: {0: active}}
      - {type: list, title: "465", values: [5, 6, 4], tones: {0: active}}
      - {type: list, title: "result", values: [7], tones: {0: found}}
  - title: "4 + 6 = 10"
    text: "Write **0**, carry **1**."
    viz:
      - {type: list, title: "342", values: [2, 4, 3], tones: {1: active}}
      - {type: list, title: "465", values: [5, 6, 4], tones: {1: active}}
      - {type: list, title: "result", values: [7, 0], tones: {1: found}}
  - title: "3 + 4 + 1 = 8"
    text: "Write 8. Result: 807."
    viz:
      - {type: list, title: "342", values: [2, 4, 3], tones: {2: active}}
      - {type: list, title: "465", values: [5, 6, 4], tones: {2: active}}
      - {type: list, title: "result", values: [7, 0, 8], tones: {2: found}}
:::

```python
def add(a, b):
    dummy = tail = Node(0)
    carry = 0
    while a or b or carry:                 # carry!
        s = (a.val if a else 0) + (b.val if b else 0) + carry
        carry, digit = divmod(s, 10)
        tail.next = tail = Node(digit)
        a = a.next if a else None
        b = b.next if b else None
    return dummy.next
```

:::note
kind: warning
title: Read assignments in a row from left to right
text: "In Python `tail.next = tail = Node(digit)` first hangs the new node on the **old** tail, then moves the tail. In Java or Go write two lines. There the order is different or it doesn't work."
:::

The `or carry` in the loop is the point on which many fail: 5 + 5 = 10 has **two** digits, although both numbers have only one.

## A hundred lists

A search engine asks 100 shards, each delivers a sorted list. Together, n results.

:::compare
title: How do you merge k lists?
tabs:
  - label: One after another
    text: |
      1 with 2, the result with 3, the result with 4 …

      The first elements are looked at again in every round: **O(n · k)**.
  - label: In pairs
    text: |
      1 with 2, 3 with 4 … then the winners with each other. Like a tournament.

      With 100 lists 7 rounds, each looks at everything once: **O(n log k)**.
  - label: Heap
    text: |
      The front one of each list is in the heap. Take the smallest out, put its successor in.

      The heap only ever has k entries: **O(n log k)**. Works with files and streams too.
:::

```python
import heapq

def merge_k(lists):
    heap = [(l.val, i, l) for i, l in enumerate(lists) if l]
    heapq.heapify(heap)
    dummy = tail = Node(0)
    while heap:
        _, i, node = heapq.heappop(heap)
        tail.next = tail = node
        if node.next:
            heapq.heappush(heap, (node.next.val, i, node.next))
    return dummy.next
```

Why the `i` in the middle? If two values are the same, Python compares the next field, and it can't compare two nodes. The number decides before that.

:::order
prompt: "Sort 500 GB with 16 GB of memory."
items:
  - "Read a piece that fits in memory"
  - "Sort it and write it to disk, and repeat until everything's been read"
  - "Open all the sorted pieces at the same time"
  - "Put the first entry of each piece in a heap"
  - "Take out the smallest, write it, and refill from the same piece"
why: "Every piece is read only from front to back, and that's what disks are best at. Databases do it like this when a sort doesn't fit in memory."
:::

:::video
youtube_id: XIdigk956u0
title: "Merge Two Sorted Lists - Leetcode 21 - Python"
channel: NeetCode
minutes: 6
why: "Dummy and tail in six minutes."
:::

:::think
prompt: |
  Rearrange a list from `1 → 2 → 3 → 4 → 5 → 6` to `1 → 6 → 2 → 5 → 3 → 4`: first, last, second, second to last … Without extra memory. Which three things that you already know make up the solution?
answer: |
  1. **Find the middle** with two runners → `1 2 3` and `4 5 6`.
  2. **Reverse the second half** → `6 5 4`.
  3. **Merge**, but this time not by size, but taking turns.

  ```python
  def reorder(head):
      slow, fast = head, head.next if head else None
      while fast and fast.next:
          slow, fast = slow.next, fast.next.next
      if not slow:
          return head
      second, slow.next = slow.next, None      # cut!
      prev = None
      while second:
          second.next, prev, second = prev, second, second.next
      a, b = head, prev
      while b:
          a.next, a, b.next, b = b, a.next, a.next, b.next
      return head
  ```

  The most common mistake: forgetting the **cut**. Then the first half still points into the second, and you get a circle.

  The last multiple assignment is compact but hard to read. In an interview I'd write it with two temporary variables and four lines.

  What you should take away: many "difficult" list tasks are made of these three building blocks.
:::
