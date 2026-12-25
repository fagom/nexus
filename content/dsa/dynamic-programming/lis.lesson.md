---
title: The longest climb
level: advanced
minutes: 11
summary: "From a sequence of numbers, cross out as few as possible so that the rest rises. First with a table in n², then with a clever pile of cards in n log n."
outcomes:
  - Solve the task with a simple table
  - Explain the faster method, and what's in its list
  - Reconstruct the sequence itself
  - Recognise the pattern in nested envelopes and the like
key_points:
  - best[i] is the longest one that ends exactly at i.
  - tails[k] is the smallest end of a climb of length k + 1.
  - A smaller end is always better, because more fits behind it.
  - tails is not the sequence. Its length is right, its content isn't necessarily.
references:
  - {kind: article, title: "Longest increasing subsequence", url: "https://cp-algorithms.com/dynamic_programming/longest_increasing_subsequence.html", source: CP-Algorithms, minutes: 15, why: "Both methods with proof, reconstruction and relatives."}
  - {kind: article, title: "Patience sorting", url: "https://en.wikipedia.org/wiki/Patience_sorting", source: Wikipedia, minutes: 8, why: "The card game behind the fast method."}
  - {kind: course, title: "Longest Increasing Subsequence", url: "https://usaco.guide/gold/lis", source: USACO Guide, minutes: 25, why: "Exercises in which you have to recognise the pattern first."}
interview:
  - q: How does the n log n method work?
    level: advanced
    a: "I keep an array tails. In tails of k is the smallest possible last number of a rising sequence of length k plus 1. It's sorted, because a longer sequence can't have a smaller smallest end. For each number I use binary search to find the first tail that's greater than or equal to it, and replace it. If there isn't one, I append. The length of tails is the answer. The content isn't a valid subsequence in general, for that I have to store predecessors."
  - q: Russian doll envelopes. Where's the trick?
    level: advanced
    a: "Sort by width ascending, and with equal width by height descending. Then the longest increasing subsequence over the heights. The descending order is the trick. Without it, two envelopes of equal width could be put inside each other, because their heights rise. Descending, at most one of them can be in the sequence."
---
In a library in Bengaluru you walk along a shelf, and note the heights of the books: `10, 9, 2, 5, 3, 7, 101, 18`. You want to pull some out so that they **rise** from left to right, as many as possible, without changing the order.

`2, 3, 7, 101`, for example. Or `2, 5, 7, 18`. **Four.**

## The simple way

As a sentence: *best[i] is the longest climb that **ends exactly at i**.*

Which one could have been before it? Any smaller one further to the left. Take the best, plus 1.

```python
def lis_slow(a):
    best = [1] * len(a)
    for i in range(len(a)):
        for j in range(i):
            if a[j] < a[i]:
                best[i] = max(best[i], best[j] + 1)
    return max(best, default=0)
```

O(n²). With 5,000 numbers no problem, with 500,000 it is.

:::note
kind: tip
title: "\"Ends at i\" or \"up to i\"?"
text: "\"The longest up to i\" doesn't help here: you wouldn't know which number it ends with, and so not whether the next one fits. That's why the answer at the end isn't `best[-1]` but the **largest** value."
:::

## The clever way

Ask differently. Suppose there are two climbs of length 2: one ends with 5, one with 3. Which would you rather have? **The one with 3**, because more fits behind it.

So for each length, remember only one number: **the smallest possible end.**

:::slides
title: "tails: the smallest end per length"
frames:
  - {title: "10", step: 2, text: "Length 1 ends with 10."}
  - {title: "9 replaces 10", step: 3, text: "Length 1 can end with 9 too. Better."}
  - {title: "2 replaces 9", step: 4, text: "Better still."}
  - {title: "5 is larger than all: append", step: 5, text: "Length 2 ends with 5."}
  - {title: "3 replaces 5", step: 6, text: "2, 3 ends smaller than 2, 5."}
  - {title: "7: append", step: 7, text: "Length 3."}
  - {title: "101: append", step: 8, text: "Length 4."}
  - {title: "18 replaces 101", step: 9, text: "Still length 4, but with a better chance."}
  - {title: "Answer: 4", step: 10, text: "The length of the list."}
:::

