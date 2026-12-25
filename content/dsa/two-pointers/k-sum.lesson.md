---
title: Hold one, search for two
level: intermediate
minutes: 11
summary: "Six friends settle up after a holiday. Which three are quits among themselves? You hold on to one and search for the other two with pointers. The hard part isn't the searching but not finding the same three twice."
outcomes:
  - Reduce three to two
  - Skip duplicates in the right places
  - Stop early, and give the reason for it
  - Extend the method to k numbers
key_points:
  - Sort, hold on to one, and search for the rest with two pointers. O(n²) for three.
  - Skip duplicates in both places, at the one held and after a hit.
  - If the smallest one is already above zero, stop.
  - Each further number costs one more loop, so a factor of n.
references:
  - {kind: article, title: "3SUM", url: "https://en.wikipedia.org/wiki/3SUM", source: Wikipedia, minutes: 6, why: "Why n² is presumably almost the best possible."}
  - {kind: course, title: "Two Pointers", url: "https://usaco.guide/silver/two-pointers", source: USACO Guide, minutes: 25, why: "Also contains 3SUM as a worked example."}
  - {kind: docs, title: "Python: itertools", url: "https://docs.python.org/3/library/itertools.html", source: Python, minutes: 5, why: "`combinations(a, 3)` is the simplest solution, and ideal for checking your fast one."}
interview:
  - q: How do you avoid duplicate triples in 3Sum?
    level: intermediate
    a: "By sorting, equal values lie next to each other. When choosing the first number I skip it if it's equal to the one before. After a hit, I move the left pointer on for as long as the value stays the same. The comparison has to go backwards, with the previous one, not forwards. Otherwise minus one, minus one, two would be lost. A set of tuples works too, but needs memory and shows that I haven't seen the structure."
  - q: And 4Sum, or k numbers?
    level: advanced
    a: "Recursively. For k greater than two, I hold on to one and solve k minus one for the rest, and the end is two pointers. That's O of n to the k minus 1. For four numbers from four separate arrays, where I only count, it can be done in n squared: put all the sums of the first two in a map, and look up the negative for the other two."
---
Six friends after a holiday. Plus means they get money back, minus means they owe some: `−1, 0, 1, 2, −1, −4`.

**Which three are quits among themselves?** So they add up to zero.

Trying all triples is O(n³). But you can already do "find two with sum X". So: **hold on to one, and search for two others for them.** Someone owes 1? Then find two who together get 1.

## Sort first

:::slides
title: "Three that make 0"
frames:
  - {title: "Sorted", step: 1, text: "Now two pointers work. And equal values lie next to each other, which will soon be important."}
  - {title: "Hold on to −4", step: 2, text: "The other two would have to make 4. −1 + 2 = 1, too little. The left one moves on …"}
  - {title: "… and it's no use", step: 5, text: "Even 1 + 2 isn't enough. There's nothing for −4."}
  - {title: "Hold on to −1", step: 6, text: "The others must make 1. **−1 + 2 = 1. Hit!** Move both on, there may be more."}
  - {title: "Another hit", step: 7, text: "**0 + 1 = 1.** So −1, 0, 1 too."}
  - {title: "−1 again: skip", step: 8, text: "Would find exactly the same triples again. **So on.**"}
:::

```python
def three_sum(a):
    a.sort()
    out = []
    for i in range(len(a) - 2):
        if a[i] > 0:
            break                              # all the rest are positive too
        if i > 0 and a[i] == a[i - 1]:
            continue                           # had this one
        l, r = i + 1, len(a) - 1
        while l < r:
            s = a[i] + a[l] + a[r]
            if s < 0:
                l += 1
            elif s > 0:
                r -= 1
            else:
                out.append([a[i], a[l], a[r]])
                l += 1
                r -= 1
                while l < r and a[l] == a[l - 1]:
                    l += 1                     # the same again?
    return out
```

n times one pass: **O(n²)**. Sorting is hardly noticeable beside it.

## Where duplicates come from

This is where most people fail. There are exactly **two** places:

1. **The one held on to.** If there are two −1, the second finds everything the first has already found.
2. **After a hit.** If `l` moves to the same value again, the same triple comes out.

