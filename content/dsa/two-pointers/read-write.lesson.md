---
title: One reads, one writes
level: beginner
minutes: 9
summary: "A shelf with duplicates, and you may only use this one shelf. The right hand looks at every book, the left puts down the ones that stay. A pattern for everything that should happen in place."
outcomes:
  - Compact an array in place in one pass
  - Say what holds before the write pointer at every moment
  - Decide when to swap and when to overwrite
key_points:
  - The reader looks at every element, the writer marks the end of the finished part.
  - "Always true: everything before the writer is finished."
  - The writer is never ahead of the reader. So nothing is lost that's still needed.
  - If the order doesn't matter, fill from the end. That saves writes.
references:
  - {kind: article, title: "Dutch national flag problem", url: "https://en.wikipedia.org/wiki/Dutch_national_flag_problem", source: Wikipedia, minutes: 5, why: "The same idea with three areas, with a careful justification."}
  - {kind: article, title: "Quicksort", url: "https://algs4.cs.princeton.edu/23quicksort/", source: "Sedgewick, Wayne", minutes: 20, why: "Where you meet partitioning in place in real life."}
  - {kind: article, title: "Time complexity of array/list operations", url: "https://yourbasic.org/algorithms/time-complexity-arrays/", source: YourBasic, minutes: 6, why: "Reminds you what deleting one by one would cost."}
interview:
  - q: Remove duplicates from a sorted array in place. Explain it with the invariant.
    level: beginner
    a: "I keep a write position w. What always holds is that the first w cells contain exactly the different values that I've seen so far, in order. For each new element I compare it with the last one written, at w minus 1. If it's different, I write it to w and move w on. At the end, w is the new length, and what's behind it doesn't matter. One pass, no extra memory."
  - q: Move zeroes to the end, with as few writes as possible.
    level: intermediate
    a: "If the order of the others has to stay, read and write, and swap instead of overwriting, but only if both positions differ. If the order may change, I go from both ends, look for a zero on the left and a non-zero on the right, and swap those. Then there are only as many swaps as there are zeros in the front part."
---
A shelf with eight books, sorted by volume number: `1 1 2 2 2 3 4 4`. The duplicates have to go. And there's **only this one shelf**.

The librarian works with two hands. The right one touches every book in turn and **reads**. The left one stands where the next book that stays will go, and **writes**.

:::slides
title: Removing duplicates
frames:
  - {title: "1 again", step: 2, text: "Already have it. The right hand moves on, the left stays."}
  - {title: "2 is new", step: 3, text: "Put it where the left hand is, over the second 1. Nobody needs that any more."}
  - {title: "2 again", step: 4, text: "Skip. The gap between the hands grows."}
  - {title: "3 is new", step: 6, text: "To the left hand. One step on."}
  - {title: "4 is new", step: 7, text: "Likewise."}
  - {title: "Finished", step: 9, text: "The first four are the answer. **What's behind it doesn't matter.**"}
:::

```python
def dedupe(a):
    w = 0
    for x in a:                       # the reader
        if w == 0 or x != a[w - 1]:   # new?
            a[w] = x                  # the writer
            w += 1
    return w                          # the new length
```

## The sentence that's always true

You could now memorise the code. Better, memorise **one sentence**:

> Everything before `w` is finished.

