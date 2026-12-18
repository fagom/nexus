## 1
### How many rooms does the conference need?

You are organising a one-day workshop in Hyderabad. Four sessions are planned, each with a start and an end time (in minutes from the start of the day):

```
session A:  0 – 30
session B:  5 – 10
session C:  15 – 20
session D:  16 – 25
```

Each session needs its own room while it runs. **What's the smallest number of rooms that lets every session happen?** (This is the famous "Meeting Rooms II" problem.)

Think about it by eye. At time 7, sessions A and B are both running: two rooms. At time 17, A, C and D are all running: **three rooms**. Is there a moment with four? No. So the answer is **3**.

### Why checking pairs is the wrong way

One could check every pair of sessions for overlap, and try to figure out the maximum group that all overlap. That's O(n²) or worse and messy. A cleaner picture: the number of rooms needed is simply **the largest number of sessions running at the same instant.** So what we need is a way to find the busiest moment.

### The sweep-line idea

Imagine a vertical line sweeping from left to right along the timeline. As it moves, it passes **events**:

- When it crosses a session's **start**, one more session is running: **+1**
- When it crosses a session's **end**, one fewer is running: **−1**

Keep a running count. **The largest value the count ever reaches is the answer.** The caption: *"Turn each meeting into a +1 at its start and a −1 at its end, sort by time, and sweep."*

```
time →   0    5    10   15  16   20   25   30
event:  +A   +B   −B   +C  +D   −C   −D   −A
count:   1    2    1    2   3    2    1    0
                                ↑ the peak is 3
```

### Building the events

For every session, create two events: `(start, +1)` and `(end, −1)`. Then **sort all the events by time**:

```
from the 4 sessions:   (0,+1) (30,−1) (5,+1) (10,−1) (15,+1) (20,−1) (16,+1) (25,−1)
sorted by time:        (0,+1) (5,+1) (10,−1) (15,+1) (16,+1) (20,−1) (25,−1) (30,−1)
```

That is the events array in the picture: `+0 +5 −10 +15 +16 −20 −25 −30`.

### The code

```python
def min_rooms(meetings):
    events = []
    for start, end in meetings:
        events.append((start, 1))
        events.append((end, -1))
    events.sort()                          # by time; at equal times, −1 sorts before +1
    running = peak = 0
    for time, delta in events:
        running += delta
        peak = max(peak, running)
    return peak

min_rooms([(0, 30), (5, 10), (15, 20), (16, 25)])      # 3
```

### The tie-break detail

When one session ends at time 10 and another starts at 10, do we need two rooms? Normally **no**: the first room is free just as the second begins. So at equal times, the **end (−1) must come before the start (+1)**. Python's tuple sort does this for us: `(10, -1)` sorts before `(10, 1)` since −1 < 1. If the problem says back-to-back meetings still conflict, flip the order. As with merge intervals, **ask**.

### The cost

```
creating 2n events:   O(n)
sorting them:         O(n log n)
the sweep:            O(n)

time    O(n log n)
space   O(n)       the events list
```

### A second solution: a min-heap

Another popular approach sorts meetings by start and keeps a **min-heap of end times**, the rooms in use:

```python
import heapq

def min_rooms_heap(meetings):
    meetings.sort()                         # by start
    ends = []                               # min-heap of end times of rooms in use
    for start, end in meetings:
        if ends and ends[0] <= start:
            heapq.heapreplace(ends, end)    # reuse the room that frees up soonest
        else:
            heapq.heappush(ends, end)       # need a new room
    return len(ends)
```

Same O(n log n). The sweep line is simpler to reason about and generalises to many problems; the heap shows which room is reused. Know both.

### Reading the diagram

A single list titled *meetings*: `0-30`, `5-10`, `15-20`, `16-25`, with no indices shown. **No sweeping has started.** Before the next step, sketch a timeline and draw the four bars. Mark the instant where the most bars overlap.

### What an interviewer will push on

*"Minimum number of meeting rooms."* "Create a +1 event at each start and a −1 event at each end, sort by time with ends before starts at ties, then sweep, keeping a running count. The maximum count is the number of rooms. It's O(n log n)."

