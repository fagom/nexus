---
title: Everything in it that you need
level: advanced
minutes: 12
summary: "The shortest piece of a row of chocolates that contains A, B and C. A single number says whether something's still missing, and with it one of the most feared interview tasks becomes manageable."
outcomes:
  - Find the shortest window that covers a set of requirements
  - Check in O(1) whether everything's there
  - Count ranges with exactly k by subtracting twice "at most"
key_points:
  - "One counter for what's still needed, and one number: how many are missing."
  - A negative need means surplus. You may give that away.
  - Extend until nothing's missing. Shrink as long as nothing's missing.
  - Exactly k = at most k minus at most k − 1.
references:
  - {kind: course, title: "Sliding Window", url: "https://usaco.guide/gold/sliding-window", source: USACO Guide, minutes: 25, why: "Exercises in which the window keeps more state."}
  - {kind: docs, title: "Python: collections.Counter", url: "https://docs.python.org/3/library/collections.html", source: Python, minutes: 8, why: "Unknown keys return 0. Negative counts are allowed, and that's exactly what we use."}
  - {kind: course, title: "Two Pointers", url: "https://usaco.guide/silver/two-pointers", source: USACO Guide, minutes: 25, why: "If you'd like to practise the simple window again first."}
interview:
  - q: Minimum window substring. How do you check in O(1) whether the window is valid?
    level: advanced
    a: "I keep a counter need, which starts with the letters of t, and one number missing with the length of t. For every letter taken in, if need is greater than zero, missing goes down by one. Then need goes down in any case, below zero as well. Negative means surplus. The window is valid if missing is zero. When taking out, need goes up, and if it becomes greater than zero, missing goes up by one. So each step is constant."
  - q: Count subarrays with exactly k different values.
    level: advanced
    a: "Directly with one window it's hard, because for one right end there are several valid left ends. At most k is easy, there each right end contributes r minus l plus 1. And exactly k is at most k minus at most k minus one. So I write one function and call it twice. Still O(n)."
---
A chocolatier in Bengaluru has a long row of chocolates: `A D O B E C O D E B A N C`. A customer wants a **connected** piece that contains at least one A, one B and one C. As **short** as possible.

It's a "shortest that's enough" window. You know the template:

> Extend on the right until it's enough. Then shrink from the left while it's still enough.

What's new is only the question: **how do you know quickly whether it's enough?**

## One number says it all

You could compare three counters each time. Better: keep a list of what's still needed, and **one number** for how many are missing altogether.

:::slides
title: "The shortest piece with A, B, C"
frames:
  - {title: "A taken", step: 2, text: "Two still missing."}
  - {title: "B taken", step: 3, text: "One still missing. D and O were taken too, nobody asked for them."}
  - {title: "ADOBEC: complete", step: 4, text: "missing = 0, length 6. Now shrink: without the A, one is missing again."}
  - {title: "CODEBA", step: 5, text: "Complete again. The surplus at the front can go."}
  - {title: "BANC", step: 6, text: "Only 4."}
  - {title: "Finished", step: 7, text: "The shortest is **BANC**."}
:::

```python
from collections import Counter

def min_window(s, t):
    need, missing = Counter(t), len(t)
    l, best = 0, (float("inf"), 0, 0)
    for r, ch in enumerate(s):
        if need[ch] > 0:
            missing -= 1               # this one was needed
        need[ch] -= 1                  # may go below zero
        while missing == 0:
            best = min(best, (r - l + 1, l, r + 1))
            need[s[l]] += 1
            if need[s[l]] > 0:
                missing += 1           # that was one too many
            l += 1
    return s[best[1]:best[2]]
```

## What negative numbers mean

This is the clever part. `need` says for each letter:

| need[x] | meaning |
|---|---|
| 2 | two are still missing |
| 0 | exactly right |
| −3 | three too many, may be given away |

For letters nobody asked for, it starts at 0 and immediately goes negative. So they're automatically surplus. **No special case.**

:::quiz
questions:
  - q: "t = 'AAB'. The window contains one A and one B. What's missing?"
    options: ["0", "2", "1, one A is still needed", "3"]
    answer: 3
    why: "missing starts at 3, not at 2 (the number of different letters). Duplicates count."
  - q: "Taking out raises need['D'] from −1 to 0. Does missing go up?"
    options: ["Yes", "No, only when it goes above 0. One surplus D less doesn't hurt", "Only if D is in t", "missing goes down"]
    answer: 2
    why: "0 means 'exactly right'. Only at 1 is something missing."
:::

