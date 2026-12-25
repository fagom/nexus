---
title: Putting things in order
level: beginner
minutes: 12
summary: "Merge sort, quicksort and counting, explained with exam papers, a PE lesson and school marks. And why the more important question is: what does it get easier once it's sorted?"
outcomes:
  - Explain merge sort and quicksort, and say when which one is better
  - Say what stable means and why it matters
  - Recognise when you can sort without comparing
  - Use sorting as the first step of a solution
key_points:
  - Merge sort halves and merges. Always n log n, needs extra space, stays stable.
  - Quicksort divides around a pivot. Fast in practice, but the pivot must be random.
  - By comparing alone, nobody gets below n log n. If the values are small, count.
  - Stable means that equal ones keep their order.
  - In daily life you call the built-in sort. The skill lies in the right key.
references:
  - {kind: docs, title: "Sorting Techniques", url: "https://docs.python.org/3/howto/sorting.html", source: Python, minutes: 12, why: "key, reverse, sorting by several criteria, stability. All you need in practice."}
  - {kind: docs, title: "VisuAlgo: Sorting", url: "https://visualgo.net/en/sorting", source: VisuAlgo, minutes: 15, why: "Watch every algorithm at work, with your own numbers."}
  - {kind: article, title: "Mergesort", url: "https://algs4.cs.princeton.edu/22mergesort/", source: "Sedgewick, Wayne", minutes: 20, why: "The textbook companion page, with the reasoning for the n log n limit."}
  - {kind: code, title: "listsort.txt", url: "https://github.com/python/cpython/blob/main/Objects/listsort.txt", source: Tim Peters, minutes: 25, why: "The inventor of Timsort explains his thoughts. Surprisingly readable."}
interview:
  - q: Merge sort or quicksort?
    level: intermediate
    a: "Merge sort if I need stability or a guaranteed n log n, for linked lists, and for data that doesn't fit in memory, because it only reads in order. Quicksort for arrays in memory, because it works in place and is kind to the cache. With a poor pivot it becomes n squared, so I choose it at random. In practice I call the library. Python and Java use Timsort for objects, a merge sort that recognises parts that are already sorted."
  - q: Sort a million people by age. Can it be done faster than n log n?
    level: intermediate
    a: "Yes, because ages are small whole numbers, say 0 to 120. I count how many there are of each age, work out from that where each age begins, and put everyone directly in their place. That's O(n plus k) with k equals 121. The n log n limit only applies if I may only compare. For large or arbitrary values it doesn't work, because the table would get too big."
---
800 exam papers in total disorder. They have to be sorted by number.

One way: search for number 1, put it down. Search for number 2 … That's 800 + 799 + 798 + … = 320,000 glances. O(n²).

Another: give **half to a colleague**, each sorts their half, and in the end you put the two sorted piles together. And your colleague? Does the same with *their* half.

## Halve and merge

The clever part is merging. Two queues, each lined up by height. A single door. You only ever compare **the first two**. The shorter one goes through.

:::slides
title: Merge sort
frames:
  - {title: "Split", step: 1, text: "Halve until only single ones are left. One paper alone is always sorted."}
  - {title: "Merge", step: 2, text: "Two sorted piles become one. Look only at the top sheet of each."}
  - {title: "How often?", step: 3, text: "800 can be halved about 10 times. On each level, every sheet is touched once. 10 × 800 = 8,000 rather than 320,000. **O(n log n).**"}
:::

```python
def merge_sort(a):
    if len(a) <= 1:
        return a
    mid = len(a) // 2
    left, right = merge_sort(a[:mid]), merge_sort(a[mid:])
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:              # <= keeps it stable
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
    return out + left[i:] + right[j:]
```

:::note
kind: definition
title: Stable
text: "If two are equal, they stay in their previous order. A list sorted by name, then sorted **by class**: with a stable sort, the names within each class are still in order. With an unstable one, they get mixed up. The `<=` in the code is the reason: on a tie, left first."
:::

## Divide around one

A PE teacher does it differently. They choose one child. "**Shorter to the left, taller to the right.**" After that, this child is standing in exactly the right place, forever. Then the same with the left group and the right.

:::slides
title: Quicksort
frames:
  - {title: "Divide around the pivot", step: 4, text: "One pass, and the pivot is in its final place. Nothing has to be merged afterwards."}
  - title: "Bad luck with the pivot"
    text: "If you always take the first one, and the list is **already sorted**, one side is empty every time. n rounds rather than log n: **O(n²)**. So choose at random."
    viz:
      - {type: array, values: [1, 2, 3, 4, 5, 6], pointers: {pivot: 0}, tones: {0: bad, 1: dim, 2: dim, 3: dim, 4: dim, 5: dim}}