*"How would you do it with a heap?"* "Sort meetings by start and keep a min-heap of end times. If the earliest-ending room is free by the next meeting's start, reuse it; otherwise add a room. The heap's final size is the answer."

> **New words**
> - **Sweep line:** an imaginary line moving across a timeline, processing events in order.
> - **Event:** a point in time where something changes (a start or an end).
> - **Running count:** the number of items active at the current moment.
> - **Peak:** the largest value the running count reaches.
> - **Tie-break:** the rule for ordering events that happen at the same time.

### Check yourself

**1. How many rooms do these four sessions need, and when is the peak?**
Three, around times 16 to 20, when A, C and D all run.

**2. Why must an end at time 10 sort before a start at time 10?**
The room frees up at the moment the next meeting begins, so no extra room is needed.

## 2
### t = 0: the first session starts

The sorted events array: `+0 +5 −10 +15 +16 −20 −25 −30`. The sweep pointer `t` begins at index 0: the event **+0**.

```
event (0, +1):   running = 0 + 1 = 1
peak = max(0, 1) = 1
```

The caption: *"Peak so far **1**."* The picture shows the events array with the pointer `t` at index 0 (tinted found), and a small table *state* with two rows: `running 1`, `rooms needed 1`.

```
events:   +0   +5   −10  +15  +16  −20  −25  −30
           ▲
           t

state:    running = 1      rooms needed (peak) = 1
```

### Two values, two meanings

- **running:** how many sessions are on *right now*
- **rooms needed:** the **largest** running value seen so far

They differ once sessions begin to end. Running can go down; the peak never does. The answer is the peak at the very end, not the running count at the end (which is always 0).

### Why only one event per step

Each event changes the count by exactly one, so the sweep is a simple loop: apply the delta, update the peak. There's no inner loop and no comparison between sessions. The whole difficulty of "which sessions overlap" is replaced by "sort, then count".

### Why this beats checking pairs

Pairwise: with 4 sessions there are 6 pairs, with 1,000 sessions about half a million. The sweep sorts 2,000 events and does a single pass. For 10⁵ sessions: 2 × 10⁵ events, sorted in a fraction of a second, against five billion pairs.

### A different question, same tool: maximum overlap time

If asked *"at what time are the most sessions running?"*, record the time at which the peak is first reached:

```python
def busiest_time(meetings):
    events = sorted([(s, 1) for s, e in meetings] + [(e, -1) for s, e in meetings])
    running = peak = 0
    peak_time = None
    for time, delta in events:
        running += delta
        if running > peak:
            peak, peak_time = running, time
    return peak_time, peak

busiest_time([(0,30),(5,10),(15,20),(16,25)])      # (16, 3)
```

The answer is time 16, with 3 sessions running.

### Trace table

```
 t │ event │ running │ peak
───┼───────┼─────────┼──────
 0 │  +0   │    1    │  1
```

### Reading the diagram

The pointer `t` is on the first event, `+0`, tinted found. The state box shows `running = 1` and `rooms needed = 1`. **The first session has started.** Predict the next event, `+5`: what will `running` be?

### What an interviewer will push on

*"What's the difference between the running count and the peak?"* "The running count is how many are active at the current moment and can fall; the peak is the largest it has ever been, and it's the number of rooms needed."

*"How would you find when the busiest moment is?"* "Track the time at which the running count first exceeds the previous peak."

> **New words**
> - **Delta:** the change an event makes to the count (+1 or −1).

### Check yourself

**1. After the first event, what are `running` and the peak?**
Both are 1.

**2. Why is the final running count not the answer?**
It always returns to 0 once every session has ended. The answer is the peak.

## 3
### t = 5: a second session starts

The next event is **+5**: session B begins while A is still on.

```
event (5, +1):   running = 1 + 1 = 2
peak = max(1, 2) = 2
```

The caption: *"Peak so far **2**."* The picture shows `t` at index 1 (tinted found), with the state showing `running 2` and `rooms needed 2`.

```
timeline:    0 ─────────────────────────────── 30     A
                  5 ─── 10                            B
count:       1    2
```

### The overlap becomes a count

