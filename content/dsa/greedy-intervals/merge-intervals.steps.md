## 1
### Booking the same hall for overlapping events

A community hall in Pune is booked for several programmes. The bookings, as time ranges in hours on the 24-hour clock, are scattered in the register in no particular order. After some tidying you have this list:

```
[1, 3]   [2, 6]   [8, 10]   [9, 12]   [15, 18]
```

Each pair is a **start** and an **end**. The clerk notices that some bookings **overlap**: `[1, 3]` and `[2, 6]` both include the time from 2 to 3. The caretaker wants a clean list of **blocks of time when the hall is in use**, merging any bookings that touch or overlap. That's the problem of **merging intervals**.

The answer for this list is:

```
[1, 6]   [8, 12]   [15, 18]
```

- `[1, 3]` and `[2, 6]` overlap, so they merge into `[1, 6]`
- `[8, 10]` and `[9, 12]` overlap, giving `[8, 12]`
- `[15, 18]` stands alone

### Why the order in the list matters

If the register happened to list the bookings in the order `[8, 10], [1, 3], [15, 18], [2, 6], [9, 12]`, then `[1, 3]` and `[2, 6]` aren't next to each other, and comparing each with only its neighbour would miss the overlap. We'd need to compare **every pair**: O(n²). A one-time fix makes the problem easy:

> **Sort the intervals by their start time.**

After sorting, any interval that overlaps with the current block **must come right after it**. If the next interval doesn't overlap the current block, no later one will either (since they start even later). So we only ever compare an interval with **the last block we built**. The caption: *"After sorting, anything that overlaps the current block must come next."*

### The idea, step by step

```
1. sort the intervals by start
2. start with the first one as the current block
3. for each next interval:
      if it starts at or before the current block's end:   overlap → extend the block's end
      else:                                                no overlap → close the block, start a new one
```

