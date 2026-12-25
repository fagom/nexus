---
title: How many at the same time?
level: advanced
minutes: 10
summary: "Four workshops, how many rooms? Don't look at the workshops but at the moments at which something changes. Plus one, minus one, and the highest value is the answer."
outcomes:
  - Turn intervals into events, and walk through them
  - Order events that happen at the same time correctly
  - Choose between events, a heap and a difference array
key_points:
  - Between two events nothing changes. So only look at those.
  - "+1 at the start, −1 at the end. The peak of the running sum is the answer."
  - "Decide what comes first at the same moment. For rooms, first leave, then enter."
  - If you need to know which room, a heap with ends.
references:
  - {kind: article, title: "Sweep line algorithm", url: "https://en.wikipedia.org/wiki/Sweep_line_algorithm", source: Wikipedia, minutes: 6, why: "Where the name comes from: geometry. Intersections and nearest points work like this too."}
  - {kind: course, title: "Introduction to Prefix Sums", url: "https://usaco.guide/silver/prefix-sums", source: USACO Guide, minutes: 25, why: "The difference array is the close relative. If times are small numbers, it's even simpler."}
  - {kind: docs, title: "Python: heapq", url: "https://docs.python.org/3/library/heapq.html", source: Python, minutes: 8, why: "For the second way, with a heap of ends."}
interview:
  - q: Meeting Rooms II. Two ways, please.
    level: intermediate
    a: "First, events. Every start is plus one, every end minus one, sorted by time, with ends before starts at the same moment. The highest running sum is the number of rooms. Second, sort meetings by start and keep a min-heap of the ends. If the earliest end is at or before the new start, I replace it, otherwise a further room is added. The size of the heap is the answer. Both n log n. The heap can also tell me which room is free."
  - q: The peak load of a service over a year, with a billion sessions?
    level: advanced
    a: "Not sorting a billion events. The time has a fixed grid, a year has 31.5 million seconds. So a difference array with one counter per second. Per session two additions, at the end one running sum. That's 31 million numbers, about 250 megabytes, and it can be calculated in parallel, each part has its own array, and then they're added up."
---
A one-day workshop in Hyderabad, four sessions: A 0–30, B 5–10, C 15–20, D 16–25. **How many rooms do you need?**

Compare each with each? That tells you who overlaps with whom, but not how many are running **at the same time**.

Stand at the door of the building, and count. Whenever a session starts: one more. Whenever one ends: one less. **Between those moments nothing happens.** So you only have to look at eight moments, not at every minute.

:::slides
title: At the door
frames:
  - {title: "0: A starts", step: 2, text: "1"}
  - {title: "5: B starts", step: 3, text: "2"}
  - {title: "10: B ends", step: 4, text: "1. The room can be used again."}
  - {title: "15: C starts", step: 5, text: "2"}
  - {title: "16: D starts", step: 6, text: "**3. The peak.**"}
  - {title: "20, 25, 30: all end", step: 9, text: "2, 1, 0. You need three rooms."}
:::

```python
def rooms(sessions):
    events = []
    for s, e in sessions:
        events.append((s, 1))
        events.append((e, -1))
    now = peak = 0
    for _, change in sorted(events):       # −1 comes before +1 at the same time
        now += change
        peak = max(peak, now)
    return peak
```

This is called a **sweep line**: imagine a vertical line moving from left to right over the picture.

## When two things happen at once

B ends at 10, X starts at 10. Do you need a second room?

If you first count the +1, yes. If you first count the −1, no. The sorting decides that, and here by chance the right way: `(10, −1)` comes before `(10, +1)`.

:::quiz
questions:
  - q: "Hotel: arrival from 14:00, departure by 14:00 the same day. Can the room be reused?"
    options: ["Yes, so ends (−1) before starts (+1)", "No", "Only with two keys", "It doesn't matter for the count"]
    answer: 1
    why: "Half-open: from is included, to isn't."
  - q: "Visitors in a museum: \"from 10 to 12, both inclusive\". Another \"from 12 to 13\". The most at the same time?"
    options: ["1", "0", "2, at 12 o'clock both are there. So starts before ends", "3"]
    answer: 3
    why: "If the end belongs to it, the order is the other way round. Or you write the end as `end + 1`, then the usual rule fits again."
:::

:::note
kind: tip
title: Never leave it to chance
text: "Write a comment on the line with the sorting that says what comes first and why. The error only shows with equal times, and those are often missing in the test data."
:::