At time 5, both A (0–30) and B (5–10) are active. The count of 2 means: *two rooms are in use at this moment.* We have found, in one subtraction-free step, what the pairwise comparison of A and B would have told us.

### Why overlapping starts always raise the count

Each start event adds one. Whether the new session overlaps one or many of the running ones, the count rises by one, and the count is the total number overlapping at this instant. That's why we never need to ask *which* sessions overlap, only *how many*.

### Counting intervals covering a point

The sweep line answers this general question: **how many intervals cover a given point?** After sorting the events, the running count just after processing all events at or before time `t` is the number of intervals covering `t` (with half-open conventions). A related classic is **range addition**:

```python
def get_modified_array(length, updates):          # updates: (start, end, inc), end inclusive
    diff = [0] * (length + 1)
    for s, e, inc in updates:
        diff[s] += inc                            # +inc at the start
        diff[e + 1] -= inc                        # −inc just after the end
    out, running = [], 0
    for i in range(length):
        running += diff[i]
        out.append(running)
    return out

get_modified_array(5, [(1, 3, 2), (2, 4, 3), (0, 2, -2)])
# [-2, 0, 3, 5, 3]
```

This is a **difference array**: the sweep line on integer positions without a sort. It turns "add a value to every cell in a range" from O(range) into O(1) per update, with one O(n) pass at the end.

### Trace table

```
 t │ event │ running │ peak
───┼───────┼─────────┼──────
 0 │  +0   │    1    │  1
 1 │  +5   │    2    │  2
```

### Reading the diagram

The pointer `t` is on `+5`, tinted found. The state box shows `running 2` and `rooms needed 2`. **Two sessions are on at once.** Predict the next event, `−10`: will running go up or down, and will the peak change?

### What an interviewer will push on

*"How would you add a value to every element of many ranges efficiently?"* "Use a difference array: add the value at the start index and subtract it just after the end index, for each update. A single prefix-sum pass then gives the final array. Each update is O(1)."

> **New words**
> - **Difference array:** an array of changes whose running total gives the final values.
> - **Range update:** adding a value to every position in a range.

### Check yourself

**1. After `+5`, what are `running` and the peak?**
Both are 2.

**2. What does a difference array replace?**
Adding a value to every cell of a range one by one, which costs O(range) per update.

## 4
### t = 10: a session ends

The next event is **−10**: session B ends.

```
event (10, −1):   running = 2 − 1 = 1
peak = max(2, 1) = 2         (the peak doesn't fall)
```

The caption: *"Peak so far **2**."* The picture shows `t` at index 2, the cell tinted **dim** (an end event), and the state showing `running 1` and `rooms needed 2`.

```
timeline:    0 ─────────────────────────────── 30     A
                  5 ─── 10                            B  (ends)
count:       1    2     1
```

### Running drops, the peak stays

This is the first time the two numbers differ: `running = 1`, `rooms needed = 2`. The peak is a **high-water mark**: it records the busiest moment and doesn't go down. By the end, `running` returns to 0, while the peak holds the answer.

### Why the dim colour

In the pictures, **found** (green) marks a start event that raised the count, and **dim** (grey) marks an end event that lowered it. So you can read the events array like a story: green, green, grey, green, green, grey, grey, grey.

### What if two events share a time?

Suppose session B had been `[5, 10]` and another session E began at exactly 10. Events at time 10: `(10, −1)` and `(10, +1)`. With the sort putting `−1` first, running drops to 1 and then rises to 2: the peak stays at 2, and B's room is reused. If sorted the other way (`+1` first), running would rise to 3 first, wrongly reporting 3 rooms. **The tie-break rule decides the answer in boundary cases.**

```
(10, −1) before (10, +1):   2 → 1 → 2     peak 2    ✓ back-to-back is fine
(10, +1) before (10, −1):   2 → 3 → 2     peak 3    ✗ wrongly counts overlap
```

### Trace table

```
 t │ event │ running │ peak
───┼───────┼─────────┼──────
 0 │  +0   │    1    │  1
 1 │  +5   │    2    │  2
 2 │  −10  │    1    │  2
```

### Reading the diagram