When extending, the new end is `max(current end, this interval's end)`, since the new interval might finish earlier than the block (if it's completely inside).

### The code

```python
def merge(intervals):
    intervals.sort(key=lambda x: x[0])         # by start
    merged = []
    for start, end in intervals:
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)    # overlap: extend
        else:
            merged.append([start, end])                # gap: new block
    return merged

merge([[1,3],[2,6],[8,10],[9,12],[15,18]])
# [[1, 6], [8, 12], [15, 18]]
```

Eight lines. The `max` is essential: with `[1, 10]` followed by `[2, 4]`, the second is inside the first, so the end must stay 10, not drop to 4.

### The cost

```
sorting      O(n log n)
the scan     O(n)

time    O(n log n)      dominated by the sort
space   O(n)            the output list (or O(1) extra if done in place)
```

### Touching versus overlapping

Do `[1, 3]` and `[3, 5]` merge? They share the point 3. Whether to merge depends on the problem: for "closed" intervals that include both endpoints, yes (`start <= end`); for meetings where one ends at 3 and another starts at 3, many problems treat that as **not** overlapping (`start < end`). **Always ask**: "do intervals that just touch count as overlapping?" It changes one character in the code, `<=` versus `<`, and it's the most common source of off-by-one bugs in this topic.

### Reading the diagram

The picture shows the list of five intervals as labelled boxes `[1, 3]`, `[2, 6]`, `[8, 10]`, `[9, 12]`, `[15, 18]`, already sorted by start. **There is no `merged` list yet.** Before the next step, look at the sorted list and mark by eye which neighbouring pairs overlap.

### What an interviewer will push on

*"Merge overlapping intervals."* "Sort by start. Keep a result list; for each interval, if it starts at or before the end of the last result block, extend that block's end to the larger of the two ends; otherwise start a new block. It's O(n log n) for the sort and O(n) for the scan."

*"Why sort by start and not by end?"* "Sorting by start guarantees that anything overlapping the current block comes next, so I only compare with the last block. Sorting by end doesn't give that, because an interval with a late end might start early."

> **New words**
> - **Interval:** a range with a start and an end.
> - **Overlap:** two intervals sharing at least a point (or more than a point, depending on the rules).
> - **Merge:** combining overlapping intervals into one covering both.
> - **Block:** a merged run of overlapping intervals.

### Check yourself

**1. What is the merged result of `[1,4], [4,5]` if touching counts?**
`[1, 5]`.

**2. Why must the merged end use `max`?**
A later interval can lie inside the current block and end earlier, which mustn't shrink the block.

## 2
### [1, 3]: start the first block

The first interval is **[1, 3]**. The `merged` list is empty, so there is nothing to compare with. Start a new block:

```
merged = [ [1, 3] ]
```

The caption: *"No overlap with the previous block."* (There *is* no previous block.) The picture shows `[1, 3]` tinted active in the intervals list, with the pointer `i` over it, and the `merged` list holding `[1, 3]` tinted found.

### The condition in the code

```python
if merged and start <= merged[-1][1]:
```

`merged` is empty, so `merged` is falsy: the first condition fails, and the code takes the `else` branch: `merged.append([start, end])`. The check `merged and ...` guards against an `IndexError` on `merged[-1]` for the very first interval. A common slip is to write it without the guard.

### The block as a moving frontier

At any time, the **last block in `merged`** is the one that might grow. All earlier blocks are **finished**: because the intervals are sorted by start, no later interval can reach back to touch them. Look at it this way:

```
merged:  [ finished ] [ finished ] [ current → may grow ]
```

This is why we only ever read `merged[-1]`: it's O(1) per interval, so the whole scan is linear.

### An alternative without a list

You can keep two variables for the current block and push it to the output when a gap appears:

```python
def merge_vars(intervals):
    intervals.sort()
    out = []
    cs, ce = intervals[0]                 # current start and end
    for s, e in intervals[1:]:
        if s <= ce:
            ce = max(ce, e)
        else:
            out.append([cs, ce])
            cs, ce = s, e
    out.append([cs, ce])                  # don't forget the last block
    return out
```

The extra `out.append` at the end is the thing people forget: the final block is never closed by a following gap.

### Trace table

```
 interval │ last block │ overlap? │ action           │ merged
──────────┼────────────┼──────────┼──────────────────┼──────────────────
 [1, 3]   │ none       │ —        │ start a block    │ [1,3]
```

### Reading the diagram

The first box, `[1, 3]`, is tinted active with the pointer `i` at index 0, and `merged` holds one block, `[1, 3]`. **One block is open.** Predict the next interval, `[2, 6]`: does its start (2) fall at or before the block's end (3)?

### What an interviewer will push on

*"What's a common bug in merge intervals?"* "Forgetting to append the final block when using the two-variable version, or reading `merged[-1]` when `merged` is empty. Using `<` instead of `<=` for touching intervals is another."

> **New words**
> - **Finished block:** a merged block that no later interval can touch, because of the sort order.

### Check yourself

**1. Why does the first interval always start a new block?**
There is no previous block to overlap, so the result list is empty.

**2. Why is only the last block ever compared?**
The intervals are sorted by start, so anything that overlaps an earlier, finished block would already have been merged.

## 3
### [2, 6]: overlaps, so extend

The next interval is **[2, 6]**. The last block is `[1, 3]`.

```
start = 2,  last end = 3
2 <= 3  →  they overlap
new end = max(3, 6) = 6
merged[-1] = [1, 6]
```

The caption: *"2 ≤ previous end, so extend it."* The picture shows `[2, 6]` active at index 1, and `merged` now holding `[1, 6]`.

```
time:   1   2   3   4   5   6
        [───────]                 [1, 3]
            [───────────────]     [2, 6]
        [───────────────────]     merged: [1, 6]
```

### Why the end is the max

The block's new end is the **larger** of the two ends: 6 beats 3. If the new interval had been `[2, 3]` (entirely inside), the max would keep the end at 3, and if `[2, 2]`, the same. Forgetting the max and simply writing `merged[-1][1] = end` would shrink a block when a short interval sits inside a long one, a subtle bug that only shows on certain inputs. Test with `[[1, 10], [2, 3]]`: the right answer is `[[1, 10]]`.

### The start never changes on a merge

Because the list is sorted by start, the new interval's start (2) is ≥ the block's start (1). So the merged block always keeps the **earlier** start, and only the end can change. That's why the code touches only `merged[-1][1]`.

### The sort key matters

If two intervals have the same start, say `[1, 4]` and `[1, 2]`, the order between them doesn't matter for correctness, since both overlap and `max` will pick the right end. Python's `sort()` on a list of lists sorts by the first element and then the second, so `intervals.sort()` alone works too. Be careful with `key=lambda x: x[0]`: it's stable, and equally correct.

### Counting the work

```
comparisons so far:   1 (this interval with the last block)
```

Each interval does one comparison with the last block and at most one `max`. Total O(n) for the scan.

### Trace table

```
 interval │ last block │ overlap? │ action           │ merged
──────────┼────────────┼──────────┼──────────────────┼──────────────────
 [1, 3]   │ none       │ —        │ start a block    │ [1,3]
 [2, 6]   │ [1, 3]     │ 2 ≤ 3    │ extend end to 6  │ [1,6]
```

### Reading the diagram

The box `[2, 6]` is active at index 1, and `merged` shows a single block, `[1, 6]`, tinted found. **The block grew from 3 to 6.** Predict the next interval, `[8, 10]`: compare its start with the block's end, 6.

### What an interviewer will push on

*"Why use the max of the ends?"* "A later interval can end before the current block does, if it lies inside it. Taking the max keeps the block from shrinking."

*"What test case catches a missing max?"* "`[[1, 10], [2, 3]]`: the answer must be `[[1, 10]]`, but assigning the end directly would give `[[1, 3]]`."

> **New words**
> - **Nested interval:** one lying entirely inside another.

### Check yourself

**1. What is the merged block after `[1,3]` and `[2,6]`?**
`[1, 6]`.

**2. Which input would expose a missing `max`?**
`[[1, 10], [2, 3]]`.

## 4
### [8, 10]: a gap, so a new block

The next interval is **[8, 10]**. The last block is `[1, 6]`.

```
start = 8,  last end = 6
8 <= 6 ?  No.  →  a gap of time 6 to 8 where nothing is booked
start a new block:  merged = [ [1, 6], [8, 10] ]
```

The caption: *"No overlap with the previous block."* The picture shows `[8, 10]` active at index 2, and `merged` holding `[1, 6]` and `[8, 10]`, the new one tinted found.

```
time:   1       6   8   10
        [───────]   [───]
         block 1  gap  block 2
```

### The first block is now finished

Since the intervals are sorted by start, **every later interval starts at 8 or more**, so none can reach back into `[1, 6]`. It's finished. The only block that can still change is the new `[8, 10]`. That's the invariant that makes the scan linear: finished blocks are never revisited.

### Gaps are information too

The empty stretch between the blocks (6 to 8) is a **free time slot**. A related problem asks for the free slots:

```python
def free_slots(intervals):
    merged = merge(intervals)
    return [[merged[i][1], merged[i + 1][0]] for i in range(len(merged) - 1)]

free_slots([[1,3],[2,6],[8,10],[9,12],[15,18]])
# [[6, 8], [12, 15]]
```

Merge first, then the gaps between consecutive blocks are the free periods. "Employee Free Time" and "Meeting Rooms" variations use this.

### Variants of "merge"

| Problem | Twist |
|---|---|
| **Merge Intervals** | The basic one |
| **Insert Interval** | The list is already sorted and merged; insert one new interval in O(n), with no sort |
| **Employee Free Time** | Merge several lists, then take the gaps |
| **Interval List Intersections** | Two sorted lists: a two-pointer walk, taking overlaps |
| **Meeting Rooms** | Is there any overlap at all? Sort and check neighbours |
| **My Calendar** | Add bookings one at a time, rejecting overlaps (needs a sorted structure) |

### Insert interval, as a taste

When the list is already sorted and non-overlapping, there's no need to sort again:

```python
def insert(intervals, new):
    out, i, n = [], 0, len(intervals)
    while i < n and intervals[i][1] < new[0]:        # entirely before
        out.append(intervals[i]); i += 1
    while i < n and intervals[i][0] <= new[1]:       # overlapping: absorb
        new = [min(new[0], intervals[i][0]), max(new[1], intervals[i][1])]
        i += 1
    out.append(new)
    out.extend(intervals[i:])                        # entirely after
    return out
```

Three phases in a single O(n) pass: before, overlapping, after.

### Trace table

```
 interval │ last block │ overlap? │ action           │ merged
──────────┼────────────┼──────────┼──────────────────┼──────────────────
 [2, 6]   │ [1, 3]     │ 2 ≤ 3    │ extend end to 6  │ [1,6]
 [8, 10]  │ [1, 6]     │ 8 > 6    │ new block        │ [1,6] [8,10]
```

### Reading the diagram

The box `[8, 10]` is active, and `merged` shows two blocks: `[1, 6]` and `[8, 10]`, the second tinted found. **A gap of two hours separates them.** Predict the next interval, `[9, 12]`: compare its start with 10.

### What an interviewer will push on

*"Insert a new interval into a sorted, non-overlapping list."* "Three phases in one pass: copy the intervals that end before the new one starts, merge every interval that overlaps it by taking the minimum start and maximum end, then copy the rest. It's O(n) and needs no sort."

*"How do you find the free time between meetings?"* "Merge the intervals, then each gap between one block's end and the next block's start is a free slot."

> **New words**
> - **Gap:** an empty stretch between two blocks.
> - **Free slot:** a time gap where nothing is booked.

### Check yourself

**1. Why does `[8, 10]` start a new block?**
Its start, 8, is after the last block's end, 6, so they don't overlap.

**2. How do you compute free slots from the merged list?**
Take each block's end and the next block's start as a gap.

## 5
### [9, 12]: overlaps, so extend

The next interval is **[9, 12]**. The last block is `[8, 10]`.

```
start = 9,  last end = 10
9 <= 10  →  overlap
new end = max(10, 12) = 12
merged[-1] = [8, 12]
```

The caption: *"9 ≤ previous end, so extend it."* The picture shows `[9, 12]` active and `merged` holding `[1, 6]`, `[8, 12]`.

```
time:    8   9   10  11  12
         [───────]              [8, 10]
             [───────────]      [9, 12]
         [───────────────]      merged: [8, 12]
```

### The same rule, again

This is exactly step 3: an overlap, so extend the block's end with `max`. The algorithm is a loop of just **two cases** repeated: *overlap → extend*, *gap → new block*. Everything else is bookkeeping.

### A longer chain

Suppose the list had many overlapping intervals in a row: `[1,3], [2,4], [3,5], [4,6], ...`. Each extends the same block. The sort guarantees that a chain of overlaps all fold into one. Without the sort, `[1,3]` and `[3,5]` might sit far apart in the list. That's the value of the sort: it brings potential overlaps next to each other.

### The two-pointer view for two sorted lists

When you're given **two** sorted lists of intervals (say two people's calendars) and want their **overlaps**, a two-pointer walk is the right tool:

```python
def interval_intersection(a, b):
    i = j = 0
    out = []
    while i < len(a) and j < len(b):
        lo = max(a[i][0], b[j][0])
        hi = min(a[i][1], b[j][1])
        if lo <= hi:
            out.append([lo, hi])           # they overlap on [lo, hi]
        if a[i][1] < b[j][1]:
            i += 1                         # advance the one that ends first
        else:
            j += 1
    return out
```

At each step, the overlap of two intervals is `[max of starts, min of ends]`, if non-empty. Then advance the pointer whose interval **ends first**, because it can't overlap anything further along in the other list. It's the two-pointer technique from the earlier module.

### Trace table

```
 interval │ last block │ overlap? │ action           │ merged
──────────┼────────────┼──────────┼──────────────────┼──────────────────
 [8, 10]  │ [1, 6]     │ 8 > 6    │ new block        │ [1,6] [8,10]
 [9, 12]  │ [8, 10]    │ 9 ≤ 10   │ extend end to 12 │ [1,6] [8,12]
```

### Reading the diagram

The box `[9, 12]` is active at index 3, and `merged` reads `[1, 6]`, `[8, 12]`, the second tinted found. **The block `[8, 10]` grew into `[8, 12]`.** Predict the last interval, `[15, 18]`: it starts at 15. Compare with 12.