:::note
kind: warning
title: Don't copy strings in the loop
text: "If you write `best = s[l:r+1]` each time, you copy up to n characters, and O(n) becomes O(n²). Remember only the places, and cut once at the end."
:::

## Fixed or variable?

With counters there are two sorts of task, and people like to mix them up:

:::compare
title: What's the question?
tabs:
  - label: Anagram
    text: |
      "Contains **exactly** these letters, in any order."

      The length is known: `len(t)`. So a **fixed** window. Same counters, but shrinking is always by exactly one.
  - label: Covering
    text: |
      "Contains **at least** these letters."

      Anything may be in between. The length is open, so **variable**, and the shortest is wanted.
  - label: At most
    text: |
      "At most k different."

      Also variable, but the **longest** is wanted. Shrink when it's too much.
:::

## Exactly k

"How many ranges contain **exactly** 2 different numbers?" In `[1, 2, 1, 2, 3]`.

One window isn't enough: for the right end at the second 2, the left end can be in three places. Which one do you take?

The trick is so simple that it feels like cheating:

> exactly 2 = (at most 2) − (at most 1)

```python
def at_most(a, k):
    count, l, total = Counter(), 0, 0
    for r, x in enumerate(a):
        count[x] += 1
        while len(count) > k:
            count[a[l]] -= 1
            if count[a[l]] == 0:
                del count[a[l]]
            l += 1
        total += r - l + 1             # all the windows that end at r
    return total

def exactly(a, k):
    return at_most(a, k) - at_most(a, k - 1)
```

:::slides
title: "Exactly 2 in [1, 2, 1, 2, 3]"
frames:
  - title: "At most 2"
    text: "Per right end 1, 2, 3, 4 and then 2 (for the 3, only [2, 3] and [3]). Total **12**."
    viz:
      - {type: array, values: [1, 2, 1, 2, 3], window: [0, 3]}
      - {type: array, title: "windows ending here", values: [1, 2, 3, 4, 2]}
  - title: "At most 1"
    text: "Every neighbour is different, so only the single ones. Total **5**."
    viz:
      - {type: array, values: [1, 2, 1, 2, 3], window: [3, 3]}
      - {type: array, title: "windows ending here", values: [1, 1, 1, 1, 1]}
  - title: "12 − 5 = 7"
    text: "Seven ranges with exactly two different numbers."
    viz:
      - {type: map, title: "result", entries: [["at most 2", 12], ["at most 1", 5], ["exactly 2", 7]], tones: {"exactly 2": found}}
:::

:::order
prompt: "Before writing a window with counters, clarify in this order:"
items:
  - "Is the length fixed or variable?"
  - "When is a window valid, in one sentence?"
  - "Which number tells me that in O(1)?"
  - "How does it change when one comes in, and when one goes out?"
  - "Longest or shortest, so where do I measure?"
why: "Say these five answers aloud. After that, the code is only writing down. Most mistakes come from starting with the last question."
:::

:::sort
prompt: Which form?
buckets: [Fixed, Variable shortest, Variable longest]
items:
  - {text: "All places with an anagram of 'abc'", into: Fixed, why: "Always length 3."}
  - {text: "Shortest text passage with all search terms", into: Variable shortest, why: "That's how a search engine finds a good snippet."}
  - {text: "Longest range with at most k zeros", into: Variable longest, why: "The number of zeros is the state."}
:::

:::video
youtube_id: jSto0O4AJbM
title: "Minimum Window Substring - Airbnb Interview Question - Leetcode 76"
channel: NeetCode
minutes: 25
why: "Uses two counters, have and need. Compare it with our single one, they're the same idea."
:::

:::think
prompt: |
  A search engine shows a short snippet for each hit: the shortest passage of the document that contains **all the search words**. The document has 50,000 words, the search 3. You have an index which gives you, for each search word, the sorted list of its places. How do you avoid looking at all 50,000 words?
answer: |
  Only the places of the search words count. The rest is irrelevant for the window.

  1. Merge the three sorted lists of places into **one**: (place, word). With a heap or simply sorted. If the words occur 40 times altogether, that's 40 entries instead of 50,000.
  2. Slide the same window over these 40 entries. The length is now `place[r] − place[l] + 1`, not the number of entries.

  Another way is without a window: put one pointer on each list. The current range goes from the **smallest** to the **largest** of the three places. To make it shorter, you have to move the smallest one on (the others would only make it longer). With a heap you always know the smallest. That's k-way merging, and gives the same result.

  In real life there's more: the snippet should start at the beginning of a sentence, and nearby words in the right order are better. So people often calculate a score instead of only the length. But finding candidates works just like this.
:::