The pointer `t` is on `−10`, a dim cell. The state box shows `running 1` but `rooms needed 2`. **The running count dipped, the peak stays.** Predict the next event, `+15`: what are the new running and peak values?

### What an interviewer will push on

*"How do you handle meetings that end at the exact moment another starts?"* "By the order of events at the same time. To allow back-to-back meetings, process the end (−1) before the start (+1) so the room is reused. Tuple sorting on (time, delta) does this because −1 < +1."

> **New words**
> - **High-water mark:** the maximum value reached so far, which never decreases.

### Check yourself

**1. After `−10`, what are `running` and the peak?**
Running is 1, and the peak stays at 2.

**2. What goes wrong if the start sorts before the end at the same time?**
A back-to-back pair would be counted as overlapping, inflating the room count by one.

## 5
### t = 15: another start

The next event is **+15**: session C begins.

```
event (15, +1):   running = 1 + 1 = 2
peak = max(2, 2) = 2
```

The caption: *"Peak so far **2**."* The picture shows `t` at index 3 (found), with `running 2` and `rooms needed 2`.

```
timeline:    0 ─────────────────────────────────────── 30    A
                           15 ─── 20                         C
count:       ... 1                2
```

### A fresh pair

Sessions A (0–30) and C (15–20) now overlap, so two rooms again. This is the same count as the earlier pair (A and B), so the peak doesn't change: it ties at 2. A **tie doesn't raise the peak.**

### Reusing a room

Notice: session B ended at 10, freeing its room. Session C now takes a room, and we **don't** need a third room. The sweep line captures this reuse automatically: the −1 at time 10 gave the room back, and the +1 at time 15 uses it. That's more elegant than assigning rooms by hand.

### Which room, if asked?

The sweep gives the **number** of rooms, not an assignment. If the problem asks to assign meetings to rooms (e.g. "which room does each meeting use?"), the heap solution handles it: store `(end_time, room_id)` in the heap, and pop the room that frees up first:

```python
import heapq

def assign_rooms(meetings):
    order = sorted(range(len(meetings)), key=lambda i: meetings[i][0])
    free = []                       # min-heap of room ids available
    busy = []                       # min-heap of (end_time, room_id)
    next_room = 0
    answer = [0] * len(meetings)
    for i in order:
        start, end = meetings[i]
        while busy and busy[0][0] <= start:
            _, room = heapq.heappop(busy)
            heapq.heappush(free, room)
        if free:
            room = heapq.heappop(free)
        else:
            room, next_room = next_room, next_room + 1
        answer[i] = room
        heapq.heappush(busy, (end, room))
    return answer
```

It is the same idea made concrete. Mention it if asked, but the count-only sweep is what the usual question needs.

### Trace table

```
 t │ event │ running │ peak
───┼───────┼─────────┼──────
 1 │  +5   │    2    │  2
 2 │  −10  │    1    │  2
 3 │  +15  │    2    │  2
```

### Reading the diagram

The pointer `t` is on `+15`, tinted found, with `running 2` and `rooms needed 2`. **The room freed at time 10 is being reused.** Predict the next event, `+16`: running goes where, and does the peak move?

### What an interviewer will push on

*"How would you assign a room number to each meeting?"* "Sort meetings by start and keep a heap of free room numbers and a heap of (end time, room) for busy rooms. Before placing a meeting, release every room whose end time is at or before its start, then take the smallest free room or open a new one."

> **New words**
> - **Room assignment:** deciding which specific room each meeting uses.

### Check yourself

**1. Why doesn't the peak change at `+15`?**
Running is 2, equal to the current peak, so it only ties.

**2. How does the sweep model room reuse?**
An end event subtracts one, freeing capacity that a later start event then uses.

## 6
### t = 16: the peak

The next event is **+16**: session D begins, while A and C are still running.

```
event (16, +1):   running = 2 + 1 = 3
peak = max(2, 3) = 3
```

The caption: *"Peak so far **3**."* The picture shows `t` at index 4 (found), with `running 3` and `rooms needed 3`.

```
timeline:    0 ───────────────────────────────────────────── 30    A
                          15 ─── 20                                C
                              16 ─────── 25                        D
count:                    2    3
```