`tails` is **always sorted** (a longer climb can't have a smaller smallest end). So binary search finds the place:

```python
from bisect import bisect_left

def lis(a):
    tails = []
    for x in a:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)              # longer than all so far
        else:
            tails[i] = x                 # the same length, smaller end
    return len(tails)
```

O(n log n), eight lines.

:::quiz
questions:
  - q: "At the end, tails is [2, 3, 7, 18]. For the input [2, 5, 1], what's in it?"
    options: ["[2, 5]", "[1, 2, 5]", "[1, 5]. That isn't a subsequence at all, since the 1 comes after the 5", "[2, 1]"]
    answer: 3
    why: "tails says: length 1 can end with 1, length 2 can end with 5. These are two *different* climbs. Only the length is right."
  - q: "Equal numbers should be allowed (not falling instead of rising). What do you change?"
    options: ["Nothing", "Sort first", "Go backwards", "bisect_right instead of bisect_left"]
    answer: 4
    why: "With left, an equal one replaces the existing. With right, it's put behind it, so it extends."
:::

## A card game

You can play it. Deal cards one after another onto piles: each card goes on the **leftmost** pile whose top card is at least as large. If there's none, start a new one on the right.

The number of piles is the length of the longest climb. The top cards are `tails`.

## The sequence itself

Remember for every number who was before it: whoever was at the top of the pile to its left **at this moment**.

```python
def lis_items(a):
    tails, at, prev = [], [], [-1] * len(a)        # at: the place belonging to each tail
    for i, x in enumerate(a):
        k = bisect_left(tails, x)
        if k == len(tails):
            tails.append(x); at.append(i)
        else:
            tails[k] = x; at[k] = i
        prev[i] = at[k - 1] if k else -1
    out, i = [], at[-1] if at else -1
    while i >= 0:
        out.append(a[i])
        i = prev[i]
    return out[::-1]
```

## Recognising disguises

:::order
prompt: "Envelopes with width and height. How many fit inside each other at most?"
items:
  - "Sort by width, ascending"
  - "With equal width, by height **descending**"
  - "Forget the width"
  - "Longest climb over the heights"
why: "After sorting, the width is right by itself. The descending second criterion prevents two of the same width from ending up inside each other: their heights then fall, so at most one is in the climb."
:::

:::sort
prompt: Is there a climb hidden in it?
buckets: ["Yes", "No"]
items:
  - {text: "How many books must I at least move so that the shelf is sorted?", into: "Yes", why: "Whoever's in the longest climb may stay. n minus its length."}
  - {text: "Largest sum of a connected range", into: "No", why: "Connected, and a sum. That's Kadane."}
  - {text: "Bridges over a river, none may cross", into: "Yes", why: "Sort by one bank, the climb over the other."}
  - {text: "Longest connected rising stretch", into: "No", why: "Without gaps, a simple counter is enough: O(n)."}
:::

:::compare
title: Not to be confused
tabs:
  - label: Longest climb
    text: |
      Gaps allowed, it's about **length**. O(n log n).
  - label: Kadane
    text: |
      Connected, it's about the **sum**. At each number: start anew, or go on?

      ```python
      def max_subarray(a):
          best = cur = a[0]
          for x in a[1:]:
              cur = max(x, cur + x)
              best = max(best, cur)
          return best
      ```
      O(n). Also "ends exactly at i".
  - label: Common subsequence
    text: |
      Two sequences. O(n · m). If one has no duplicates, it can be turned into a longest climb: replace every element by its place in the other one.
:::

:::video
youtube_id: cjWnW0hdF1Y
title: "Longest Increasing Subsequence - Dynamic Programming - Leetcode 300"
channel: NeetCode
minutes: 18
why: "The simple way in peace. With that, you'll appreciate the fast one more."
:::

:::think
prompt: |
  A web framework shows a list and gets a new order: before `[A, B, C, D, E]`, now `[D, A, B, C, E]`. Moving an element on the page is expensive. Which are the fewest to move? What does this have to do with the longest climb?
answer: |
  Write down for the new order the **old places**: D=3, A=0, B=1, C=2, E=4 → `[3, 0, 1, 2, 4]`.

  Whoever's in a rising subsequence is already in the right order **among themselves**, and may stay where they are. The rest gets moved between them. So as many as possible should stay: the **longest climb**, `0, 1, 2, 4` = A, B, C, E.

  Moved: 5 − 4 = **1**, only D. 

  A naive comparison place by place would find: place 0 was A, is now D, place 1 was B, is now A … and touch four or five elements.

  This isn't an invented example. **Vue** does exactly this when updating lists with keys, with the n log n method. React uses something simpler, which in this case would move A, B and C rather than D: right, but more work.

  And from this follows why frameworks want a **key** for list entries: without it, nobody knows that the D from before is the same as the D now, and there aren't any old places to compare.
:::
