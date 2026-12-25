---
title: Always know who's next
level: beginner
minutes: 11
summary: "In A&E, it isn't the one who came first who's treated but the most urgent case. A heap always knows this one, without keeping all the others in order. That's its trick."
outcomes:
  - Explain the rule of a heap, and why it's enough
  - Follow inserting and removing
  - Use the heap of your language, with priorities too
  - Decide between heap, sorting and tree
key_points:
  - Each parent is smaller than its children. Nothing more is promised.
  - A full tree fits in an array. Children of i are at 2i+1 and 2i+2.
  - Insert at the bottom and let it rise. Remove at the top and let the last one sink.
  - Look O(1), insert and remove O(log n), build from an array O(n).
  - Python only has min-heaps. For the maximum, store the negative value.
references:
  - {kind: docs, title: "Python: heapq", url: "https://docs.python.org/3/library/heapq.html", source: Python, minutes: 12, why: "All functions, and at the end notes on priority queues with changing priorities."}
  - {kind: article, title: "Priority Queues", url: "https://algs4.cs.princeton.edu/24pq/", source: "Sedgewick, Wayne", minutes: 25, why: "Swim and sink, and why building takes only O(n)."}
  - {kind: docs, title: "VisuAlgo: Binary Heap", url: "https://visualgo.net/en/heap", source: VisuAlgo, minutes: 10, why: "Tree and array next to each other, both move."}
interview:
  - q: Why is building a heap O(n) and not O(n log n)?
    level: advanced
    a: "Because most nodes are at the bottom and hardly have to sink. Half are leaves and don't move at all. A quarter sinks at most one level, an eighth two. The sum n over 4 times 1 plus n over 8 times 2 and so on stays below n. If I insert one after the other instead, it's the other way round, the many at the bottom may have to rise all the way up, and that's n log n."
  - q: How do you change the priority of an element that's already in the heap?
    level: intermediate
    a: "A standard heap can't find it, searching is O(n). The usual way is lazy. I insert it again with the new priority and mark the old entry as invalid. When removing, I skip invalid ones. That's how Dijkstra works in practice. The heap gets larger through that. If it bothers me, I also keep a map from element to position, and let it rise or sink directly."
---
A&E in Chennai. The waiting room is full. When a doctor's free, it isn't the first who gets their turn but the **most urgent**.

You could sort everyone. But constantly new ones arrive, and sorting anew each time is a waste. **Nobody wants to know who's 17th.** Only: who's next?

A heap promises exactly that, and nothing more.

## The rule

> Every parent is at least as urgent as its children.

So the most urgent one is at the top. Left and right aren't sorted among each other, it doesn't matter.

:::slides
title: Inserting 5, 3, 8, 1
frames:
  - {title: "3 comes in at the bottom", step: 3, text: "Always at the next free place."}
  - {title: "Smaller than the parent: swap", step: 4, text: "3 rises."}
  - {title: "8 comes in", step: 5, text: "Larger than the parent. It stays."}
  - {title: "1 comes in", step: 6, text: "Smaller than 5 …"}
  - {title: "… swap", step: 7, text: "… and smaller than 3 too."}
  - {title: "At the top", step: 8, text: "At most as many swaps as the tree has levels: **log n**."}
:::

**Remove:** the top one's gone, a gap at the top. Put the **last** one there, and let it sink: always swap with the *smaller* child until it fits. Again log n.

:::quiz
questions:
  - q: "When sinking, why swap with the **smaller** child?"
    options: ["Doesn't matter", "It becomes the parent of the other. If you took the larger one, the rule would be broken at once", "It's faster", "Because of the array"]
    answer: 2
    why: "The new parent must be smaller than both. Only the smaller one can be."
  - q: "A min-heap. Where's the **largest** element?"
    options: ["At the bottom right", "At the top", "At the last place", "Somewhere among the leaves. You'd have to look through them"]
    answer: 4
    why: "The heap doesn't promise anything about it. If you need both ends, take two heaps or a sorted tree."
:::

## A tree without pointers

The tree is always filled **without gaps** from left to right. So you can simply put it in an array:

:::slides
title: The same heap, twice
frames:
  - title: "As a tree"
    text: "1 at the top, 3 and 8 below, 5 under the 3."
    viz:
      - {type: tree, values: [1, 3, 8, 5], notes: {0: "0", 1: "1", 2: "2", 3: "3"}}
      - {type: array, values: [1, 3, 8, 5]}
  - title: "Children by calculation"
    text: "Children of place i: `2i + 1` and `2i + 2`. Parent: `(i − 1) // 2`. **No pointers, everything next to each other in memory.**"
    viz:
      - {type: tree, values: [1, 3, 8, 5], tones: {1: active, 3: found}}
      - {type: array, values: [1, 3, 8, 5], pointers: {i: 1}, tones: {1: active, 3: found}}
