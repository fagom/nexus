---
title: Never calculate the same thing twice
level: intermediate
minutes: 13
summary: "A thief, five houses, never two next to each other. From trying everything out to three variables, in four steps that work for every task of this kind."
outcomes:
  - Recognise when dynamic programming is possible
  - Name state, transition, start and order before writing code
  - Go from recursion to a table and to two variables
  - Reconstruct the choice, not only the number
key_points:
  - "Dynamic programming is recursion that remembers its results."
  - "First say one sentence, best[i] is …"
  - Look at the last decision. What can it have been?
  - Start with recursion and remembering. The table's optional.
  - Keep only what the transition still needs.
references:
  - {kind: paper, title: "Algorithms, chapter 3: Dynamic Programming", url: "https://jeffe.cs.illinois.edu/teaching/algorithms/book/03-dynprog.pdf", source: Jeff Erickson, minutes: 70, why: "\"Dynamic programming is not about filling in tables. It's about smart recursion!\" The best text on the subject."}
  - {kind: course, title: "Introduction to DP", url: "https://usaco.guide/gold/intro-dp", source: USACO Guide, minutes: 30, why: "First exercises with solutions."}
  - {kind: article, title: "Introduction to Dynamic Programming", url: "https://cp-algorithms.com/dynamic_programming/intro-to-dp.html", source: CP-Algorithms, minutes: 10, why: "Compares remembering and tables with short examples."}
interview:
  - q: How do you approach a DP task?
    level: intermediate
    a: "I first write the recursion that tries out everything. For that I ask what the last decision was. Then I look at which parameters really change, that's the state. If the same states come up several times, I remember them. After that I can name the costs, number of states times work per state. If I have time, I turn it round into a table and see how many previous values I need. I say the meaning of the state aloud in one sentence, because most mistakes come from an unclear one."
  - q: Top-down or bottom-up?
    level: intermediate
    a: "Top-down with remembering is closer to the recursion and calculates only the states that are really needed. But it needs a stack and can go too deep. Bottom-up is a loop, usually faster, and I can save memory by keeping only the last rows. In an interview I start top-down because it's quicker to get right, and turn it round if asked."
---
A street in Jaipur with five houses. In each there's some money: `2, 7, 9, 3, 1`. A thief wants as much as possible. But if they rob **two neighbouring** houses, the alarm goes off.

Take the largest? 9, then 2 and 1 → 12. Here that works. But with `3, 4, 3`, the largest is a trap: 4, whereas 3 + 3 = 6.

Try everything out? For n houses, that's about 1.6ⁿ possibilities. With 100 houses hopeless.

## The last decision

Don't look at the whole street. Look at the **last house**. There are only two options:

- **Leave it.** Then I have as much as the best for the houses before it.
- **Rob it.** Then the neighbour is taboo: its money + the best for the houses up to the one before the neighbour.

Take the better one. As a sentence:

> best[i] is the most that's possible in the houses 0 to i.
> best[i] = max( best[i−1], money[i] + best[i−2] )

:::slides
title: Filling the table
frames:
  - {title: "House 0", step: 2, text: "Only 2 possible."}
  - {title: "House 1", step: 3, text: "Leave: 2. Rob: 7. So 7."}
  - {title: "House 2", step: 4, text: "Leave: 7. Rob: 9 + 2 = 11."}
  - {title: "House 3", step: 5, text: "Leave: 11. Rob: 3 + 7 = 10. **So leave it.**"}
  - {title: "House 4", step: 6, text: "Leave: 11. Rob: 1 + 11 = 12."}
:::

## Four things before you write

:::order
prompt: "Say these before the first line of code."
items:
  - "State: what does best[i] mean, in one sentence?"
  - "Transition: how does it come from smaller ones?"
  - "Start: what's known without calculating?"
  - "Order: which have to be finished before?"
  - "Answer: where does it stand at the end?"
why: "If the first sentence is unclear (\"best somehow at i\"), everything after it goes wrong. *Up to* i or *with* i? That's a big difference."
:::

## The same thing, three times

:::compare
title: From recursion to two variables
tabs:
  - label: 1. Recursion
    text: |
      ```python
      def rob1(a):
          def best(i):
              if i < 0:
                  return 0
              return max(best(i - 1), a[i] + best(i - 2))
          return best(len(a) - 1)
      ```
      Right, but exponential. `best(3)` is calculated again and again.
  - label: 2. Remember
    text: |
      ```python
      from functools import cache

      def rob2(a):
          @cache
          def best(i):
              if i < 0:
                  return 0
              return max(best(i - 1), a[i] + best(i - 2))
          return best(len(a) - 1)
      ```
      **One line more**, and it's O(n). This already is dynamic programming.
  - label: 3. Table
    text: |
      ```python
      def rob3(a):
          best = [0] * (len(a) + 2)
          for i, x in enumerate(a):
              best[i + 2] = max(best[i + 1], x + best[i])
          return best[-1]
      ```
      From small to large, no recursion. Two zeros at the front save the special cases.
  - label: 4. Two variables
    text: |
      ```python
      def rob4(a):
          prev, cur = 0, 0
          for x in a:
              prev, cur = cur, max(cur, x + prev)
          return cur
      ```
      The transition only looks back two places. So forget the rest. O(1) memory.