### The busiest moment

At time 16, three sessions are running together: A (0–30), C (15–20) and D (16–25). **This is the answer: 3 rooms.** From time 16 to 20, all three overlap, until C ends at 20. We have found the high point.

### Why we can stop caring about it afterwards

The peak is **3**, and no more starts occur after 16. The remaining events are all ends, so the count can only go down. We still process them (to complete the loop), but the answer is fixed. An early-exit optimisation is possible only if you know no more starts follow, which isn't generally worth coding.

### Verifying by hand

A good habit: check the sweep against a direct count at a few times.

```
at time 7:   A (0–30) yes, B (5–10) yes, C no, D no   → 2
at time 12:  A yes, others no                          → 1
at time 17:  A, C (15–20), D (16–25) yes               → 3   ✓
at time 22:  A, D yes, C ended                         → 2
at time 28:  A only                                    → 1
```

The maximum is 3. ✓

### A non-trivial pitfall: sorting the meetings instead of events

Some people try: sort meetings by start, and for each count how many earlier ones are still running. That's O(n²). The sweep's trick is to **separate** the starts from the ends, so a single sorted pass does it.

### Trace table

```
 t │ event │ running │ peak
───┼───────┼─────────┼──────
 2 │  −10  │    1    │  2
 3 │  +15  │    2    │  2
 4 │  +16  │    3    │  3
```

### Reading the diagram

The pointer `t` is on `+16`, tinted found, and the state shows `running 3` and `rooms needed 3`. **This is the highest the count will go.** Say which three sessions are running at this moment, and predict what the next event, `−20`, does to each number.

### What an interviewer will push on

*"How would you verify the sweep result?"* "Count the active meetings directly at several times and check that the maximum matches. For a stronger check, compare against a brute force over all distinct start times on random inputs."

> **New words**
> - **Brute force (check):** a slow, obviously correct method used to test a faster one.

### Check yourself

**1. Which three sessions are running at time 16?**
A, C and D.

**2. Why is the peak final from here on?**
Only end events remain, which can lower the running count but never raise it.

## 7
### t = 20: C ends

The next event is **−20**: session C finishes.

```
event (20, −1):   running = 3 − 1 = 2
peak = 3
```

The caption: *"Peak so far **3**."* The picture shows `t` at index 5, the cell tinted dim, with `running 2` and `rooms needed 3`.

### Running falls

Two sessions remain: A (until 30) and D (until 25). The room C used is free again. The peak is untouched at 3.

### From rooms to other resources

The sweep line answers any question of the form *"how many things overlap at once?"*

| Domain | The "meeting" | The question |
|---|---|---|
| Conference | A session | Rooms needed |
| Servers | A request, from arrival to completion | Peak concurrent connections |
| Airport | A plane, from landing to departure | Gates needed |
| Hospital | A patient's stay | Beds needed |
| Event streaming | A user session | Peak concurrent users |
| Calendar | A booking | Is there a double-booking? |
| Capacity planning | A job's start/end | Peak CPU, with weights in place of ±1 |

When each interval has a **weight** (say, a job needing 4 CPUs), use the weight in place of `±1`: `(start, +w)` and `(end, −w)`. The running sum is the load, and the peak is the capacity you need. That's the **"car pooling"** problem: *can a car with capacity C carry all trips?* Answer: the peak load ≤ C.

```python
def car_pooling(trips, capacity):               # trips: (passengers, start, end)
    events = []
    for n, s, e in trips:
        events.append((s, n))
        events.append((e, -n))
    events.sort()                               # at equal times, drop-offs (negative) first
    load = 0
    for _, delta in events:
        load += delta
        if load > capacity:
            return False
    return True
```

### Trace table

```
 t │ event │ running │ peak
───┼───────┼─────────┼──────
 3 │  +15  │    2    │  2
 4 │  +16  │    3    │  3
 5 │  −20  │    2    │  3
```

### Reading the diagram

The pointer `t` is on `−20`, a dim cell, and the state shows `running 2` and `rooms needed 3`. **Session C is over.** Predict the last three events: `−25`, `−30` and where the running count ends.

