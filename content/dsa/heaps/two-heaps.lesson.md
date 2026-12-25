---
title: Holding the middle
level: advanced
minutes: 10
summary: "The median price of all orders, up to date after each new one. Two heaps, lying back to back, always know exactly the two values in the middle."
outcomes:
  - Keep the median of a stream up to date
  - Keep the halves balanced with a fixed sequence
  - Choose from two sets by two criteria
  - Name the limits, and what's used at large scale
key_points:
  - The lower half in a max-heap, the upper half in a min-heap. The middle lies at the two tops.
  - Always insert through the other half. Then the order's right by itself.
  - The sizes may differ by at most one.
  - Two heaps also help with "first available, then best".
references:
  - {kind: docs, title: "Python: heapq", url: "https://docs.python.org/3/library/heapq.html", source: Python, minutes: 10, why: "heappushpop does two steps in one, and is made for this."}
  - {kind: article, title: "Priority Queues", url: "https://algs4.cs.princeton.edu/24pq/", source: "Sedgewick, Wayne", minutes: 25, why: "The running median is one of the exercises (dynamic median finding)."}
  - {kind: docs, title: "VisuAlgo: Binary Heap", url: "https://visualgo.net/en/heap", source: VisuAlgo, minutes: 10, why: "To look at both kinds of heap side by side."}
interview:
  - q: Median of a data stream. Why two heaps?
    level: advanced
    a: "The median only depends on the middle. So I need the largest of the smaller half and the smallest of the larger half. That's exactly what a max-heap and a min-heap give me in O(1). When inserting I push the new one into the lower, move its largest to the upper, and if the upper is then larger, move its smallest back. So the order between the halves is always right and the sizes differ by at most one. Inserting O(log n), asking O(1)."
  - q: And if the numbers are only between 0 and 100? And with billions?
    level: advanced
    a: "With 0 to 100, an array of 101 counters is enough. For the median I add up until half is reached, that's constant. With billions of arbitrary numbers I can't store all of them. Then I take an approximation such as a t-digest or a histogram with fine buckets. They need a few kilobytes, can be merged over several servers, and are especially accurate at the edges, for example for the 99th percentile."
---
A shop looks at every order as it arrives, and wants to know the **median** price: the one in the middle. (The average would be ruined by one order for a crore.)

Prices: `5, 15, 1, 3, 8`. After every one, the median's wanted.

Sort again each time? O(n log n) per order. Keep a sorted list? Inserting moves things, O(n).

Look at it like this: what do you really need? Only the **middle**. Who's in which place at the edges doesn't matter.

## Two halves, back to back

Divide into a small and a large half. Now you need:

- the **largest of the small ones** → max-heap
- the **smallest of the large ones** → min-heap

The median is at the top of one, or halfway between the two.

:::slides
title: "5, 15, 1, 3, 8"
frames:
  - {title: "5", step: 2, text: "In the lower half. Median 5."}
  - {title: "15", step: 3, text: "Belongs up. One on each side: (5 + 15) / 2 = 10."}
  - {title: "1", step: 4, text: "Belongs down. There are two below: the median is at the top of the larger half, 5."}
  - {title: "3", step: 5, text: "Down as well. Now it would be 3 to 1, so the **largest moves up**: the 5. Median (3 + 5) / 2 = 4."}
  - {title: "8", step: 6, text: "Belongs up, then the smallest there (the 5) moves back. Median 5."}
:::

## Three lines without any `if` about the size

You could now compare: is the new one smaller than the median? Then down, otherwise up. And balance after that. With empty heaps and equal values that becomes a tangle.

Simpler: **always send it through both.**

```python
import heapq

class MedianFinder:
    def __init__(self):
        self.low, self.high = [], []              # low holds negative values

    def add(self, x):
        heapq.heappush(self.low, -x)
        heapq.heappush(self.high, -heapq.heappop(self.low))
        if len(self.high) > len(self.low):
            heapq.heappush(self.low, -heapq.heappop(self.high))

    def median(self):
        if len(self.low) > len(self.high):
            return -self.low[0]
        return (-self.low[0] + self.high[0]) / 2
```

:::order
prompt: "What do the three steps guarantee?"
items:
  - "New one into the lower half"
  - "The largest from the lower to the upper. Now none below is larger than any above"
  - "If the upper has become too large, its smallest goes back"
why: "After step 2 the **order** is right, whatever x was. After step 3 the **sizes** are right: equal, or the lower one more. Both without knowing where x belongs."
:::