That's called an **invariant**. It's true at the beginning (there's nothing before 0). Every round keeps it true. So it's true at the end. When you write such a function, formulate this sentence first. Then the lines write themselves.

And why isn't something important ever overwritten? Because the writer moves **at most** as fast as the reader. It only ever writes to places that have already been read.

:::quiz
questions:
  - q: "At the end the array is [1, 2, 3, 4, 2, 3, 4, 4] and w = 4. Is that wrong?"
    options: ["Yes, the rest should be empty", "Yes, it's no longer sorted", "Only in Python", "No, only the first w count. The rest are leftovers"]
    answer: 4
    why: "In many languages an array can't be shortened, so you return the length. In Python you can still write `del a[w:]`."
  - q: "Why is the comparison with `a[w - 1]` and not with the element before it in the reading?"
    options: ["It's faster", "Doesn't matter here, but a[w − 1] is the last one *kept*. That still works when the rule changes", "Because of negative indices", "It's wrong"]
    answer: 2
    why: "Next version: each at most **twice**. Then you compare with `a[w − 2]`, and everything else stays the same."
:::

## A whole family

Only the condition changes:

:::compare
title: What stays?
tabs:
  - label: Remove a value
    text: |
      ```python
      if x != val:
          a[w] = x; w += 1
      ```
  - label: At most twice
    text: |
      ```python
      if w < 2 or x != a[w - 2]:
          a[w] = x; w += 1
      ```
      The only change: look two places back.
  - label: Zeros to the end
    text: |
      ```python
      for r in range(len(a)):
          if a[r] != 0:
              a[w], a[r] = a[r], a[w]
              w += 1
      ```
      **Swap** rather than overwrite, because the zeros must not disappear.
:::

:::note
kind: insight
title: Overwrite or swap?
text: "If the others can go, overwrite. If they're still needed, swap. When swapping, the area between `w` and `r` always contains exactly what's been skipped, here only zeros."
:::

## If the order doesn't matter

There are 1,000,000 elements, and **three** of them have to go. Read and write moves everything behind the first gap: up to a million writes.

If the order may change: put the **last one** into the gap. Three writes.

```python
i, n = 0, len(a)
while i < n:
    if a[i] == val:
        n -= 1
        a[i] = a[n]        # don't move i on: the new one hasn't been checked!
    else:
        i += 1
```

:::sort
prompt: Which way?
buckets: [Read and write, Fill from the end]
items:
  - {text: "Remove deleted messages from a chat", into: Read and write, why: "The order is important here."}
  - {text: "Remove two dead monsters from an array of 5,000", into: Fill from the end, why: "The order doesn't matter, and it has to be quick. Games do it exactly like this."}
  - {text: "Remove duplicates from a sorted list", into: Read and write, why: "It should stay sorted."}
:::

## Backwards

You have `[1, 3, 5, _, _, _]` and `[2, 4, 6]`, and should merge the second into the first. From the front you'd overwrite the 3 before it's been read.

So **from behind**: write the largest to the last place first. There's free space there, and the writer never catches up with the reader.

:::order
prompt: "How do you find out in which direction you have to go?"
items:
  - "Ask where the free or no longer needed places are"
  - "Let the writer start there"
  - "Check that it never overtakes a reader"
  - "If it could, turn the direction round"
why: "The question is always the same: am I overwriting something I haven't read yet?"
:::

:::video
youtube_id: DEJAZBq0FDA
title: "Remove Duplicates from Sorted Array - Leetcode 26 - Python"
channel: NeetCode
minutes: 11
why: "The example of this lesson, drawn step by step."
:::

:::think
prompt: |
  Compress a text in place: `["a","a","b","c","c","c"]` becomes `["a","2","b","c","3"]`. A single letter gets no number. Why is it certain that the writer never overtakes the reader? What if a letter comes 12 times?
answer: |
  The reader counts a whole group, then the writer writes the letter, and if there's more than one, the number.

  ```python
  def compress(a):
      w = r = 0
      while r < len(a):
          ch, start = a[r], r
          while r < len(a) and a[r] == ch:
              r += 1
          a[w] = ch; w += 1
          if r - start > 1:
              for d in str(r - start):
                  a[w] = d; w += 1
      return w
  ```

  **Why nobody's overtaken:** a group of length 1 needs 1 place. Length 2 needs 2 (letter and "2"). Length 12 needs 3 (letter, "1", "2"). So the written part is **never longer** than the group just read. And since the reader is already behind the group, only read places are overwritten.

  If a single letter also got a number ("a1"), this would no longer be true: 1 place would become 2. Then you'd have to calculate the length first and write from behind.

  12 is written as two characters, `"1"` and `"2"`. Many people forget that, hence the inner loop over the digits.
:::