### What an interviewer will push on

*"Find the intersection of two lists of sorted intervals."* "Use two pointers. For the current pair, the intersection is from the larger start to the smaller end, if that's non-empty. Then advance the pointer whose interval ends first. It's O(m + n)."

> **New words**
> - **Intersection:** the part common to two intervals.

### Check yourself

**1. What is the new end of the block after `[9, 12]`?**
12, the larger of 10 and 12.

**2. When intersecting two sorted lists, which pointer advances?**
The one whose interval ends first.

## 6
### [15, 18]: another new block

The last interval is **[15, 18]**. The last block is `[8, 12]`.

```
start = 15,  last end = 12
15 <= 12 ?  No.  →  new block
merged = [ [1, 6], [8, 12], [15, 18] ]
```

The caption: *"No overlap with the previous block."* The picture shows `[15, 18]` active and `merged` holding three blocks, the last tinted found.

### The final answer

```
[1, 6]   [8, 12]   [15, 18]
```

Three blocks. The input had five intervals; two merges reduced it to three.

### Counting the work

```
sort:        5 intervals           O(5 log 5)
scan:        5 steps, each one comparison and at most one max
merges:      2
new blocks:  3
```

### Tests worth writing

A quick set of edge cases for any interval code:

```python
assert merge([]) == []                              # empty input
assert merge([[1, 4]]) == [[1, 4]]                  # a single interval
assert merge([[1, 4], [4, 5]]) == [[1, 5]]          # touching
assert merge([[1, 10], [2, 3]]) == [[1, 10]]        # nested
assert merge([[2, 3], [1, 10]]) == [[1, 10]]        # unsorted input
assert merge([[1, 4], [0, 4]]) == [[0, 4]]          # same end, different start
```

