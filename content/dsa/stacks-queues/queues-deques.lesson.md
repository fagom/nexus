---
title: First come, first served, with exceptions
level: intermediate
minutes: 11
summary: "A queue at the ticket counter, a ring that never gets full, and a waiting list from which hopeless candidates are struck off at once. With that you know the maximum of every window in O(n)."
outcomes:
  - Use the right tool for a queue in your language
  - Build a ring buffer
  - Find the maximum of every window in O(n)
  - Make a queue out of two stacks
key_points:
  - For a queue use a deque, never pop(0) on a list.
  - A ring buffer needs one array and two numbers. It never moves anything.
  - Whoever's older and smaller than the new one can never be the maximum again. Strike it off.
  - At the front of the deque is always the maximum of the window.
references:
  - {kind: docs, title: "Python: collections.deque", url: "https://docs.python.org/3/library/collections.html", source: Python, minutes: 8, why: "With `maxlen` it's a ring buffer straight away."}
  - {kind: article, title: "Circular buffer", url: "https://en.wikipedia.org/wiki/Circular_buffer", source: Wikipedia, minutes: 7, why: "How to tell full from empty. The classic trap."}
  - {kind: article, title: "Minimum stack / Minimum queue", url: "https://cp-algorithms.com/data_structures/stack_queue_modification.html", source: CP-Algorithms, minutes: 15, why: "Three ways to know the minimum of a queue, compared."}
interview:
  - q: Sliding window maximum in O(n). Explain what's in the deque.
    level: advanced
    a: "Places of elements that could still become a maximum. Values falling from front to back. When a new one comes, I remove at the back all those that aren't larger, because they're older and not larger, so the new one beats them in every future window. Then I append it. At the front I remove what has fallen out of the window. The front one is then the maximum. Each in once, out once, so O(n) instead of n log k with a heap."
  - q: Build a queue from two stacks. What does it cost?
    level: intermediate
    a: "One stack for coming in, one for going out. When taking out, if the out stack is empty, I tip the whole in stack over. That turns the order round, and the oldest is on top. If it isn't empty, I only take from it. Each element is moved exactly once, so O(1) on average, although a single operation may be O(n). Important is that I only tip when the out stack is really empty."
---
A ticket counter in Mysuru. Whoever comes first is served first. **First in, first out.**

```python
from collections import deque
q = deque()
q.append(x)        # join at the back
q.popleft()        # served at the front
```

Both O(1). A deque can do it at **both** ends. (`list.pop(0)` would do the same, but moves everyone each time. You know that already.)

Queues are everywhere: print jobs, requests to a server, breadth-first search in graphs.

## A ring

How can you take off at the front without moving anything? By letting the **beginning** wander.

An array with 5 places, bent into a ring. Two numbers: where's the front one, and how many are there?

:::slides
title: Ring buffer with 5 places
frames:
  - title: "Three in it"
    text: "head = 0, size = 3. The next one goes to place (0 + 3) % 5 = 3."
    viz:
      - {type: array, values: [A, B, C, null, null], pointers: {head: 0}, tones: {3: dim, 4: dim}}
  - title: "Serve two, three join"
    text: "head moves to 2. Now D, E, **and F goes to place 0**, which has become free."
    viz:
      - {type: array, values: [F, null, C, D, E], pointers: {head: 2}, tones: {0: found, 1: dim}}
  - title: "Nobody ever moved"
    text: "The order is C, D, E, F: from head, round the corner. `(head + i) % 5`."
    viz:
      - {type: array, values: [F, null, C, D, E], pointers: {head: 2}, tones: {2: active, 3: active, 4: active, 0: active}}
:::

If it's full, you either enlarge it or **overwrite the oldest**. The latter is perfect for "the last 1,000 log lines": `deque(maxlen=1000)`.

:::note
kind: warning
title: Full or empty?
text: "If you store head and tail instead of head and size, then `head == tail` means both \"empty\" and \"full\". Every beginner falls into this. Store the size, or always leave one place free."
:::

## The maximum of every window

Now to the task that remained open with the fixed window. `[1, 3, −1, −3, 5, 3, 6]`, window size 3. For each window the maximum.

The problem was: if the maximum leaves, who's the next? So you need a list of **candidates for succession**.

And who can be struck off this list? Imagine an office. You're 50, and a new one comes who's **younger and better**. Will you ever become boss? No: they'll stay longer than you, and are better. You can stop hoping.