### What an interviewer will push on

*"Car pooling: can a car with capacity C complete all trips?"* "Use a weighted sweep: add the passenger count at each pickup and subtract it at each drop-off, with drop-offs ordered before pickups at equal times. If the running load ever exceeds C, return False."

*"What other problems does the sweep line solve?"* "Anything about the number or total weight of intervals active at once: peak concurrent users, gates or beds needed, double-booking detection, and the skyline problem with a heap of active heights."

> **New words**
> - **Weighted sweep:** using each interval's weight as the event delta, instead of one.
> - **Concurrency:** the number of things happening at the same time.

### Check yourself

**1. What are `running` and the peak after `−20`?**
Running is 2, and the peak is still 3.

**2. How do you adapt the sweep when intervals have weights?**
Use the weight as the delta at the start and its negative at the end, and compare the running sum with the limit.

## 8
### t = 25: D ends

The next event is **−25**: session D finishes.

```
event (25, −1):   running = 2 − 1 = 1
peak = 3
```

The caption: *"Peak so far **3**."* The picture shows `t` at index 6, dim, with `running 1` and `rooms needed 3`.

### Only A is left

Session A (0–30) is the only one still running. The hall's busy period is nearly over.

### The skyline, a harder cousin

The **skyline problem** is the classic follow-up. Given buildings as `(left, right, height)`, output the outline you'd see against the sky. It's a sweep line with one extra tool: instead of a counter, keep a **max-heap of the active heights**:

```
sort events by x-position:   building starts (add its height) and ends (remove its height)
sweep:   after each x, the skyline height = the largest height in the heap (0 if empty)
         whenever that height changes, record a key point (x, new height)
```

```python
import heapq

def get_skyline(buildings):
    events = sorted([(l, -h, r) for l, r, h in buildings] +   # start: negative height sorts first
                    [(r, 0, 0) for _, r, _ in buildings])
    result = [[0, 0]]
    heap = [(0, float("inf"))]                  # (−height, end), a max-heap on height
    for x, neg_h, r in events:
        while heap[0][1] <= x:                  # lazily drop buildings that have ended
            heapq.heappop(heap)
        if neg_h:
            heapq.heappush(heap, (neg_h, r))
        height = -heap[0][0]
        if result[-1][1] != height:
            result.append([x, height])
    return result[1:]
```

You don't need to memorise it. The idea to carry: **the running state of the sweep can be richer than a count**: a max-heap of heights here, a set, a map, a pair of values. The count is the simplest case.

### Why the heap lazily drops ended buildings

A heap can't remove an arbitrary item cheaply, so ended buildings stay in it until they reach the top. Then we check whether their end is ≤ the current x and pop them. It's the same **lazy deletion** trick we saw in Dijkstra, where stale heap entries were skipped on the way out.

### Trace table

```
 t │ event │ running │ peak
───┼───────┼─────────┼──────
 4 │  +16  │    3    │  3
 5 │  −20  │    2    │  3
 6 │  −25  │    1    │  3
```

### Reading the diagram

The pointer `t` is on `−25`, dim, with `running 1` and `rooms needed 3`. **One session remains.** Predict the final event, `−30`, and what the state will read at the very end.

### What an interviewer will push on

*"Describe how the skyline problem uses a sweep line."* "Events are building edges sorted by x. I keep a max-heap of heights of the buildings currently active, dropping ended ones lazily when they reach the top. After each position, the skyline height is the top of the heap, and whenever it changes I record a key point."

*"What is lazy deletion?"* "Leaving stale entries in a heap and discarding them only when they reach the top, because removing an arbitrary element is expensive."

> **New words**
> - **Skyline problem:** computing the outline formed by overlapping rectangles.
> - **Lazy deletion:** removing an item only when it surfaces at the top.
> - **Key point:** a position where the skyline height changes.

### Check yourself

**1. After `−25`, what are `running` and the peak?**
Running is 1, and the peak is 3.

**2. What richer state does the skyline sweep keep?**
A max-heap of the heights of the buildings currently active.

## 9
### t = 30: the end

The last event is **−30**: session A ends.