:::quiz
questions:
  - q: "You write `if a[i] == a[i + 1]: continue` (compare forwards). What goes missing?"
    options: ["Nothing", "Triples like [−1, −1, 2], which contain the same value twice", "The first triple", "All with zero"]
    answer: 2
    why: "At the first −1, it sees the second one coming and skips. But precisely the first needs the second as a partner. Compare **backwards**: only skip if this value has already been the one held."
  - q: "Why may you `break` when a[i] > 0?"
    options: ["You may not", "Because of the duplicates", "Only with small arrays", "Everything after it is at least as large. Three positives never make zero"]
    answer: 4
    why: "And that only works because the target is 0. With a different target you'd have to check `a[i] + a[i+1] + a[i+2] > target`."
:::

:::note
kind: tip
title: Check with the slow solution
text: "`set(tuple(sorted(c)) for c in combinations(a, 3) if sum(c) == 0)` is one line and surely correct. Let it compete against your fast version on a thousand small random lists. This finds duplicate errors in seconds."
:::

## Relatives

:::compare
title: The same frame
tabs:
  - label: Closest to
    text: |
      "Three whose sum is **as close as possible** to 10."

      The same movement, only remember the best one so far. No skipping needed, because one answer is enough.
  - label: Count
    text: |
      "How many triples have a sum **below** 10?"

      If `a[i] + a[l] + a[r] < 10`, it's also true for everything between l and r. So count `r − l` at once, and l moves on.
  - label: Triangle
    text: |
      "How many triples can form a triangle?"

      Hold on to the **largest** side, and look for two that together are longer. With a hit, again count all in between.
  - label: Four and more
    text: |
      One more loop around it: O(n³) for four. In general: hold on to one, solve k − 1, until two are left.
:::

:::order
prompt: "General solution for k numbers with a target sum."
items:
  - "Sort once"
  - "If k is 2, two pointers"
  - "Otherwise hold on to each element in turn, skipping equal ones"
  - "Solve the same for k − 1, the rest behind it and the remaining target"
  - "Put the one held in front of each result"
why: "Recursion as in the cinema: the smaller task is the same, only with one fewer."
:::

:::sort
prompt: "Hash map or two pointers?"
buckets: [Two pointers, Hash map]
items:
  - {text: "All different triples with sum 0", into: Two pointers, why: "Avoiding duplicates is easy when it's sorted, and hard with a map."}
  - {text: "Two numbers, return the original places", into: Hash map, why: "Sorting would lose the places."}
  - {text: "Four separate arrays, one number from each, only count", into: Hash map, why: "All sums of A + B in a map, then for each C + D look up the negative. O(n²) instead of O(n³)."}
:::

:::video
youtube_id: jzZsG8n2R9A
title: "3Sum - Leetcode 15 - Python"
channel: NeetCode
minutes: 12
why: "Pays particular attention to both places where duplicates are created."
:::

:::think
prompt: |
  "Four numbers with sum 0" from **one** array with n = 4,000, only the question: is there one? O(n³) would be 6.4 × 10¹⁰, too slow. How do you do it in O(n²), and what do you have to watch out for?
answer: |
  Divide into **two pairs**: a + b = −(c + d). There are n²/2 = 8 million pairs. Remember all the pair sums, and for each, ask for the negative.

  **What to watch for:** the four must be four **different** places. The pair (3, 7) and the pair (3, 9) share place 3.

  An elegant trick: go through `c` from left to right, and only have pairs in the set that lie **entirely before** c.

  ```python
  def four_sum_exists(a):
      sums = set()
      for c in range(len(a)):
          for d in range(c + 1, len(a)):
              if -(a[c] + a[d]) in sums:
                  return True
          for b in range(c):            # only now the pairs that end at c
              sums.add(a[b] + a[c])
      return False
  ```

  When looking up, there are only pairs with both places < c < d. So all different, without any checking.

  Price: up to 8 million sums in memory, in Python several hundred megabytes. From "O(n³) time, no memory" to "O(n²) time, O(n²) memory". Again a trade.

  The idea *halve the work and meet in the middle* is called **meet in the middle** and helps with other things too, for example with subsets of 40 elements.
:::