Insert: O(log n). Ask: O(1).

:::quiz
questions:
  - q: "Why does the median survive an order for a crore, but the average doesn't?"
    options: ["The median rounds", "The average is calculated wrongly", "It doesn't survive it", "For the median only the position counts. One more on the right moves it by at most one place"]
    answer: 4
    why: "That's why dashboards show response times as median and percentiles, and not as the average."
  - q: "The median of the **last 1,000** values is wanted. What's now missing?"
    options: ["Nothing", "A third heap", "You have to be able to remove a certain old value, and a heap can't do that", "Sorting"]
    answer: 3
    why: "Either lazily: mark as deleted and throw away when at the top, and count the real sizes separately. Or a sorted structure."
:::

## Two heaps for two questions

The pair of heaps also solves quite different tasks: when you first have to ask "**who's available at all?**" and then "**who's the best of them?**"

:::compare
title: First available, then best
tabs:
  - label: Investing
    text: |
      Projects need starting capital and bring a profit. You have ₹1 and may do 3. Which ones?

      Heap 1 by **capital needed** (smallest on top): what can I afford now?
      Heap 2 by **profit** (largest on top): of those, the best.

      After every project you have more, and move more over from 1 to 2.
  - label: Processor
    text: |
      Tasks arrive at different times and have a duration. Always the **shortest available** next.

      Sorted by arrival, then a heap by duration. If the heap is empty, jump to the next arrival.
  - label: Meeting rooms
    text: |
      Free rooms by number, occupied ones by end.

      At every new meeting: everyone whose end is reached moves back to the free ones. Then take the smallest free one.
:::

```python
def best_capital(k, capital, projects):            # projects: (needed, profit)
    waiting, ready = sorted(projects), []
    i = 0
    for _ in range(k):
        while i < len(waiting) and waiting[i][0] <= capital:
            heapq.heappush(ready, -waiting[i][1])
            i += 1
        if not ready:
            break
        capital += -heapq.heappop(ready)
    return capital
```

Everyone moves over **at most once**. So O(n log n).

## At large scale

:::sort
prompt: What do you take for the median?
buckets: [Two heaps, Count, Approximation]
items:
  - {text: "10,000 prices, exact, after each one", into: Two heaps, why: "Made for this."}
  - {text: "Ages of all users", into: Count, why: "121 counters. Add up until you reach the middle."}
  - {text: "99th percentile of the response time over 200 servers", into: Approximation, why: "Send histograms or t-digests, and add them up. Percentiles themselves can't be averaged!"}
  - {text: "Marks from 0 to 100, for a whole country", into: Count, why: "A small, known range. 101 counters are enough, however many students there are."}
:::

:::note
kind: warning
title: You can't average medians
text: "Server A has median 10 ms, server B 100 ms. The overall median **isn't** 55. It depends on how many requests each had and how they're distributed. This mistake is on a great many dashboards."
:::

:::video
youtube_id: itmhHWaHupI
title: "Find Median from Data Stream - Heap & Priority Queue - Leetcode 295"
channel: NeetCode
minutes: 23
why: "Develops the solution from the sorted list, and shows why heaps are enough."
:::

:::think
prompt: |
  Two heaps keep the median. Now you want the **95th percentile** of a stream instead: the value below which 95% lie. What do you change? And why isn't the change quite enough for the 99.9th percentile over a day with a billion values?
answer: |
  Only the **balance** changes. Instead of half and half: the lower heap holds 95%, the upper 5%. The answer is the top of the lower (the largest of the lower 95%).

  After every insertion: let n be the total. The lower one should hold `ceil(0.95 · n)`. If it has too many, its largest moves up. If too few, the smallest from above comes down. The order between the halves is kept by the same trick (through the other one).

  **With a billion values** both heaps together hold a billion numbers: 8 GB in the tightest case, in Python many times that. For **one** number on a dashboard. And you can't combine the heaps of several servers.

  So an approximation: a histogram with buckets that grow by about 1% each (…, 100, 101, 102.01 …). From 1 µs to 1 hour, that's some 2,200 buckets, a few kilobytes. Each value: one counter up. Percentile: add up until 99.9% is reached. The error's below 1%, and histograms from 200 servers can simply be added.

  Exactness costs a great deal here and brings nobody anything. Whether it's 412 or 414 ms makes no difference to any decision.
:::