:::

Stop at version 2 if you're satisfied. Nobody **has to** have a table.

:::quiz
questions:
  - q: "When is remembering of any use at all?"
    options: ["When the same subproblems occur several times", "With every recursion", "Only with numbers", "When the recursion is deep"]
    answer: 1
    why: "Merge sort doesn't profit: each half occurs only once. With Fibonacci or the houses, the paths meet again and again."
  - q: "How do you work out the costs?"
    options: ["Guess", "Number of different states × work per state", "Always n²", "Depth of the recursion"]
    answer: 2
    why: "Here n states × O(1). With coins (next lesson): amount × number of coins."
:::

## Two conditions

It works when **both** are true:

1. **The same questions come again.** (Otherwise remembering is no use.)
2. **The best overall consists of the best parts.** (Otherwise the remembered part is worthless.)

The second isn't always true. *Longest* route without visiting a place twice: the longest way from A to C might use a place that you'd need for the longest way from C to B. The parts disturb each other.

:::note
kind: insight
title: Everything that influences the future belongs in the state
text: "If the thief may rob at most **three** houses, `best[i]` isn't enough. How many are left also changes what's still possible. So `best[i][k]`. When stuck, ask: \"what do I need to know about the past to be able to carry on?\""
:::

## And which houses?

Often you don't only want the number. You could store the list in each cell, but that costs a lot. Better: **walk back.**

:::slides
title: "Read back the choice"
frames:
  - title: "House 4: 12 ≠ 11"
    text: "best[4] isn't equal to best[3]. So it was robbed. On to house 2."
    viz:
      - {type: array, title: "money", values: [2, 7, 9, 3, 1], tones: {4: found}}
      - {type: array, title: "best", values: [2, 7, 11, 11, 12], pointers: {i: 4}}
  - title: "House 2: 11 ≠ 7"
    text: "Robbed. On to house 0."
    viz:
      - {type: array, title: "money", values: [2, 7, 9, 3, 1], tones: {4: found, 2: found}}
      - {type: array, title: "best", values: [2, 7, 11, 11, 12], pointers: {i: 2}}
  - title: "House 0"
    text: "Robbed. 2 + 9 + 1 = 12 ✓. But for this you need the **whole** table, not only two variables."
    viz:
      - {type: array, title: "money", values: [2, 7, 9, 3, 1], tones: {4: found, 2: found, 0: found}}
      - {type: array, title: "best", values: [2, 7, 11, 11, 12], pointers: {i: 0}}
:::

:::sort
prompt: Dynamic programming?
buckets: ["Yes", "No"]
items:
  - {text: "How many ways are there to climb n stairs with steps of 1 or 2?", into: "Yes", why: "The last step was 1 or 2. ways[i] = ways[i−1] + ways[i−2]."}
  - {text: "List all the ways", into: "No", why: "The list itself is exponentially long. Backtracking."}
  - {text: "How many ways to read '226' as letters (1=A … 26=Z)?", into: "Yes", why: "The last letter was one or two digits."}
  - {text: "Largest number in the array", into: "No", why: "One pass. Strictly speaking you could call it DP, but it helps nobody."}
:::

:::video
youtube_id: aPQY__2H3tE
title: "5 Simple Steps for Solving Dynamic Programming Problems"
channel: Reducible
minutes: 21
why: "Two examples, beautifully animated, with the same train of thought: find the last step, then the transition."
:::

:::think
prompt: |
  Now the houses stand in a **circle**: the first and last are neighbours. Your solution would rob both. How do you solve it without a new table?
answer: |
  Both together aren't allowed. So at least one isn't robbed. Two cases, and in each the circle is open:

  - without the **last**: houses 0 … n−2
  - without the **first**: houses 1 … n−1

  ```python
  def rob_circle(a):
      if len(a) == 1:
          return a[0]
      return max(rob4(a[:-1]), rob4(a[1:]))
  ```

  Is the case "neither of the two" missing? No, it's contained in both, because in both the remaining edge house *may* be robbed but doesn't have to be.

  The special case with one house is important: `a[:-1]` would be empty, and the answer 0.

  A useful pattern: a **circle** becomes one or two **lines**, when you decide about one place. You then use what you already have, instead of making the transition more complicated.
:::
