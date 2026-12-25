---
title: The best three of a stream
level: intermediate
minutes: 10
summary: "A leaderboard with three places and millions of results. You only have to beat the weakest on the board. That's why, for the largest, you need a heap in which the smallest is at the top."
outcomes:
  - Find the k largest from a stream with O(k) memory
  - Explain why a min-heap is needed for the largest
  - Choose between sorting, heap and quickselect
key_points:
  - Keep only k elements. At the top is the weakest winner.
  - Whoever doesn't beat it is out at once. Usually one comparison is enough.
  - O(n log k) time, O(k) memory, for endless streams too.
  - If everything's in memory and only the k-th is wanted, quickselect takes O(n) on average.
references:
  - {kind: docs, title: "Python: heapq.nlargest", url: "https://docs.python.org/3/library/heapq.html", source: Python, minutes: 8, why: "The finished function, including advice on when sorting is better."}
  - {kind: article, title: "Quicksort (Selection)", url: "https://algs4.cs.princeton.edu/23quicksort/", source: "Sedgewick, Wayne", minutes: 20, why: "Quickselect is a by-product of dividing around a pivot."}
  - {kind: article, title: "Priority Queues", url: "https://algs4.cs.princeton.edu/24pq/", source: "Sedgewick, Wayne", minutes: 25, why: "Contains top-k from a stream as a standard example."}
interview:
  - q: Find the k-th largest element. Which ways are there?
    level: intermediate
    a: "Sorting, n log n, one line. A min-heap of size k, n log k, with only k in memory and suitable for streams. Quickselect, O(n) on average, it divides as in quicksort but follows only the side with the k-th place. With a random pivot the bad case is extremely unlikely. For an array in memory I'd name quickselect as the fastest and write the heap, since it's shorter and harder to get wrong."
  - q: Top 10 products over 50 servers. How?
    level: advanced
    a: "If each product lives on just one server, each reports its top 10, and I merge 500 candidates. If the counts are spread over all of them, that's wrong. A product that's eleventh everywhere can be first in total. Then I first have to repartition by product so that all counts for one end up in one place, or work with an approximation such as a count-min sketch, which can be added up."
---
A cricket app gets the results of thousands of matches: `5, 1, 9, 3, 7, 8, 2 …` and shows the **three best**.

Remember everything and sort at the end? The stream never ends.

Think like the board: it has three places. If a new number comes, there's **one** question: is it better than the **weakest on the board**? If not, away. If yes, the weakest flies out.

Whom do you have to know quickly? The **smallest** of the three. So a min-heap, although you're looking for the largest. This confuses everyone the first time.

:::slides
title: "The three largest of 5 1 9 3 7 8 2"
frames:
  - {title: "First fill up", step: 4, text: "5, 1, 9. At the top is the 1, the weakest winner."}
  - {title: "3 beats the 1", step: 5, text: "The 1 flies out, the bar's now at 3."}
  - {title: "7 beats the 3", step: 6, text: "The bar rises to 5."}
  - {title: "8 beats the 5", step: 7, text: "The bar rises to 7."}
  - {title: "2 has no chance", step: 8, text: "**One** comparison, done. That's how it is for most."}
  - {title: "Result", step: 9, text: "In the heap 7, 8, 9. And the top one, the 7, is the **third largest**."}
:::

```python
import heapq

def top_k(stream, k):
    heap = []
    for x in stream:
        if len(heap) < k:
            heapq.heappush(heap, x)
        elif x > heap[0]:
            heapq.heapreplace(heap, x)       # smallest out, new one in
    return heap                               # heap[0] is the k-th largest
```

For a billion numbers and k = 10, there are ten numbers in memory.

:::note
kind: tip
title: The rule to remember
text: "k **largest** → **min**-heap. k **smallest** (the nearest taxis, for example) → **max**-heap. At the top is always the one who'd fly out next."
:::

## Three ways

:::compare
title: The k-th largest of n
tabs:
  - label: Sort
    text: |
      `sorted(a)[-k]`. O(n log n).

      One line. If n is small or k almost as large as n, just right.
  - label: Heap
    text: |
      O(n log k), memory O(k).

      For streams, for small k, if not everything fits in memory.
  - label: Quickselect
    text: |
      Divide around a random pivot, as in quicksort. But then only go on in the **side in which place k lies**.

      n + n/2 + n/4 + … = **O(n)** on average. Changes the array. Not for streams.
