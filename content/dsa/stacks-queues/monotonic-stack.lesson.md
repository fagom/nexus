---
title: Waiting for someone larger
level: intermediate
minutes: 12
summary: "How many days until it's warmer? Every day waits in a stack until a warmer one comes and releases it. With that, a whole class of tasks falls from n² to n."
outcomes:
  - Find for each element the next or previous larger or smaller one
  - Explain why the stack sorts itself
  - Calculate the largest rectangle in a histogram
key_points:
  - In the stack are the ones that haven't got an answer yet.
  - The new one releases everyone it beats. Then it waits itself.
  - Each is put on once and taken off once. So O(n).
  - Store places, not values. Then you know the distance too.
references:
  - {kind: course, title: "Stacks", url: "https://usaco.guide/gold/stacks", source: USACO Guide, minutes: 25, why: "Monotonic stacks with exercises in ascending difficulty."}
  - {kind: article, title: "Minimum stack / Minimum queue", url: "https://cp-algorithms.com/data_structures/stack_queue_modification.html", source: CP-Algorithms, minutes: 15, why: "The relatives of this idea, up to the window."}
  - {kind: video, title: "Sliding Window Maximum - Monotonic Queue", url: "https://www.youtube.com/watch?v=DfljaUwZsOk", source: NeetCode, minutes: 16, why: "The same principle, only that something can also fall off at the back. A preview of the next lesson."}
interview:
  - q: Why is the stack always sorted?
    level: intermediate
    a: "Because before I put something on, I take off everything that's smaller. What's left is at least as large. So from bottom to top it falls. This isn't a coincidence but follows from the meaning. In the stack are the days that haven't seen a warmer one. If there were a warmer one above a colder one, the colder one would have had its answer long ago."
  - q: Largest rectangle in a histogram in O(n)?
    level: advanced
    a: "For every bar I want to know how far a rectangle with its height reaches, left and right to the first smaller bar. I keep a stack with rising heights. When a smaller bar comes, it's the right limit for everyone that's higher. The left limit is the one that lies beneath it in the stack. At the end I append a bar of height 0, so that everyone is released. Each once on, once off, so O(n)."
---
A weather app. For every day it should say: **in how many days will it be warmer?**

Temperatures: `73 74 75 71 69 72 76 73`

Simple solution: from each day, walk to the right until there's a warmer one. If it gets colder and colder, that's O(n²).

Turn it round. It isn't you who's looking. **The days wait.** Each colder day sits down in the waiting room. When a warmer one comes, it calls out: "Everyone who's colder than me, you've got your answer."

:::slides
title: Who's released?
frames:
  - {title: "73 waits", step: 2, text: "Nobody to compare with. Into the waiting room."}
  - {title: "74 releases 73", step: 3, text: "Distance 1. The 74 sits down."}
  - {title: "75 releases 74", step: 4, text: "Likewise 1."}
  - {title: "71 and 69 wait", step: 6, text: "Colder and colder. In the stack from bottom to top: 75, 71, 69. **Sorted, without anyone sorting.**"}
  - {title: "72 releases 69 and 71", step: 7, text: "1 day and 2 days. The 75 stays seated, 72 isn't enough for it."}
  - {title: "76 releases 72 and 75", step: 8, text: "The 75 waited 4 days."}
  - {title: "The end", step: 9, text: "76 and 73 are left over. For them it never got warmer: 0."}
:::

```python
def days_until_warmer(t):
    out, stack = [0] * len(t), []           # the stack holds places
    for i, x in enumerate(t):
        while stack and t[stack[-1]] < x:
            j = stack.pop()
            out[j] = i - j
        stack.append(i)
    return out
```

## Why O(n)?

Again a loop inside a loop. And again you count over the whole run: every day is put on **once**, and taken off **at most once**. Together at most 2n.

And why is it enough to look only at the top one? Because the stack is sorted. If the top one (the coldest) isn't released, the ones below certainly aren't.

:::note
kind: tip
title: Always store the place
text: "From the place you get the value (`t[j]`), and the distance as well. The other way round doesn't work."
:::

## Four variants

:::compare
title: Which sign?
tabs:
  - label: Next larger
    text: |
      Take off while the top one is **smaller** than the new one. The new one is the answer for those taken off.

      The stack falls from bottom to top.
  - label: Next smaller
    text: |
      Take off while the top one is **larger**. The stack rises.
  - label: Previous larger
    text: |
      Same loop, but the answer is read at another moment: after taking off, whoever is **still at the top** is the previous larger one of the new one.
  - label: What about equal ones?
    text: |
      `<` or `<=`? Ask whether "larger" is meant strictly. With 75, 75 the first has not become *warmer* with the second. So `<`, and equal ones stay seated.
