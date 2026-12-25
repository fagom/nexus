---
title: Two runners on a track
level: beginner
minutes: 11
summary: "One runs twice as fast as the other. If the track's a circle, they meet. If it has an end, the slow one is exactly halfway when the fast one arrives. Two problems, one trick."
outcomes:
  - Detect a cycle without extra memory
  - Find where the cycle begins, and explain why it works
  - Find the middle and the k-th from the end in one pass
  - Recognise the method where there isn't any list
key_points:
  - In a circle, the gap shrinks by one each round. So they're certain to meet.
  - After the meeting, one starts from the beginning, both at the same speed. They meet at the start of the cycle.
  - When the fast one is at the end, the slow one is in the middle.
  - A fixed gap of k finds the k-th from the end.
  - It works with everything that has exactly one successor.
references:
  - {kind: article, title: "Cycle detection", url: "https://en.wikipedia.org/wiki/Cycle_detection", source: Wikipedia, minutes: 12, why: "With proof and faster variants, and where it's used, for example in testing random number generators."}
  - {kind: article, title: "Tortoise and Hare Algorithm", url: "https://cp-algorithms.com/others/tortoise_and_hare.html", source: CP-Algorithms, minutes: 8, why: "The calculation for the start of the cycle, briefly and cleanly."}
  - {kind: docs, title: "VisuAlgo: Linked List", url: "https://visualgo.net/en/list", source: VisuAlgo, minutes: 10, why: "To play with lists before you follow two pointers through them."}
interview:
  - q: Why do they certainly meet, and can't jump over each other?
    level: intermediate
    a: "As soon as both are in the cycle, I look at the gap from the fast one to the slow one ahead of it. Each round the fast one gains exactly one step. So the gap goes from d to d minus 1 and so on down to 0. With a difference of one, it can't skip zero. With three steps instead of two it could. And it takes at most one lap, so O(n) altogether."
  - q: Find the duplicate number in an array with n plus 1 numbers from 1 to n, without changing it and without extra memory.
    level: advanced
    a: "I read the array as a linked list. From place i, it goes on to place nums of i. Since a value occurs twice, two places point to the same one, and that's the beginning of a cycle. So Floyd, two pointers until they meet, then one from the beginning, and the meeting point is the duplicate. O(n) time, O(1) memory. Alternatively binary search on the value, that's n log n and easier to explain."
---
Two friends run in Cubbon Park, Arjun twice as fast as Kavya. How does Kavya find out, with her eyes on the ground, whether the path is a **circle**?

Easy: if Arjun comes past her **again**, it is one. If he never comes back, the path has an end somewhere.

## Is there a circle in it?

With linked lists, a node can by mistake point back to an earlier one. If you walk along it, you never get out.

With a set of visited nodes, you'd find it at once, but it costs O(n) memory. With two runners it costs **nothing**.

:::slides
title: "1 → 2 → 3 → 4 → 5 → 6 → back to 3"
frames:
  - {title: "Start", step: 1, text: "Both at node 1. The 6 points back to the 3."}
  - {title: "Round 1", step: 2, text: "Slow one step, fast two."}
  - {title: "Round 2", step: 3, text: "Fast is in the circle already."}
  - {title: "Round 3", step: 4, text: "Fast has gone round and is behind slow again."}
  - {title: "Round 4: they meet", step: 5, text: "On node 5. **So there's a circle.**"}
:::

```python
def has_cycle(head):
    slow = fast = head
    while fast and fast.next:
        slow = slow.next
        fast = fast.next.next
        if slow is fast:
            return True
    return False
```

**Can the fast one jump over the slow one?** No. In the circle, it catches up exactly *one* step each round. The gap goes 3, 2, 1, 0. There's no way past 0.

:::note
kind: warning
title: "Check both"
text: "`while fast and fast.next`. The fast one takes two steps, so both must exist. If you leave one out, it crashes for lists of either even or odd length, and in your test you probably only had one of them."
:::

## Where does the circle begin?

Now something that looks like magic. After the meeting: put **one** back to the start. Now both run at **the same** speed. Where they meet, the circle begins.

:::diagram
title: Why it works
nodes:
  s: user 0,1.5 Start
  e: gateway 5,1.5 Entrance
  m: agent 10,1.5 Meeting point
links: ["s -> e: a steps", "e -> m: b steps", "m ..> e: c steps, back round"]
hot: [e]
caption: "Slow has walked a + b. Fast has walked twice as much, and the difference is whole laps."
:::

Let the way to the entrance be **a**, from there to the meeting point **b**, and the rest of the circle **c**.

