## Real costs and memory

Sort the events, then process once, keeping a counter or heap. Order ties deliberately: whether an end is handled before a start at the same instant changes the answer.

## Where it is used

Peak concurrent connections, meeting rooms, resource usage over time and billing overlapping sessions.

## A worked example

```python
def max_overlap(intervals):
    events = []
    for start, end in intervals:
        events.append((start, 1))
        events.append((end, -1))
    events.sort()                 # at equal times, -1 sorts first
    active = best = 0
    for _, change in events:
        active += change
        best = max(best, active)
    return best
```

For meetings 0–30, 5–10, 15–20 and 16–25 the running count is 1, 2, 1, 2, 3, 2, 1, 0, so three rooms are needed.

The idea is to turn a question about ranges into a question about points. Between two neighbouring events nothing changes, so only the events need examining, however far apart they are.

To assign actual rooms, keep a min-heap of end times with room numbers. Before placing a meeting, pop every room that is free by its start.

## Richer state

The counter can be replaced by something else. The skyline problem sweeps over building edges and keeps the current maximum height in a heap, recording a point whenever the maximum changes. Total area covered by rectangles sweeps over x and maintains the covered length in y. Finding the busiest minute in a log is the same as the meeting question.

When coordinates are small integers, skip sorting:

```python
diff = [0] * (limit + 1)
for start, end in intervals:
    diff[start] += 1
    diff[end] -= 1
```

A running sum of `diff` is the occupancy at each point.

## Common mistakes

- Processing a start before an end at the same time when the ranges are half-open.
- The opposite order when ranges include their end points.
- Forgetting that the difference array needs one slot beyond the last point.
- Using floating-point coordinates as array indexes.

## What interviewers probe

Say what the events are, what state you maintain and how each event changes it. That three-part description solves most sweep problems. Cost is O(n log n). Be ready for the question of data arriving out of order, for example logs from many servers: merge the sorted streams with a heap, or bucket by time and allow a lateness window before finalising a result.

This is also how you would size a connection pool from access logs, by finding the peak number of requests in flight.

## Check yourself

**How do you find the time when the peak happens?** Record the event time whenever the best value increases.

**What if the answer needed is the total busy time?** Add the gap since the previous event whenever the counter was above zero.

## Practice problems

1. **Meeting rooms II.** The minimum number of rooms.
2. **Car pooling.** A difference array over stops; fail if the load ever exceeds capacity.
3. **Corporate flight bookings.** Range additions, then a prefix sum.
4. **Maximum population year.** Births add one, deaths subtract one.
5. **Employee free time.** Sweep all intervals and report stretches where the count is zero.
6. **My calendar III.** Keep a sorted map of changes and recompute the maximum, or use a segment tree when bookings are many.
7. **Skyline.** A max-heap of active heights with lazy removal.

The difference array is the quickest to write when coordinates are bounded, say up to a thousand stops. When they are timestamps or large integers, sort the events.

Check tie handling with two intervals that touch: with half-open ranges the answer is one room, with closed ranges two. Then test one interval, identical intervals and a zero-length interval if the input permits it.

Explain the state, the events and the update before writing. Give O(n log n) for sorted events and O(n + R) for a difference array over a range of size R, and say which you chose based on R.

## Before you move on

Draw four intervals on a line, list the events under it and write the running count below each. The answer is the largest number you wrote, and the picture also shows exactly where ties matter.

## In one minute

Turn ranges into start and end events, sort them and keep a running count, settling ties deliberately.