```
event (30, −1):   running = 1 − 1 = 0
peak = 3
```

The caption: *"Peak so far **3**."* The picture shows `t` at index 7, dim, with `running 0` and `rooms needed 3`.

### The answer: 3 rooms

The loop is over. `running` is 0, as it must be once every session has ended (each +1 had its −1). The peak is **3**: the number of rooms needed.

### The full run

```
 t │ event │ running │ peak
───┼───────┼─────────┼──────
 0 │  +0   │    1    │  1
 1 │  +5   │    2    │  2
 2 │  −10  │    1    │  2
 3 │  +15  │    2    │  2
 4 │  +16  │    3    │  3
 5 │  −20  │    2    │  3
 6 │  −25  │    1    │  3
 7 │  −30  │    0    │  3
```

Eight events for four sessions, one pass.

### A useful self-check: running ends at zero

If `running` isn't 0 at the end, something is wrong: a missing end event, or a start with no end. Add `assert running == 0` while testing.

### Choosing between the approaches

| | Sweep line | Min-heap of ends | Sort starts and ends separately |
|---|---|---|---|
| Idea | ±1 events, sorted | Rooms as a heap of end times | Two sorted lists and two pointers |
| Time | O(n log n) | O(n log n) | O(n log n) |
| Space | O(n) | O(n) | O(n) |
| Gives peak count | yes | yes | yes |
| Gives room assignment | no | yes | no |
| Handles weights | yes | harder | yes |
| Generalises (skyline, load) | yes | less so | less so |

The third approach is a neat trick: sort the starts and the ends separately, then use two pointers. If the next start is before the next end, a room is added; otherwise a room is freed:

```python
def min_rooms_two_lists(meetings):
    starts = sorted(s for s, e in meetings)
    ends = sorted(e for s, e in meetings)
    rooms = peak = e_ptr = 0
    for s in starts:
        if s < ends[e_ptr]:
            rooms += 1                          # a start before any end: need a room
        else:
            e_ptr += 1                          # an end came first: reuse that room
        peak = max(peak, rooms)
    return peak
```

It doesn't need the pairs to stay matched, since only counts matter.

### The whole answer, in one minute

> "The number of rooms needed is the maximum number of meetings running at once. I turn each meeting into two events, +1 at its start and −1 at its end, sort all events by time with ends before starts at equal times so back-to-back meetings share a room, and sweep, keeping a running count and its maximum. For `0–30, 5–10, 15–20, 16–25` the count goes 1, 2, 1, 2, 3, 2, 1, 0, so the peak, and the answer, is 3. It's O(n log n) for the sort and O(n) space. The same sweep handles weighted loads like car pooling, difference arrays for range updates, and with a heap as the state, the skyline problem. If I needed which room each meeting uses, I'd use a heap of end times."

### Reading the diagram

The pointer `t` is on the last event, `−30`, a dim cell, with `running 0` and `rooms needed 3`. **Every session has ended and the peak is the answer.** Compare the final state with the first one (`running 1`, `rooms needed 1`) and say how many events raised the peak.

### What an interviewer will push on

*"What are the time and space complexities of the sweep line?"* "O(n log n) time, dominated by sorting 2n events, and O(n) space for the events. The sweep itself is a linear pass."

*"How would you sanity-check your code?"* "The running count must be zero at the end, because each start has an end. I'd also test back-to-back meetings, identical meetings and a single meeting, and compare with a brute force on random small inputs."

*"Compare the sweep and the heap solution."* "Both are O(n log n). The sweep only counts and generalises to weights and other states; the heap can also say which room each meeting uses."

> **New words**
> - **Two-pointer (over sorted starts and ends):** walking two sorted lists together to count concurrency.
> - **Concurrent:** happening at the same time.

### Check yourself

**1. How many events raised the peak?**
Three: `+0` (to 1), `+5` (to 2) and `+16` (to 3).

**2. What should `running` equal after the last event?**
Zero, since every start has a matching end.

**3. Name two problems, besides meeting rooms, that use the sweep line.**
Car pooling (a weighted sweep) and the skyline problem (a sweep with a max-heap of active heights).