- Slow walked `a + b`. Fast walked twice that, so `2(a + b)`.
- The difference, `a + b`, is made of whole laps of length `b + c`.
- With one lap: `a + b = b + c`, so **a = c**.

From the start to the entrance it's just as far as from the meeting point to the entrance. (With several laps it's a = c plus whole laps, and the result is the same.)

:::quiz
questions:
  - q: "The list has a circle, and the entrance is the head itself (a = 0). What happens in the second part?"
    options: ["Endless loop", "They're already standing on the same node, the head. Right", "Wrong result", "Crash"]
    answer: 2
    why: "With a = 0, c = 0 as well, so the meeting point is the entrance. No special case."
  - q: "What if the fast one took 3 steps instead of 2?"
    options: ["The gap shrinks by 2, so it could jump over the slow one, and the proof no longer holds", "It would always be better", "Then it's O(1)", "Nothing changes"]
    answer: 1
    why: "2 and 1 is the simplest pair for which the meeting is obvious."
:::

## The middle

No circle, but a path with an end. When Arjun arrives, Kavya is exactly **halfway**.

:::slides
title: Find the middle in one pass
frames:
  - {title: "Fast is at the end", step: 6, text: "With 6 nodes, slow is on the 4, the second of the two middles."}
  - title: "With an odd length"
    text: "With 5 nodes, it's exactly on the 3."
    viz:
      - {type: list, values: [1, 2, 3, 4, 5], pointers: {slow: 2, fast: 4}, tones: {2: found}}
:::

Without this trick you'd walk twice: once to count, once to the middle. That's also O(n), and honestly not worse. But in combination it's handy: middle + reverse = palindrome test. Middle + merge = merge sort for lists.

## The k-th from the end

Same speed, but with a **head start**. Let one go k steps ahead. Then both walk. When the front one falls off the end, the back one is exactly k from the end.

```python
def remove_kth_from_end(head, k):
    dummy = Node(0, head)
    front = back = dummy
    for _ in range(k + 1):         # one more, so back stops BEFORE the one to delete
        front = front.next
    while front:
        front, back = front.next, back.next
    back.next = back.next.next
    return dummy.next
```

## Where there's no list

The method only needs one thing: **from each state there's exactly one next.**

:::cards
title: Hidden circles
items:
  - {front: "Happy number: add up the squares of the digits, again and again. Does it reach 1?", back: "Each number has exactly one next. Either 1, or it goes in a circle. Two runners, no memory."}
  - {front: "n + 1 numbers from 1 to n, one is duplicated", back: "From place i jump to place nums[i]. Two places with the same value lead to the same place, that's the entrance."}
  - {front: "Does my random number generator repeat itself?", back: "The state determines the next state. So there's a circle, and its length is its quality."}
:::

:::sort
prompt: What do you use?
buckets: [Double speed, Fixed gap, Neither]
items:
  - {text: "Is there a circle?", into: Double speed, why: "The classic."}
  - {text: "The third from the end", into: Fixed gap, why: "A head start of 3."}
  - {text: "Middle of an array", into: Neither, why: "`a[len(a) // 2]`. An array knows its length."}
  - {text: "A circle in a graph in which nodes have several arrows", into: Neither, why: "There isn't exactly one next. Use depth-first search."}
:::

:::video
youtube_id: gBTe7lFR3vc
title: "Linked List Cycle - Floyd's Tortoise and Hare - Leetcode 141 - Python"
channel: NeetCode
minutes: 10
why: "First with a set, then with two pointers, with the reason why they meet."
:::

:::think
prompt: |
  Two linked lists run together somewhere and share the rest: A = 1 → 2 → **8 → 9**, B = 5 → 6 → 7 → **8 → 9**. Find the first shared node, with O(1) memory. The lists are of different lengths. How do you make sure that both arrive there at the same time?
answer: |
  The problem is only the different run-up: 2 nodes in A, 3 in B.

  **Way 1:** measure both lengths, give the longer one a head start by the difference, then walk together. Easy to explain.

  **Way 2, very short:** each walks its own list, and then the **other one's**.

  ```python
  def intersection(a, b):
      p, q = a, b
      while p is not q:
          p = p.next if p else b
          q = q.next if q else a
      return p
  ```

  p walks 2 + 2 (rest) + 3 = 7 steps to the shared node, q walks 3 + 2 + 2 = 7. **Both the same**, because both walk A's run-up, B's run-up and the shared rest.

  If there's no shared node? Then both reach `None` at the same time after both lists, and `None is None` ends the loop. Beautiful.

  Watch out: compare the **nodes** (`is`), not the values. Two different nodes can both hold an 8.
:::
