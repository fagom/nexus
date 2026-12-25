---
title: Take the best now
level: intermediate
minutes: 11
summary: "Hopping over stones across a stream. You don't plan the way but only remember how far you'd get. When greedy is right, when it's a trap, and how to find out before you write code."
outcomes:
  - Tell greedy solutions from traps
  - Justify with a swap argument
  - Look for counterexamples systematically
  - Know the typical forms
key_points:
  - Greedy never takes anything back. So it needs a reason why it doesn't have to.
  - "Swap argument, every best solution can be rebuilt so that it contains my first choice."
  - First look for a counterexample. A small one with three elements usually exists.
  - Often it's sort by the right thing, then one pass.
references:
  - {kind: paper, title: "Algorithms, chapter 4: Greedy Algorithms", url: "https://jeffe.cs.illinois.edu/teaching/algorithms/book/04-greedy.pdf", source: Jeff Erickson, minutes: 50, why: "Begins with a warning: greedy almost never works. And then shows how to prove when it does."}
  - {kind: course, title: "Introduction to Greedy Algorithms", url: "https://usaco.guide/bronze/intro-greedy", source: USACO Guide, minutes: 20, why: "With examples in which greedy goes wrong."}
  - {kind: course, title: "Greedy Algorithms with Sorting", url: "https://usaco.guide/silver/greedy-sorting", source: USACO Guide, minutes: 25, why: "The question \"sort by what?\" to practise."}
interview:
  - q: How do you convince yourself that greedy is right?
    level: intermediate
    a: "First I look for a counterexample with two or three elements, or I let a brute force run against it. If I don't find one, I try the swap argument. I take any optimal solution that differs from mine in the first step, and show that I can swap in my choice without making it worse. Then there's always an optimal solution that contains my choice, and the rest is the same problem, only smaller."
  - q: Jump Game. Why is one variable enough?
    level: intermediate
    a: "Because the set of reachable places is always a connected range from 0 on. If I can get to place 7, I can get to every one before it too. So I only need to know its right edge. For each place within the edge, I extend it to i plus the jump there. If I reach a place that's beyond the edge, I'm stuck. O(n) time and O(1) memory instead of n squared with DP."
---
Stepping stones across a stream in Kerala. On every stone there's a number: how far you may jump from here **at most**. `2, 3, 1, 1, 4, 0, 0`. Can you get to the last one?

You could think through all ways. Dynamic programming in O(n²) would do it too. But look at it: you don't need to know **how** to get to a stone. Only: how far does my reach go at the moment?

:::slides
title: How far do I get?
frames:
  - {title: "From 0: up to 2", step: 2, text: "Everything up to there is reachable, because you may also jump shorter."}
  - {title: "From 1: up to 4", step: 3, text: "The reach grows."}
  - {title: "From 2 and 3: nothing new", step: 5, text: "Doesn't matter."}
  - {title: "From 4: up to 8", step: 6, text: "Beyond the end. **Yes.**"}
:::

```python
def can_reach(a):
    far = 0
    for i, jump in enumerate(a):
        if i > far:
            return False                # I can't even get here
        far = max(far, i + jump)
    return True
```

That's **greedy**: at every step what looks best at the moment, and never taking anything back.

## Greedy is usually wrong

You've seen it: ₹6 with coins 1, 3, 4. Greedily 4 + 1 + 1, better 3 + 3. The first choice blocked the better way.

So the question is never "is there a greedy way?" but **"why can't my choice do any harm?"**

:::order
prompt: "Before you write a greedy solution:"
items:
  - "Say the rule in one sentence (\"always take the one that ends earliest\")"
  - "Look for a counterexample with 2 to 4 elements"
  - "Let it compete with a brute-force solution on random inputs"
  - "Give the reason with a swap"
  - "Only now write it"
why: "The third step takes five minutes and saves you from almost every wrong rule. If it fails, usually dynamic programming is the right way."
:::

## The swap argument

Jobs with different durations: 3, 1, 2 minutes. One after another. In which order's the **total waiting** the smallest?

Rule: shortest first. Why?

> Suppose in the best order a long one (3) comes directly before a short one (1). Swap the two. For everyone before and after, nothing changes. The short one waits 3 minutes less, the long one only 1 more. **So it got better.** So in the best order, there's no such pair, and that means: sorted.

You can do this argument with almost every greedy solution: *take any best solution, and swap my choice in.*

:::bars
title: Total waiting in minutes for 3, 1, 2
unit: min
caption: "Each waits until those before it are finished."
items:
  - {label: "3, 1, 2", value: 7}
  - {label: "3, 2, 1", value: 8}
  - {label: "1, 2, 3 (shortest first)", value: 4}
:::