:::

```python
import random

def kth_largest(a, k):
    pivot = random.choice(a)
    larger = [x for x in a if x > pivot]
    equal = a.count(pivot)
    if k <= len(larger):
        return kth_largest(larger, k)
    if k <= len(larger) + equal:
        return pivot
    return kth_largest([x for x in a if x < pivot], k - len(larger) - equal)
```

This version is easy to read and needs extra memory. In place, you'd use the partition from quicksort.

:::quiz
questions:
  - q: "k = 3, and you use a **max**-heap with all the elements. Is that wrong?"
    options: ["Yes", "Only for sorted data", "No: build it in O(n), take out k times, O(n + k log n). But everything has to be in memory", "It returns the smallest"]
    answer: 3
    why: "Right and fast, if everything's there. For an endless stream it's no use."
  - q: "`kth_largest` without a separate treatment of equal ones: what happens with an array of a million fives?"
    options: ["Each step excludes only one: O(n²), and the recursion overflows", "Nothing special", "It returns 0", "It's faster"]
    answer: 1
    why: "Many equal values are the typical trap with quicksort relatives. That's why the three parts: larger, equal, smaller."
:::

## By what is it sorted?

"Largest" can mean anything. Put a tuple with the measure at the front:

:::cards
title: What goes in the heap?
items:
  - {front: "The k nearest taxis", back: "Distance. The nearest are the *smallest*, so max-heap: `(-distance, taxi)`. The square of the distance is enough, no root needed."}
  - {front: "The k most frequent words", back: "First count, then `(count, word)` through a min-heap of size k."}
  - {front: "The k-th smallest in a matrix with sorted rows", back: "A heap with the front one of each row. Take out k times, refill from the same row. You know that: merging k lists."}
  - {front: "k pairs with the smallest sums from two sorted lists", back: "Begin with (0, 0). After (i, j) come (i+1, j) and (i, j+1). Remember what's already been in."}
:::

:::sort
prompt: Which way?
buckets: [Heap of size k, Sort, Quickselect]
items:
  - {text: "The ten slowest requests since the start of the server", into: Heap of size k, why: "An endless stream."}
  - {text: "Median of an array of 10 million numbers, once", into: Quickselect, why: "k = n/2. The heap would be large, and there's no need to sort everything."}
  - {text: "Whole ranking of 200 participants", into: Sort, why: "You need all of them in order."}
:::

## Over many servers

50 servers each count clicks. The ten most clicked products?

:::order
prompt: "So that the result's right:"
items:
  - "Each server counts what arrives there"
  - "The counts are redistributed: all for the same product to the same place"
  - "Every place adds up, and keeps its own top 10"
  - "One collects all of the top 10 lists and merges them"
why: "If you leave out the second step and take each server's top 10 straight away, a product that's **11th** everywhere is missing. In total it might be first."
:::

:::video
youtube_id: hOjcdrqMoQ8
title: "Kth Largest Element in a Stream - Leetcode 703 - Python"
channel: NeetCode
minutes: 11
why: "Explains the reversal (min-heap for the largest) calmly, with a drawing."
:::

:::think
prompt: |
  A shop wants to show the "most viewed of the last hour", continuously updated. Your heap knows the largest since the start. Why can't it forget, and what do you do instead?
answer: |
  The heap has **thrown away** everything that wasn't good enough. If a winner's an hour old and leaves, one of those thrown away should move up. But nobody knows them any more.

  And there's a second problem: the counts change constantly. An entry `(count, product)` in the heap is out of date after the next click.

  **Instead:** time buckets. For every minute, a small counter per product. For the last hour, 60 counters.

  - Click: count up in the current minute, and in the running total.
  - Every minute: subtract the oldest counter from the total, throw it away.
  - The top 10: every few seconds, go over the running total once with a heap of size 10. With 100,000 active products, that takes a few milliseconds up to tens of milliseconds.

  So the answer is a few seconds old. Nobody notices this on a home page.

  Lesson: a heap of size k is right when the **quantity only grows**. As soon as something can expire or change, you need the complete data, and calculate the top k from it now and then.
:::