## Three ways to the same number

:::compare
title: Which one when?
tabs:
  - label: Events
    text: |
      Sort 2n events, add up. O(n log n).

      Very flexible: instead of ±1, you can add any number (people, megabytes, passengers).
  - label: Heap of ends
    text: |
      ```python
      import heapq

      def rooms_heap(sessions):
          ends = []
          for s, e in sorted(sessions):
              if ends and ends[0] <= s:
                  heapq.heapreplace(ends, e)     # a room's become free
              else:
                  heapq.heappush(ends, e)        # one more
          return len(ends)
      ```
      If you also want to know **which** room.
  - label: Difference array
    text: |
      If the times are small whole numbers (minutes of a day: 1,440): count directly into an array, then the running sum. O(n + T), **without sorting**.

      The metro line from "Like in a passbook".
:::

## More than counting

At every event, you may do anything:

:::cards
title: What do you remember while sweeping?
items:
  - {front: "Does the car with 4 seats ever get too full?", back: "+people on entering, −people on leaving. Never above 4?"}
  - {front: "How long is the machine idle?", back: "When the count is 0: the distance to the next event."}
  - {front: "The skyline of a city", back: "A heap with the heights of all current buildings. If the largest changes, the skyline has a corner there."}
  - {front: "Total area of overlapping rectangles", back: "The line moves over x, and at every event you know the covered length in y. Area = length × distance to the next event."}
:::

:::order
prompt: "The skyline: buildings with left edge, right edge and height."
items:
  - "Events at every left and right edge, sorted by x"
  - "Left edge: building into the heap (largest height on top)"
  - "Throw away top ones that are already over"
  - "If the largest height has changed, write down a corner"
why: "The heap again with lazy deletion: whoever's over is only removed when it gets to the top."
:::

```python
def skyline(buildings):                        # (left, right, height)
    events = sorted([(l, -h, r) for l, r, h in buildings] + [(r, 0, 0) for _, r, _ in buildings])
    out, heap = [], [(0, float("inf"))]        # the ground
    for x, neg_h, r in events:
        while heap[0][1] <= x:
            heapq.heappop(heap)
        if neg_h:
            heapq.heappush(heap, (neg_h, r))
        h = -heap[0][0]
        if not out or out[-1][1] != h:
            out.append((x, h))
    return out
```

(The `-h` in the events makes higher ones come first at the same x. Otherwise a corner would be reported that's immediately covered.)

:::sort
prompt: What do you use?
buckets: [Events, Difference array, Merging is enough]
items:
  - {text: "Highest number of simultaneous calls, times to the millisecond, 1 million calls", into: Events, why: "A day has 86 million milliseconds, sorting 2 million events is cheaper."}
  - {text: "Occupancy per minute over a day, 50 million visits", into: Difference array, why: "1,440 counters, two additions per visit."}
  - {text: "From when to when was at least one person there?", into: Merging is enough, why: "Not how many, only whether."}
:::

:::video
youtube_id: FdzJmTCVyJU
title: "Meeting Rooms II - Leetcode 253 - Python"
channel: NeetCode
minutes: 12
why: "Sorts starts and ends separately, and walks with two pointers. A nice variant of the same thing."
:::

:::think
prompt: |
  You have the log of a payment service: for each request start time and duration. Someone asks: "At which moment were most requests in progress, and **which ones**?" There are 200 million. How do you find the moment, and how do you then get the list without storing it all the time?
answer: |
  **Moment first, list second.**

  1. **Rough.** Difference array per second: 86,400 counters for a day. One pass over the log. Take the seconds with the highest values. Careful: per second, someone who's gone at 10.1 and one who came at 10.9 count together. So the value's an **upper limit**.
  2. **Exact.** For the best second (and all others whose upper limit is above the best exact value found so far), collect only the events in it, sort, and sweep with a starting count of those already running. This gives the exact moment t.
  3. **The list.** One more pass: all with `start ≤ t < start + duration`. That's only as many as the peak is high.

  Three passes over the file, but hardly any memory. In a database:

  ```sql
  SELECT * FROM requests
  WHERE started_at <= :t AND started_at + duration > :t;
  ```

  The pattern "**first find the place cheaply, then collect the details there**" helps with every large amount of data. If you kept the current set at every event and copied it at each new peak, you'd copy it thousands of times on the way up.

  And a practical question: is the peak even the cause? Often many are running *because* something got slow. So look at the duration in this moment as well.
:::