:::

:::quiz
questions:
  - q: "Input 5, 4, 3, 2, 1. How large does the stack get?"
    options: ["5, nobody's ever released", "1", "log 5", "0"]
    answer: 1
    why: "The worst case for the memory: O(n). Time nevertheless O(n), because nothing's taken off."
  - q: "The array is circular: after the last one it goes on with the first. What do you do?"
    options: ["Not solvable", "Go round twice (i from 0 to 2n − 1, place i % n)", "Sort", "Two stacks"]
    answer: 2
    why: "In the second round, those left over are released, if there's anyone larger at all. Put them on only in the first round."
:::

## The largest rectangle

Bars of heights `2 1 5 6 2 3`. What's the largest rectangle that fits in?

For each bar: how far can a rectangle with **its** height stretch? Left and right to the first **smaller** bar. That's twice "next smaller", and both can be read off when taking off.

:::slides
title: "Heights 2 1 5 6 2 3"
frames:
  - title: "5 and 6 wait"
    text: "Rising heights in the stack. As long as it rises, each could still go on to the right."
    viz:
      - {type: array, title: "heights", values: [2, 1, 5, 6, 2, 3], pointers: {i: 3}}
      - {type: stack, title: "waiting (heights)", items: [1, 5, 6]}
  - title: "The 2 comes: 6 is finished"
    text: "To the right it ends before the 2, to the left at the 5. Width 1, area 6."
    viz:
      - {type: array, title: "heights", values: [2, 1, 5, 6, 2, 3], pointers: {i: 4}, tones: {3: active}}
      - {type: stack, title: "waiting (heights)", items: [1, 5]}
  - title: "5 is finished as well"
    text: "To the right before the 2, to the left at the 1. Width 2, **area 10**."
    viz:
      - {type: array, title: "heights", values: [2, 1, 5, 6, 2, 3], pointers: {i: 4}, tones: {2: found, 3: found}}
      - {type: stack, title: "waiting (heights)", items: [1]}
:::

```python
def largest_rectangle(h):
    stack, best = [], 0
    for i, x in enumerate(h + [0]):               # the 0 releases everyone at the end
        while stack and h[stack[-1]] >= x:
            height = h[stack.pop()]
            left = stack[-1] if stack else -1
            best = max(best, height * (i - left - 1))
        stack.append(i)
    return best
```

The appended `0` is a small trick, called a *sentinel*. Without it, you'd need a second loop for all those still waiting at the end.

:::sort
prompt: Monotonic stack?
buckets: ["Yes", "No"]
items:
  - {text: "For every share price: how many days before it was it lower or equal, without a break?", into: "Yes", why: "Previous larger one, and the distance to it."}
  - {text: "Second largest number in the array", into: "No", why: "One pass, two variables."}
  - {text: "Remove k digits so that the number becomes as small as possible", into: "Yes", why: "If a smaller digit comes, take off larger ones before it, as long as you may."}
  - {text: "How many buildings can see the sea on the right?", into: "Yes", why: "Taking off everyone who's no higher. What remains sees the sea. Or simply from the right with a maximum."}
:::

:::video
youtube_id: cTBiBSnjO3c
title: "Daily Temperatures - Monotonic Stack - Leetcode 739 - Python"
channel: NeetCode
minutes: 11
why: "The example of the lesson, with a particular look at why the stack is sorted."
:::

:::think
prompt: |
  Rainwater between bars, `[0,1,0,2,1,0,1,3,2,1,2,1]`. You could solve it with two pointers. Now with a stack: which bars wait, for what, and which water can be calculated when a higher one comes?
answer: |
  In the stack wait bars that have **no higher one on their right yet**. So falling heights, a slope leading down.

  If a higher one comes, a **basin** is closed. The one taken off is the bottom. The left wall is what now lies at the top, the right one is the new bar.

  ```python
  def trap(h):
      stack, water = [], 0
      for i, x in enumerate(h):
          while stack and h[stack[-1]] < x:
              bottom = h[stack.pop()]
              if not stack:
                  break                     # no left wall, everything runs off
              l = stack[-1]
              water += (min(h[l], x) - bottom) * (i - l - 1)
          stack.append(i)
      return water
  ```

  For the example: **6**.

  The interesting thing: the water is calculated here in **horizontal layers**, one basin after the other. With two pointers it's **vertical**, bar by bar. Both add up to the same.

  In an interview I'd take two pointers (O(1) memory). The stack version shows, however, that you've understood the principle: *who's waiting for what?*
:::