The empty case is one the code above would crash on in the two-variable version (`intervals[0]`), so guard it: `if not intervals: return []`.

### Intervals and sorting keys

Different questions need different sort keys, the point of the next step:

| Question | Sort by | Why |
|---|---|---|
| Merge overlapping intervals | **start** | Overlaps then come next to each other |
| Most non-overlapping intervals (activity selection) | **end** | Finishing earliest leaves the most room |
| Fewest arrows to burst balloons | **end** | Shoot at the earliest end |
| Minimum removals so none overlap | **end** | Same as selection: keep as many as possible |
| Rooms needed | start and end events separately | The sweep line, in the next lesson |

### Trace table

```
 interval │ last block │ overlap? │ action           │ merged
──────────┼────────────┼──────────┼──────────────────┼──────────────────────────
 [9, 12]  │ [8, 10]    │ 9 ≤ 10   │ extend end to 12 │ [1,6] [8,12]
 [15, 18] │ [8, 12]    │ 15 > 12  │ new block        │ [1,6] [8,12] [15,18]
```

### Reading the diagram

The box `[15, 18]` is active at the last index, and `merged` has three blocks. **Every interval has been processed.** Say how many of the five intervals ended up absorbed into another block, and which blocks absorbed them.

### What an interviewer will push on

*"What edge cases would you test for merge intervals?"* "An empty list, a single interval, touching intervals, a nested interval, unsorted input, and intervals with equal starts or ends."

> **New words**
> - **Edge case:** an unusual input that often exposes bugs.

### Check yourself

**1. Why does `[15, 18]` start a new block?**
Its start, 15, is after the last block's end, 12.

**2. What guard does the two-variable version need?**
A check that the list isn't empty, because it reads `intervals[0]`.

## 7
### A different question needs a different sort

The final picture shows the list `[1, 3]`, `[8, 10]`, `[15, 18]` marked as **kept**. The caption: *"A different question needs a different sort: by **end** time, always keep the one that finishes first."*

### The new problem: most meetings you can attend

You're a busy person in Delhi with a list of meetings. You can attend only one at a time, and you want to attend **as many as possible**. Which ones do you keep?

For our intervals (`[1,3] [2,6] [8,10] [9,12] [15,18]`), the best is `[1,3]`, `[8,10]` and `[15,18]`: **3 meetings**. This is the **activity selection** problem, and it's also "non-overlapping intervals" (minimum removals).

### Why sorting by start fails here

If you pick the meeting that starts first and then the next that doesn't overlap, you might pick a very long meeting that blocks many short ones. Example: `[1, 100], [2, 3], [4, 5], [6, 7]`. Starting-first takes `[1, 100]` and then nothing else: 1 meeting. The best is the three short ones. Sorting by **length** also fails (a short meeting in the middle can block two others).

### The greedy rule that works: earliest end first

> **Always pick the meeting that finishes earliest, then discard anything that overlaps it, and repeat.**