:::

In Python, a heap is simply a list on which you only work with `heapq`:

```python
import heapq

h = [5, 3, 8]
heapq.heapify(h)              # O(n)
heapq.heappush(h, 1)
h[0]                          # look: 1
heapq.heappop(h)              # remove: 1
```

:::note
kind: warning
title: The list isn't sorted
text: "`print(h)` shows for example `[1, 3, 8, 5]`. Only `h[0]` means anything. Whoever needs the elements in order has to remove them one after another."
:::

## With priority and content

Usually you have more than a number. Put a tuple in: `(priority, order, content)`.

```python
import itertools
count = itertools.count()

def add(h, urgency, patient):
    heapq.heappush(h, (urgency, next(count), patient))
```

The running number in the middle does two things: with equal urgency, whoever came first is first. And Python never has to compare two patients (which would crash).

**Largest first?** Python's `heapq` is built for the smallest. The usual way is to store `-x`, and turn it round when taking it out. In Java: `new PriorityQueue<>(Comparator.reverseOrder())`.

## When does a priority change?

A patient gets worse. In a heap you can't find them without looking at everyone.

So **lazily**: put them in again with the new urgency, and remember that the old entry's no longer valid. When it comes to the top at some point, throw it away.

:::order
prompt: "Lazy removal in a heap."
items:
  - "Remember the current valid entry for each patient"
  - "When something changes: insert a new entry and note it as the valid one"
  - "When removing: take the top one"
  - "If it isn't the valid one for its patient, throw it away and take the next"
why: "You save yourself the searching, and pay with a few dead entries. Dijkstra's algorithm works the same way."
:::

## Heap, sorting or tree?

:::compare
title: What do you need?
tabs:
  - label: Heap
    text: |
      **Again and again the smallest**, while new ones come in.

      Build O(n), each step O(log n).
  - label: Sort once
    text: |
      Everything's there from the beginning and nothing's added. O(n log n), then just walk through. Simpler, and often faster.
  - label: Sorted tree
    text: |
      Smallest **and** largest, neighbours, ranges, targeted deletion. More possibilities, somewhat slower.
:::

:::sort
prompt: What fits best?
buckets: [Heap, Sort, Neither]
items:
  - {text: "Print jobs with priorities, constantly new ones", into: Heap, why: "The classic."}
  - {text: "Print a list of 500 names alphabetically", into: Sort, why: "All of them, once."}
  - {text: "Find only the smallest of a list, once", into: Neither, why: "`min(a)`, one pass."}
  - {text: "Smash the two heaviest stones, put back the rest, repeat", into: Heap, why: "The rest goes back in. Sorting anew each time would be a waste."}
  - {text: "Which timer goes off next?", into: Heap, why: "This is how asyncio manages its timers."}
:::

:::video
youtube_id: t0Cq6tVNRBA
title: "Data Structures: Heaps"
channel: HackerRank
minutes: 11
why: "Rise and sink on the board, with the code beside it. Clear and quick."
:::

:::think
prompt: |
  A job scheduler: jobs with a start time, up to a million are waiting. It should start every job on time, without checking all of them every second. New ones arrive constantly, and jobs can be cancelled. How do you build it with a heap? How long does the scheduler sleep?
answer: |
  Min-heap by start time. The top one is **always the next**. So the scheduler only looks at one.

  ```text
  repeat:
      if heap is empty: sleep until something's added
      top = heap[0]
      if top was cancelled: throw away, on
      if top.time <= now: remove, start
      otherwise: sleep until top.time, OR until something new is added
  ```

  **The second half of the last line is important.** If it sleeps for an hour, and in the meantime a job arrives that's to start in 5 seconds, it has to be woken. In code: a condition variable with a time limit. When adding, wake it **if the new job is at the very top**.

  **Cancelling:** lazily. Note the ID in a set `cancelled`, and throw it away when it comes to the top. If very many are cancelled far in the future, dead ones pile up. Then rebuild the heap when more than half are dead: O(n), rarely.

  With a million, inserting takes 20 swaps. It hardly matters.

  What's missing is durability: after a restart, everything's gone. In production, the jobs would additionally be in a database with an index on the start time. That index is a sorted tree, by the way, and does the same job as the heap.
:::
