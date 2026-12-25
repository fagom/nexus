---
title: Sorted, but cut and swapped
level: intermediate
minutes: 10
summary: "A sorted strip of paper is cut and the front piece stuck on at the back. Halving still works, because one of the two halves is always intact."
outcomes:
  - Search a rotated array in O(log n)
  - Find the point of rotation
  - Explain why duplicates spoil the guarantee
  - Transfer the thought to other almost sorted data
key_points:
  - If you cut anywhere, at least one half is properly sorted.
  - In a sorted half, you know with two comparisons whether the target is in it.
  - The smallest element is a boundary, compared with the last one.
  - With duplicates, both halves can look the same. Then it's O(n) in the worst case.
references:
  - {kind: article, title: "Binary Search", url: "https://cp-algorithms.com/num_methods/binary_search.html", source: CP-Algorithms, minutes: 15, why: "The foundation. What matters is a condition that lets you exclude half."}
  - {kind: course, title: "Binary Search", url: "https://usaco.guide/silver/binary-search", source: USACO Guide, minutes: 25, why: "Exercises on searching for conditions."}
  - {kind: docs, title: "Python: bisect", url: "https://docs.python.org/3/library/bisect.html", source: Python, minutes: 8, why: "After you've found the point of rotation, you can use the finished function."}
interview:
  - q: Search in a rotated sorted array. Which invariant do you use?
    level: intermediate
    a: "At every mid, at least one side is sorted, because the break can only lie in one. I recognise it by comparing a of lo with a of mid. If a of lo is less than or equal to a of mid, the left one is sorted. Then I check whether the target lies in its range. If yes, there, otherwise on the other side. I throw away half each time, so log n. As an alternative I find the point of rotation first and then search normally, that's two simple searches instead of a complicated one."
  - q: What changes with duplicates?
    level: advanced
    a: "If lo, mid and hi are all equal, I can't see where the break is. For example one, one, one, zero, one. Then I can only move lo and hi inwards by one each. So O(n) in the worst case, and it can't be better, since a single different element among only equal ones can be anywhere. Without duplicates it stays log n."
---
A strip of paper with sorted numbers: `1 3 5 6 8 10 13`. Someone cuts it somewhere and sticks the front piece on at the back:

`8 10 13 | 1 3 5 6`

You're looking for the **3**. Look through it: O(n). But almost everything is still in order. Isn't there more to it?

## One half is always intact

Put your finger in the middle. The cut is **on one side only**. So the other one is a perfectly normal sorted piece. And there, you know with two comparisons whether your number can be in it.

:::slides
title: "Looking for 3 in 8 10 13 1 3 5 6"
frames:
  - {title: "Middle = 1", step: 2, text: "Left: from 8 to 1, there's the break. Right: 1 to 6, **sorted**. Does the 3 lie between 1 and 6? Yes. So to the right."}
  - {title: "Middle = 5", step: 3, text: "Left: 3 to 5, sorted. Does the 3 lie in it? Yes. To the left."}
  - {title: "Found", step: 4, text: "Three looks."}
:::

```python
def search(a, target):
    lo, hi = 0, len(a) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if a[mid] == target:
            return mid
        if a[lo] <= a[mid]:                      # left is intact
            if a[lo] <= target < a[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:                                    # right is intact
            if a[mid] < target <= a[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    return -1
```

:::order
prompt: "The train of thought in each step."
items:
  - "Is mid already the target?"
  - "Which half is intact? Compare a[lo] with a[mid]"
  - "Does the target lie between the two ends of the intact half?"
  - "If yes, go there. If no, it can only be in the other"
why: "You only ever decide on the intact half. About the broken one you know nothing, except: if it's not there, then it's here."
:::

:::note
kind: warning
title: "The small ="
text: "`a[lo] <= a[mid]`, with equals. If only two elements are left, lo and mid are the same place. Then the left \"half\" is one single element, and that's sorted. Without the `=` you'd look at the wrong side."
:::

## Simpler in two steps

The code above has four branches. Under pressure, that's four chances for a slip. Alternative: first find **where the smallest is**, with your template from the last lesson.

Question at each place: "**is it ≤ the last element?**"

```text
a:            8   10   13    1    3    5    6
≤ 6?         no   no   no   yes  yes  yes  yes
```

One change from no to yes. So a boundary!

