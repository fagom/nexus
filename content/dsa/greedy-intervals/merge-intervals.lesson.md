---
title: Tidying up bookings
level: intermediate
minutes: 9
summary: "A community hall with overlapping bookings. Sort once, and you only have to compare each with the one before it. By what you sort depends on the question, and that's the real point."
outcomes:
  - Merge, insert and select intervals
  - Test two intervals for overlap in one line
  - Choose the right sorting for the question
key_points:
  - Two overlap if each begins before the other ends.
  - For merging, sort by start. Then only the last block matters.
  - When merging, take the larger end, not the later one.
  - For selecting as many as possible, sort by end.
  - Clarify whether touching counts as overlapping.
references:
  - {kind: article, title: "Interval scheduling", url: "https://en.wikipedia.org/wiki/Interval_scheduling", source: Wikipedia, minutes: 8, why: "Why \"earliest end first\" is right, with the counterexamples to the other rules."}
  - {kind: course, title: "Custom Comparators and Coordinate Compression", url: "https://usaco.guide/silver/sorting-custom", source: USACO Guide, minutes: 20, why: "Sorting by your own criteria in several languages."}
  - {kind: paper, title: "Algorithms, chapter 4: Greedy Algorithms", url: "https://jeffe.cs.illinois.edu/teaching/algorithms/book/04-greedy.pdf", source: Jeff Erickson, minutes: 50, why: "The proof for selecting appointments, step by step."}
interview:
  - q: Merge Intervals. Why is it enough to look at the last block?
    level: intermediate
    a: "I've sorted by start. So every new interval begins at or after all the previous ones. If it doesn't overlap the last block, it begins after its end. And all earlier blocks end even earlier, so it can't touch those either. When merging I take the maximum of both ends, because the new one can lie completely inside the old one. Sorting is n log n, the pass n."
  - q: The fewest intervals to remove so that none overlap?
    level: intermediate
    a: "That's the same as keeping as many as possible. I sort by end and always keep the next one that begins after the last end kept. The one that ends earliest leaves the most space for the others. The answer is n minus those kept. Sorting by start would also be possible, but then on a conflict I'd have to throw out the one that ends later."
---
A community hall in Pune. The bookings in the register, sorted already: `[1,3] [2,6] [8,10] [9,12] [15,18]`. When's the hall occupied?

1 to 3 and 2 to 6 overlap: **1 to 6**. And so on. For the caretaker, only the connected blocks matter.

:::slides
title: Merging
frames:
  - {title: "First block", step: 2, text: "1 to 3."}
  - {title: "2 ≤ 3: extend", step: 3, text: "Now 1 to 6."}
  - {title: "8 > 6: new block", step: 4, text: "A gap in between."}
  - {title: "9 ≤ 10: extend", step: 5, text: "8 to 12."}
  - {title: "15 > 12: new block", step: 6, text: "Finished: three blocks."}
:::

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

Why is it enough to look at the **last** block? Because they're sorted by start: whoever begins after the last block begins after all of them.

:::note
kind: warning
title: max, not simply end
text: "`[1, 10]` and `[2, 5]`: the second lies completely inside the first. With `out[-1][1] = end`, the block would shrink to 5. Always test this case."
:::

## Do two overlap?

Without sorting, only two. Most people begin to list cases: left, right, inside, outside … Turn it round: when do they **not** overlap? If one is over before the other begins. So:

> They overlap when `a.start < b.end` **and** `b.start < a.end`.

One line, all cases. And the common part, if there is one: from `max` of the starts to `min` of the ends.

:::quiz
questions:
  - q: "Meeting 9–10 and meeting 10–11 in the same room. Overlap?"
    options: ["Always", "Never", "Only with two rooms", "Depends. In a calendar usually no (<), with 'merge connected times' yes (<=)"]
    answer: 4
    why: "Always ask. It's the difference between < and <=, and half of the wrong solutions are wrong only there."
  - q: "How do you find free times in the merged list?"
    options: ["Sort again", "The gaps: from the end of one block to the beginning of the next", "Search every minute", "Not possible"]
    answer: 2
    why: "Free time of several people? Put all their appointments in one list, merge, read the gaps."