:::

:::compare
title: Which one?
tabs:
  - label: Merge sort
    text: |
      **Always** O(n log n). Stable. Needs O(n) extra space.

      For linked lists, for data on disk, if stability counts.
  - label: Quicksort
    text: |
      O(n log n) on average, O(n²) with bad luck. In place. Not stable.

      Often the fastest for numbers in an array.
  - label: What really runs
    text: |
      Python's `sort` and Java's for objects: **Timsort**, a merge sort that looks for parts that are already sorted. With an almost sorted list it's nearly O(n).

      Java for simple numbers, and Go: variants of quicksort with a safety net against the bad case.
:::

## Without comparing

A million exam marks, each between 0 and 100. How would someone do it with a pencil? They'd make a tally: how many zeros, how many ones … and then write it down.

:::slides
title: Counting sort
frames:
  - {title: "Just count", step: 5, text: "One pass to count, one to write. **O(n + k)**, with k as the number of possible values."}
  - title: "Write it down again"
    text: "Two times 40, once 55, three times 90. Go through the tally from the smallest mark, and write each as often as it was counted."
    viz:
      - {type: map, title: "tally", entries: [[40, 2], [55, 1], [90, 3]]}
      - {type: array, title: "sorted", values: [40, 40, 55, 90, 90, 90], tones: {0: found, 1: found, 2: found, 3: found, 4: found, 5: found}}
:::

It's provably impossible to be faster than n log n **by comparing**. Counting doesn't compare. But it only works with few possible values. For telephone numbers, you'd need a table with 10 billion lines.

:::quiz
questions:
  - q: "A list is almost sorted, only the last 10 entries are new. What's the fastest?"
    options: ["Quicksort with the first element as the pivot", "The built-in Timsort, because it recognises sorted parts", "Counting sort", "Selection by searching for the minimum"]
    answer: 2
    why: "It finds one long sorted part and merges the rest into it. The first option would be the worst case."
  - q: "You want to sort by city, and within a city by name. What's right?"
    options: ["Sort by city, then by name", "It takes two lists", "Sort by a key (city, name), or first by name and then stably by city", "Impossible"]
    answer: 3
    why: "`key=lambda p: (p.city, p.name)`. With sorting in two steps, the **more important** criterion comes last."
:::

## Sorting as the first step

In interviews you hardly ever have to write a sort. But again and again the question is: **would it be easy if it were sorted?**

:::sort
prompt: Does sorting help?
buckets: ["Yes", "Unnecessary"]
items:
  - {text: "Which appointments overlap?", into: "Yes", why: "Sorted by start, you only have to compare each with the one before it."}
  - {text: "Find the largest number", into: "Unnecessary", why: "One pass is enough, O(n) instead of O(n log n)."}
  - {text: "Smallest difference between any two numbers", into: "Yes", why: "After sorting, the two are neighbours."}
  - {text: "Is the number 7 in it, one single question?", into: "Unnecessary", why: "Look through it. Sorting pays off only with many questions."}
  - {text: "Find duplicates without extra memory", into: "Yes", why: "Equal ones then lie side by side."}
:::

:::video
youtube_id: es2T6KY45cA
title: "Merge Sort vs Quick Sort"
channel: udiprod
minutes: 6
why: "Both side by side, animated, on random and on already sorted input."
:::

:::think
prompt: |
  An array contains only the values 0, 1 and 2. Sort it in **one** pass and without a second array. (Tip: three areas that grow towards each other.)
answer: |
  Counting would need two passes. In one it works with three pointers, known as the *Dutch national flag*:

  ```python
  def sort_colors(a):
      lo, mid, hi = 0, 0, len(a) - 1
      while mid <= hi:
          if a[mid] == 0:
              a[lo], a[mid] = a[mid], a[lo]
              lo += 1; mid += 1
          elif a[mid] == 2:
              a[mid], a[hi] = a[hi], a[mid]
              hi -= 1                 # don't move mid!
          else:
              mid += 1
  ```

  At every moment: before `lo` only zeros, from `lo` to `mid` only ones, behind `hi` only twos. In between, the unknown, and it gets smaller each round.

  Why doesn't `mid` move on for a 2? Because what came from the back hasn't been looked at yet. With a 0, what comes from `lo` is known: it's a 1 (or the element itself).

  This is exactly the dividing step of quicksort with a separate area for "equal to the pivot". It helps when there are very many equal values.
:::