Why does it work? Finishing earliest leaves **the most time remaining** for everything else. Here's the exchange argument:

- Take any best schedule. Look at its first meeting, `M`
- Let `E` be the meeting with the earliest end of all. `E` ends no later than `M`
- Swap `M` for `E`. Since `E` ends no later than `M`, nothing in the rest of the schedule clashes with `E` if it didn't clash with `M`
- So the swapped schedule is just as good, and it contains `E`

So some best schedule uses the earliest-ending meeting, and the same argument applies to the rest. Greedy is optimal.

### The code

```python
def max_meetings(intervals):
    intervals.sort(key=lambda x: x[1])           # by END time
    kept, last_end = 0, float("-inf")
    for start, end in intervals:
        if start >= last_end:                    # fits after the last kept one
            kept += 1
            last_end = end
    return kept

max_meetings([[1,3],[2,6],[8,10],[9,12],[15,18]])     # 3
```

Sorted by end: `[1,3], [2,6], [8,10], [9,12], [15,18]` (it happens to be the same order here). Walk through:

```
[1, 3]:    start 1 >= -∞       keep.   last_end = 3
[2, 6]:    start 2 >= 3?  No    skip
[8, 10]:   start 8 >= 3?  Yes   keep.   last_end = 10
[9, 12]:   start 9 >= 10? No    skip
[15, 18]:  start 15 >= 10? Yes  keep.   last_end = 18
kept = 3
```

### Minimum removals

The sibling problem, "Non-overlapping Intervals", asks how many to **remove** so that none overlap. It's simply `n − max_meetings`: for our list, 5 − 3 = 2.

### Cost

```
sorting     O(n log n)
the scan    O(n)

time    O(n log n)
space   O(1) extra (besides the sort)
```

### Comparing the two sorts

| Merge intervals | Activity selection |
|---|---|
| Sort by **start** | Sort by **end** |
| Question: what blocks of time are covered? | Question: how many can I fit? |
| Compare each with the last **block's end** | Compare each with the last **kept end** |
| Output: merged intervals | Output: a count (or the chosen set) |
| Why: overlaps become adjacent | Why: earliest finish leaves most room |

The first is a **structural** question (merge), the second an **optimisation** (greedy). Decide first which you're asked, and the sort key follows.

### The whole answer, in one minute

> "For merging, I sort the intervals by start, so any overlap with the current block comes next. I keep a result list, and for each interval, if its start is at or before the last block's end, I extend that end to the maximum of the two ends; otherwise I begin a new block. That's O(n log n) for the sort and a linear scan. For the most meetings I can attend, I sort by end time instead and greedily keep each meeting that starts after the last kept one ends, since finishing earliest leaves the most room; an exchange argument shows it's optimal. I'd also clarify whether touching intervals count as overlapping, since that changes less-than-or-equal to less-than."

### Reading the diagram

A list titled *kept* holds `[1, 3]`, `[8, 10]` and `[15, 18]`, each tinted found. **Three meetings can be attended.** Say which two of the original five were dropped, and which meeting each one clashed with.

### What an interviewer will push on

*"Why sort by end time for the maximum number of meetings?"* "Choosing the meeting that finishes earliest leaves the most time for the rest. An exchange argument: in any optimal schedule, swapping its first meeting for the earliest-ending one keeps it valid, so some optimal schedule contains it."

*"Minimum number of intervals to remove so the rest don't overlap?"* "n minus the maximum number of non-overlapping intervals, computed by the earliest-end greedy."

*"Minimum number of arrows to burst all balloons, given as intervals?"* "Sort by end, shoot at the first end, and skip every balloon that arrow already hits; count a new arrow for each balloon not hit. It's the same greedy."

> **New words**
> - **Activity selection:** choosing the most non-overlapping activities.
> - **Sort key:** the field you sort by, chosen to suit the question.

### Check yourself

**1. Which two intervals are dropped when keeping the most meetings?**
`[2, 6]`, which overlaps `[1, 3]`, and `[9, 12]`, which overlaps `[8, 10]`.

**2. Which sort key do you use for merging, and which for activity selection?**
Start for merging, end for activity selection.

**3. How many removals make the list non-overlapping?**
Two, since five intervals minus three kept.