:::quiz
questions:
  - q: "As many appointments as possible in one day, without overlaps. Which rule is right?"
    options: ["Always the shortest", "Always the one that starts earliest", "Always the one that ends earliest", "The one with the fewest conflicts"]
    answer: 3
    why: "Whoever ends earliest leaves the most space for the rest. For the others there are counterexamples: the earliest start may last all day, and a short one can sit in the middle of two long ones."
  - q: "Reach the last stone in as few jumps as possible. Is \"always jump as far as possible\" right?"
    options: ["Yes", "No. Better: jump to the place from which you'd get farthest **afterwards**", "Yes, if sorted", "Only with DP"]
    answer: 2
    why: "[2, 3, 1, 1, 4]: jumping 2 as far as possible lands on the 1. Jumping only 1 lands on the 3, and from there to the end."
:::

The fewest jumps, as rounds of a breadth-first search:

```python
def fewest_jumps(a):
    jumps = end = far = 0
    for i in range(len(a) - 1):
        far = max(far, i + a[i])
        if i == end:                    # the current jump is used up
            jumps += 1
            end = far
    return jumps
```

## A round trip with a tank

Petrol stations in a circle. At each there's `gas[i]`, and to the next you use `cost[i]`. From where can you get all the way round?

Two observations make a single pass out of n attempts:

1. If there's **less petrol in total** than you need, it doesn't work from anywhere.
2. If you start at A and get stranded at K, it doesn't work from **any** in between either. Because you arrived there with something in the tank (at least 0), and even that wasn't enough. So start again only after K.

```python
def start_station(gas, cost):
    if sum(gas) < sum(cost):
        return -1
    start = tank = 0
    for i in range(len(gas)):
        tank += gas[i] - cost[i]
        if tank < 0:
            start, tank = i + 1, 0
    return start
```

## Typical forms

:::cards
title: What's the greedy choice?
items:
  - {front: "Assign biscuits to children, each wants a minimum size", back: "Sort both. The smallest biscuit that's enough for the most modest child."}
  - {front: "Two people per boat, weight limit", back: "The heaviest with the lightest, if possible."}
  - {front: "Cut a text so that each letter occurs in only one piece", back: "Remember the last place of each letter. Extend the piece up to the furthest one."}
  - {front: "Connect ropes, costs = sum of lengths", back: "Always the two shortest. With a heap. That's also Huffman, the basis of ZIP."}
:::

:::sort
prompt: Greedy, or better not?
buckets: [Greedy works, Greedy goes wrong]
items:
  - {text: "Change with 1, 2, 5, 10, 20, 50", into: Greedy works, why: "Real currencies are designed like this."}
  - {text: "Change with 1, 3, 4", into: Greedy goes wrong, why: "₹6. Dynamic programming."}
  - {text: "Backpack, items can't be divided", into: Greedy goes wrong, why: "The best value per kilo may leave space over."}
  - {text: "Backpack with rice, lentils, sugar (divisible)", into: Greedy works, why: "Always the best value per kilo until it's full. Nothing remains free."}
  - {text: "Appointments with different **pay**, earn the most", into: Greedy goes wrong, why: "The one that ends earliest may pay badly. DP, sorted by end."}
:::

:::video
youtube_id: Yan0cv2cLy8
title: "Jump Game - Greedy - Leetcode 55"
channel: NeetCode
minutes: 16
why: "Starts with dynamic programming and shows how it shrinks to one variable."
:::

:::think
prompt: |
  Tasks with a deadline (day) and pay, each takes exactly one day: A (day 1, ₹50), B (day 1, ₹40), C (day 2, ₹30), D (day 2, ₹60). What's the most? A suggestion: "by deadline, take the best of each day." Find out whether this rule's right, and if not, what's better.
answer: |
  The rule: day 1 → A (50), day 2 → D (60). Together 110. That's right here.

  **Counterexample:** change C and D: A (day 1, ₹10), C (day 2, ₹30), D (day 2, ₹60). By the rule: day 1 → A (10), day 2 → D (60) = 70. Better: day 1 → **C** (30), day 2 → D (60) = **90**. Tasks with a later deadline may be done earlier.

  **Better:** go through the tasks by deadline. Always take one on for the time being. If there are then more than there are days up to now, **throw out the worst paid**. So a min-heap.

  ```python
  import heapq

  def best_pay(tasks):                       # (deadline, pay)
      kept = []
      for day, pay in sorted(tasks):
          heapq.heappush(kept, pay)
          if len(kept) > day:
              heapq.heappop(kept)            # one too many: the cheapest goes
      return sum(kept)
  ```

  Is that still greedy? It does take something back, but in a controlled way. "Greedy with regret" is a pattern in its own right, and a heap is almost always involved.

  Reason: at every point, the heap contains the best selection that can be managed up to this day. If one too many is in it, *someone* has to go, and the cheapest is the smallest loss.
:::
