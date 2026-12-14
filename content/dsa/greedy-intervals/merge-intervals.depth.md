## Real costs and memory

Sorting dominates. Decide whether touching intervals overlap, and use half-open `[start, end)` intervals to avoid off-by-one at boundaries. Time zones and daylight saving complicate calendar versions.

## Where it is used

Calendars, maintenance windows, allocated address ranges and compacting byte ranges in downloads.

## A worked example

```python
def merge(intervals):
    out = []
    for start, end in sorted(intervals):
        if out and start <= out[-1][1]:
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([start, end])
    return out
```

For `[[8,10], [1,3], [2,6], [9,12]]`, sorting gives 1–3, 2–6, 8–10, 9–12. The second overlaps the first and extends it to 6. The third starts a new block, and the fourth stretches it to 12: `[[1,6], [8,12]]`.

Inserting a new interval into an already merged, sorted list needs no sort. Copy the blocks that end before it starts, absorb every block that starts no later than its end, then copy the rest: O(n).

Intersecting two sorted lists uses two pointers: the overlap of the current pair is from the larger start to the smaller end, and whichever ends first is advanced.

## The related questions

| Question | Approach |
|---|---|
| Can one person attend all? | Sort by start, check neighbours |
| Most meetings without overlap | Sort by end, greedy |
| Rooms needed | Sweep line or a heap of end times |
| Free time common to everyone | Merge all, report the gaps |
| Fewest arrows to burst balloons | Sort by end, count groups |

Choosing the sort key is the decision that matters. Start order suits merging; end order suits selecting.

## Common mistakes

- Taking the new end instead of the maximum, which shrinks a block around a nested interval.
- Not deciding whether touching intervals overlap. Closed intervals [1,3] and [3,5] share a point; half-open meetings do not.
- Assuming the input arrives sorted.
- Modifying the caller's inner lists.
- Sorting by end and then merging in one forward pass, which misses long intervals that started earlier.

## What interviewers probe

Say the invariant: the output is merged and correct for every interval seen so far, and only the last block can still change. That justifies the single pass. Then give O(n log n) for sorting and O(n) after it. A follow-up might ask for a structure that accepts intervals continuously: keep them in a sorted map by start and merge with neighbours on insert, about O(log n) amortised. That is how free memory blocks are coalesced by allocators and how calendar systems find gaps.

## Check yourself

**How do you total the covered length?** Merge, then sum end minus start.

**What if intervals are huge in number but coordinates are small?** A difference array over the coordinates avoids sorting altogether.

## Practice problems

1. **Merge intervals.** Sort by start and extend.
2. **Insert interval.** Three phases: before, overlapping, after.
3. **Meeting rooms.** Can one person attend all: any overlap between neighbours means no.
4. **Non-overlapping intervals.** Fewest removals is n minus the most you can keep, sorting by end.
5. **Minimum arrows to burst balloons.** A new arrow whenever a balloon starts after the current earliest end.
6. **Interval list intersections.** Two pointers.
7. **Remove covered intervals.** Sort by start, and by end descending for equal starts; count those that extend the furthest end.
8. **Data stream as disjoint intervals.** Keep sorted starts and merge a new value with neighbours.

Draw the intervals on a line before coding. Overlap between two is exactly `a_start <= b_end and b_start <= a_end`, and writing that test down avoids a tangle of cases.

Test nested intervals, identical ones, touching ones and a list in reverse order. Ask whether end points are included, since that decides `<` or `<=` in every one of these. State the cost of the sort separately from the pass, and note that the output can be as large as the input.

## Before you move on

Write the overlap test for two intervals and the merged result of two that overlap. Then say what changes if the list were already sorted: the whole task drops to a single linear pass, and inserting one interval needs no sort either, which matters when a calendar receives bookings one at a time.

## In one minute

Sort by start, then either extend the last block or open a new one. Sort by end when choosing what to keep.