:::slides
title: The list of candidates
frames:
  - {title: "1", step: 2, text: "The only candidate."}
  - {title: "3 comes", step: 3, text: "Younger and larger than the 1. The 1 is struck off."}
  - {title: "−1 comes", step: 4, text: "Smaller than the 3, but it'll stay longer. **It stays on the list as a successor.** The first window is full: maximum 3."}
  - {title: "−3 comes", step: 5, text: "Likewise at the back. The 3 is still in the window."}
  - {title: "5 comes", step: 6, text: "Beats everyone. The list is only the 5."}
  - {title: "3 comes", step: 7, text: "Successor of the 5."}
  - {title: "6 comes", step: 8, text: "Everyone out. Results: 3, 3, 5, 5, 6."}
:::

```python
def window_max(a, k):
    q, out = deque(), []                 # places, values falling
    for i, x in enumerate(a):
        while q and a[q[-1]] <= x:       # younger and at least as large
            q.pop()
        q.append(i)
        if q[0] <= i - k:                # fallen out of the window
            q.popleft()
        if i >= k - 1:
            out.append(a[q[0]])
    return out
```

:::order
prompt: "The four movements per step."
items:
  - "At the back, strike off everyone the new one beats"
  - "Append the new one"
  - "At the front, take off whoever's too old"
  - "If the window's full, the front one is the answer"
why: "It's a monotonic stack from which something can fall at the bottom as well. That's exactly what needs a deque."
:::

:::quiz
questions:
  - q: "Why not simply a heap?"
    options: ["Doesn't work", "A heap is faster", "Heaps can't find a maximum", "It works: O(n log k), if you ignore entries that are too old. The deque is O(n)"]
    answer: 4
    why: "In an interview the heap is a good first answer. Then improve it with the thought about the hopeless candidates."
  - q: "How many can be in the deque at most?"
    options: ["1", "n", "k", "log k"]
    answer: 3
    why: "With falling values, nobody's struck off, and at the front one falls out per step. So O(k) memory."
:::

## A queue of two stacks

A popular interview question. You only have stacks. Build a queue.

Imagine a pile of plates. If you **tip it over** onto a second pile, the bottom one is at the top.

```python
class Queue:
    def __init__(self):
        self.inbox, self.outbox = [], []
    def push(self, x):
        self.inbox.append(x)
    def pop(self):
        if not self.outbox:                       # only if empty!
            while self.inbox:
                self.outbox.append(self.inbox.pop())
        return self.outbox.pop()
```

Each element is tipped over exactly **once**. So O(1) on average.

:::sort
prompt: Which one?
buckets: [Queue, Stack, Deque with candidates]
items:
  - {text: "Print jobs", into: Queue, why: "Whoever comes first."}
  - {text: "Undo", into: Stack, why: "The last first."}
  - {text: "Highest temperature of the last 24 hours, new each minute", into: Deque with candidates, why: "Maximum of a sliding window."}
  - {text: "Shortest path in a maze", into: Queue, why: "Breadth-first search. Comes with the graphs."}
:::

:::video
youtube_id: DfljaUwZsOk
title: "Sliding Window Maximum - Monotonic Queue - Leetcode 239"
channel: NeetCode
minutes: 16
why: "Goes through the candidates in detail, and compares the cost."
:::

:::think
prompt: |
  A website should show "visitors in the last 5 minutes", for a page with 20,000 hits per second. A queue with all timestamps would be exact. How large would it be, and how do you manage with 300 numbers instead?
answer: |
  Exact: 20,000 × 300 s = **6 million** timestamps, at 8 bytes about 48 MB, plus in Python several times as much. Constantly in and out.

  With **300 buckets**, one per second, in a ring:

  ```python
  class HitCounter:
      def __init__(self, span=300):
          self.n, self.count, self.stamp = span, [0] * span, [-1] * span
      def hit(self, t):
          i = t % self.n
          if self.stamp[i] != t:           # still from the previous lap
              self.stamp[i], self.count[i] = t, 0
          self.count[i] += 1
      def total(self, t):
          return sum(c for c, s in zip(self.count, self.stamp) if t - self.n < s <= t)
  ```

  Second 305 falls into the same bucket as second 5. The stamp next to it says whether the content is still valid. **Nobody has to tidy up**, old ones are simply overwritten.

  A hit is O(1), a question 300 additions. That's constant, no matter how much traffic there is.

  Price: exact only to the second. For this display, nobody minds.

  If you need *different* visitors rather than hits, counting isn't enough. A set per second would be exact, or a HyperLogLog per minute if about 1% error is fine.
:::