:::slides
title: Find the smallest
frames:
  - title: "Middle = 1, is it ≤ 6? Yes"
    text: "The smallest is here or further left."
    viz:
      - {type: array, values: [8, 10, 13, 1, 3, 5, 6], pointers: {lo: 0, mid: 3, hi: 6}, tones: {3: active}}
  - title: "Middle = 10, is it ≤ 6? No"
    text: "Definitely further right."
    viz:
      - {type: array, values: [8, 10, 13, 1, 3, 5, 6], pointers: {lo: 0, mid: 1, hi: 3}, tones: {1: active, 4: dim, 5: dim, 6: dim}}
  - title: "Middle = 13: no. So place 3"
    text: "lo = hi = 3. The smallest is the 1, and it has been rotated by 3."
    viz:
      - {type: array, values: [8, 10, 13, 1, 3, 5, 6], pointers: {lo: 3}, tones: {3: found}}
:::

```python
def rotation(a):
    lo, hi = 0, len(a) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] <= a[-1]:
            hi = mid
        else:
            lo = mid + 1
    return lo

def search2(a, target):
    k, n = rotation(a), len(a)
    lo, hi = 0, n
    while lo < hi:
        mid = (lo + hi) // 2
        if a[(mid + k) % n] >= target:       # as if it were never rotated
            hi = mid
        else:
            lo = mid + 1
    return (lo + k) % n if lo < n and a[(lo + k) % n] == target else -1
```

Twice log n is still log n.

:::quiz
questions:
  - q: "Why do you compare with the **last** element and not with the first?"
    options: ["Doesn't matter", "With an array that isn't rotated, everything is ≥ the first, and the boundary would lie outside. With the last it works without a special case", "It's faster", "Because of duplicates"]
    answer: 2
    why: "Not rotated: everything ≤ the last, so everything's yes, and the boundary is place 0. Right!"
  - q: "a = [1, 1, 1, 0, 1], looking for 0. lo, mid and hi are all 1. Which half is intact?"
    options: ["Left", "Right", "You can't tell", "Both"]
    answer: 3
    why: "The 0 could be anywhere. You can only throw away one at each end. With many duplicates, that's O(n)."
:::

## What to take away

The rotated array is rare in real life. What's important is the insight behind it: **binary search doesn't need a sorted array.** It only needs, at each point, a **reason to throw away one half**.

:::compare
title: Halving without sorting
tabs:
  - label: Any peak
    text: |
      Find *some* element that's larger than its neighbours, in an unsorted array.

      Look at mid and its right neighbour. If it goes **up** to the right, there's certainly a peak on the right (at the latest at the edge). So to the right.
  - label: Log file
    text: |
      A ring buffer on disk, overwritten from the front. The newest line is somewhere in the middle.

      That's a rotated array of timestamps. Find the break.
  - label: Single one among pairs
    text: |
      `1 1 2 2 3 4 4`: everything twice, only one alone.

      Before the single one, pairs start at an even place, after it at an odd one. A boundary!
:::

:::sort
prompt: Is there a reason to throw away half?
buckets: ["Yes, O(log n)", "No, O(n)"]
items:
  - {text: "Rises, then falls. Find the highest point", into: "Yes, O(log n)", why: "Does it rise at mid? Then the peak is on the right."}
  - {text: "Rotated, with many duplicates", into: "No, O(n)", why: "In the worst case you can't tell the sides apart."}
  - {text: "Shuffled, find the maximum", into: "No, O(n)", why: "A look at mid says nothing about the rest."}
:::

:::video
youtube_id: U8XENwh8Oy8
title: "Search in rotated sorted array - Leetcode 33 - Python"
channel: NeetCode
minutes: 13
why: "Draws the two rising pieces, and with that the four branches become clear."
:::

:::think
prompt: |
  A table with rows and columns that are both sorted ascending: each row from left to right, each column from top to bottom. (But the end of one row may be larger than the start of the next.) Find a number. Binary search per row would be O(m log n). There's something better: in which **corner** do you begin, so that every look excludes something?
answer: |
  **Top right** (or bottom left).

  There, two directions meet: to the left everything's smaller, downwards everything's larger.

  - Is it too large? Then the **entire column** below it is too large too. Go left.
  - Is it too small? Then the **entire row** left of it is too small too. Go down.

  ```python
  def find(m, x):
      r, c = 0, len(m[0]) - 1
      while r < len(m) and c >= 0:
          if m[r][c] == x:
              return r, c
          if m[r][c] > x:
              c -= 1
          else:
              r += 1
      return None
  ```

  Every step removes a row or a column: **O(m + n)**.

  At the top left it doesn't work: to the right it gets larger **and** downwards as well. If it's too small, you don't know which way to go. A look only helps when the two answers lead to different directions.

  It's the same thought as with two pointers from both ends: stand where *too large* and *too small* say something different.
:::