:::

## Inserting one

The list is sorted already, and a new booking comes. Sort everything anew? Not necessary:

```python
def insert(intervals, new):
    out, (s, e) = [], new
    for i, (a, b) in enumerate(intervals):
        if b < s:
            out.append([a, b])                       # entirely before it
        elif a > e:
            return out + [[s, e]] + intervals[i:]    # entirely after it
        else:
            s, e = min(s, a), max(e, b)              # swallow it
    return out + [[s, e]]
```

Three phases: before, overlapping, after. O(n).

## Another question, another order

"Only one event at a time. How do I fit in **as many as possible**?"

:::compare
title: By what do you sort?
tabs:
  - label: By start ✗
    text: |
      `[1, 100] [2, 3] [4, 5]`: the first blocks everything. One rather than two.
  - label: By length ✗
    text: |
      `[1, 5] [4, 7] [6, 10]`: the shortest is in the middle, and kicks out both others.
  - label: By end ✓
    text: |
      Whoever's finished earliest leaves the most space for the rest.

      Swap argument: in any best solution, replace the first event by the one that ends earliest. It ends no later, so it still fits with all the others.
:::

:::slides
title: As many as possible
frames:
  - {title: "Always the next that ends earliest", step: 7, text: "Of the five bookings, three remain: 1–3, 8–10, 15–18."}
  - title: "How many must be cancelled?"
    text: "5 − 3 = 2. \"Remove as few as possible\" and \"keep as many as possible\" is **the same question**."
    viz:
      - {type: map, title: "result", entries: [["kept", 3], ["cancelled", 2]], tones: {kept: found}}
:::

```python
def max_events(intervals):
    kept, end = 0, float("-inf")
    for s, e in sorted(intervals, key=lambda x: x[1]):
        if s >= end:
            kept, end = kept + 1, e
    return kept
```

:::sort
prompt: By start or by end?
buckets: [By start, By end]
items:
  - {text: "When's the hall occupied?", into: By start, why: "Merge."}
  - {text: "Watch as many whole films as possible", into: By end, why: "Select."}
  - {text: "Burst balloons that hang over ranges with as few arrows as possible", into: By end, why: "Shoot at the end of the first one. It hits everybody who's begun by then."}
  - {text: "Can one person attend all appointments?", into: By start, why: "Compare each with the one before it."}
  - {text: "Cover a stretch from 0 to T with as few pieces as possible", into: By start, why: "Of all that begin by now, take the one that reaches furthest."}
:::

:::order
prompt: "A new interval task. What do you clarify first?"
items:
  - "Does touching count as overlapping?"
  - "What's wanted: blocks, a selection, or how many at the same time?"
  - "Which sorting follows from that?"
  - "What do I have to remember about what's come so far? Usually one single number"
why: "\"How many at the same time\" is the third basic question. That's the next lesson."
:::

:::video
youtube_id: 44H3cEC2fFM
title: "Merge Intervals - Sorting - Leetcode 56"
channel: NeetCode
minutes: 10
why: "Draws the intervals on a line, and discusses the case of one inside the other."
:::

:::think
prompt: |
  Two people, each with a sorted list of free times. Find all periods in which **both** have time, of at least 30 minutes. In O(n + m). Which of the two pointers do you move, and why?
answer: |
  One pointer per list. Of the two current intervals, the common part is `max(starts)` to `min(ends)`. If it's long enough, write it down.

  Then move on the one whose interval **ends earlier**. It can't have anything in common with anyone else: the next one of the other person begins even later.

  ```python
  def common(a, b, need):
      i = j = 0
      out = []
      while i < len(a) and j < len(b):
          s, e = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
          if e - s >= need:
              out.append((s, e))
          if a[i][1] < b[j][1]:
              i += 1
          else:
              j += 1
      return out
  ```

  The same reasoning as with two pointers from both ends: move the one that's **certainly** done.

  With five people: common times of the first two, then with the third … Or the next lesson: count at each moment how many have time, and look for five.

  In a real calendar, time zones come along. Convert everything to UTC **before** comparing, and only convert back to display. Otherwise, twice a year, a meeting's an hour off.
:::
