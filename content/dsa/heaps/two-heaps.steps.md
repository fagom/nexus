## 1
### The median of a stream

A pricing dashboard at an Indian e-commerce company watches the price of every order as it arrives, and wants to display the **median** price at all times: the middle value if the prices were sorted. The median is liked more than the average because a single ₹5,00,000 outlier doesn't drag it around.

```
prices so far:   5, 15, 1, 3, 8
sorted:          1, 3, 5, 8, 15
median:          5               the middle one
```

With an even count the median is the average of the two middle values: for `1, 3, 5, 15` it is `(3 + 5) / 2 = 4`.

New prices keep arriving, and after every one the dashboard must show the new median. How do we do this fast?

### The direct approaches

| Approach | Cost per new item | Why |
|---|---|---|
| Keep an unsorted list, sort when asked | O(n log n) | Sort every time |
| Keep a sorted list, insert with `bisect.insort` | O(n) | Finding the place is cheap, but shifting is O(n) |
| Keep a sorted list, read the middle | O(1) to read | |
| **Two heaps** | **O(log n)** | Each add touches a heap, and the median is read from the roots |

The sorted list costs O(n) to insert because later elements shift. For a million orders that adds up. We want O(log n).

### The key insight

To read the median, we don't need the whole sorted order. We only need **the middle one or two** values. Imagine the sorted numbers cut into two halves:

```
lower half:   1   3   5            upper half:   8   15
              ↑ the biggest of the                ↑ the smallest of the
                lower half                          upper half
```

The median lives at the **boundary** between the halves: the largest of the lower half, and the smallest of the upper half. We don't need the order *inside* either half, only what's at the edge of each.

Which structure gives you the largest item quickly? A **max-heap.** And the smallest? A **min-heap.** So:

> **Keep the lower half in a max-heap and the upper half in a min-heap. The median is at their roots.**

```
   lower half (max-heap)          upper half (min-heap)
       root = largest                 root = smallest
          ↓                                ↓
        [ 5 ]  ← the boundary →         [ 8 ]
        3   1                             15
```

### Why two heaps work

A heap tells us its extreme in O(1), and maintaining it costs O(log n) per change. Two heaps facing each other at the boundary give us both middle candidates instantly. And nothing inside the halves needs sorting.

### The balance rule

The heaps must stay **balanced** in size so that the roots are the true middle:

```
the lower half has the same number of items as the upper half,
or exactly ONE more
```

Why allow one more in the lower half? So that for an **odd** count, the median is simply the root of the lower half (the extra item). For an **even** count, the two roots are the two middle values, and the median is their average.

```
count 5:  lower has 3, upper has 2    median = lower's root
count 4:  lower has 2, upper has 2    median = (lower's root + upper's root) / 2
```

### The order rule

Also, **everything in the lower half must be ≤ everything in the upper half.** Otherwise the roots aren't the middle. We have to maintain this when adding.

### The add procedure

A pattern that keeps both rules without many `if`s, which the caption describes: *push into the lower half, move its largest to the upper half, then rebalance so the lower half is never smaller.*

```
1. push x into the lower half (the max-heap)
2. take the largest of the lower half and move it into the upper half
3. if the upper half now has MORE items than the lower, move its smallest back
```

Step 1 and 2 together guarantee that the **order rule** holds: the new value passes through the lower half, and its largest element, which may or may not be x, is handed up. So everything in the lower half is ≤ the thing we just gave to the upper half. Step 3 restores the **size rule**.

### The code

Python has only a min-heap, so the lower half stores negated values:

```python
import heapq

class MedianFinder:
    def __init__(self):
        self.lo = []      # max-heap by storing negatives: the lower half
        self.hi = []      # min-heap: the upper half

    def add(self, x):
        heapq.heappush(self.lo, -x)
        heapq.heappush(self.hi, -heapq.heappop(self.lo))
        if len(self.hi) > len(self.lo):
            heapq.heappush(self.lo, -heapq.heappop(self.hi))

    def median(self):
        if len(self.lo) > len(self.hi):
            return -self.lo[0]
        return (-self.lo[0] + self.hi[0]) / 2
```

### The cost

```
add:      up to three heap operations, each O(log n)      →  O(log n)
median:   reads at most two roots                          →  O(1)
space:    O(n)   all numbers are kept (in the two heaps)
```

For a million prices, each add costs about 60 elementary steps, against up to a million for a sorted-list shift.

### Reading the diagram

Two empty rows are shown: *lower (max at front)* and *upper (min at front)*. **The front of each row is the heap's root**, the value closest to the middle of the data. Before the next step, work out the five medians for the stream `5, 15, 1, 3, 8` by sorting after each arrival, so that you can check the heaps against them.

### What an interviewer will push on

*"Find the median of a data stream."* "Keep the lower half in a max-heap and the upper half in a min-heap, balanced so the lower has the same number of items or one more. The median is the lower's root, or the average of the two roots. Each add is O(log n) and the median is O(1)."

*"Why not just keep a sorted list?"* "Insertion into a sorted list shifts elements, which is O(n). Heaps give O(log n) and I only ever need the two middle values."

> **New words**
> - **Median:** the middle value of sorted data, or the average of the two middle values.
> - **Max-heap / min-heap:** heaps whose root is the largest / smallest.
> - **Balanced (here):** the two heaps have the same size, or the lower has one more.

### Check yourself

**1. What is the median of `[7, 1, 3, 9]`?**
Sorted it is `[1, 3, 7, 9]`, so the median is `(3 + 7) / 2 = 5`.

**2. Why is the lower half a max-heap?**
We need the largest of the lower half, the value at the boundary, and a max-heap gives that at its root.

## 2
### Add 5: the first value

The first price is **5.** Both heaps are empty.

### The steps

```
1. push 5 into lower (max-heap)           lower = {5}        upper = {}
2. move lower's largest (5) to upper      lower = {}         upper = {5}
3. upper (1 item) > lower (0 items)?      yes, so move upper's smallest back
                                          lower = {5}        upper = {}
```

It looks as if we've walked in a circle, and for the first item we have: the 5 went down, up and down again. But the **procedure** didn't need to special-case the empty state. Same three moves for every item.

```
lower (max at front):   [5]
upper (min at front):   []
state:                  median = 5
```

### The median

With one item, the count is odd, the lower half has one more item than the upper, and the median is the root of the lower half: **5.** The state box in the picture shows `median: 5`.

### Why the lower half gets the extra item

Convention. We could equally have given the upper half the extra, and then the median of an odd count would be the upper's root. What matters is picking one and keeping to it. Choosing "lower has the extra" makes `median()` read:

```python
if len(lo) > len(hi):         # odd count
    return -lo[0]
return (-lo[0] + hi[0]) / 2   # even count
```

### The three moves as one idea

It's helpful to see why three moves keep both rules in a single stroke:

- **Push into lower**: now x is in the lower half, which may violate the order rule if x is bigger than some upper values
- **Move lower's max to upper**: whatever the lower half's current largest is, it gets sent up. If x was too big for the lower half, x itself (being its largest) goes up. If x belonged below, then the old largest goes up instead. **Either way the order rule is restored**: everything left in lower is ≤ the element just placed in upper, and that was ≤ everything else in upper? Not quite: that last claim needs one more argument, shown in the next step
- **Balance**: the move to upper made upper larger by one. If it's now bigger than lower, one item moves back

### The state box

Next to the two rows, a small map box titled *state* shows `median` and its value. It is just a display aid: in code, `median()` computes it when asked.

### Trace table

```
 add │ lower after    │ upper after │ median
─────┼────────────────┼─────────────┼────────
  5  │ [5]            │ []          │ 5
```

### Reading the diagram

The lower row shows the single value 5 tinted found, the upper row is empty, and the state box says `median 5`. **One value, one half.** Before the next step, predict where 15 will end up: it's larger than 5, so which heap should it join?

### What an interviewer will push on

*"Why does your add procedure work for the very first item?"* "It needs no special case: the item goes into the lower heap, is moved to the upper, and since the upper is then larger, moved back. The final state, lower 1 and upper 0, satisfies the balance rule."

> **New words**
> - **Convention:** an agreed arrangement, here which half holds the extra item.

### Check yourself

**1. After adding a single value, which heap holds it?**
The lower heap, because the lower half is allowed one more item.

**2. What does `median()` return when `len(lo) > len(hi)`?**
The root of the lower heap, the single middle value.

## 3
### Add 15: a big value goes up

The second price is **15.** It is larger than the 5.

### The steps

```
state before:     lower = {5}      upper = {}

1. push 15 into lower      lower = {15, 5}     max = 15
2. move lower's max (15) to upper     lower = {5}      upper = {15}
3. upper (1) > lower (1)?  no.  balanced
```

```
lower (max at front):   [5]
upper (min at front):   [15]
median:                 (5 + 15) / 2 = 10
```

### The median

Two items, an even count, with one in each half. The two middle values are 5 and 15, and the median is their average: **10.** The state box shows `median 10.0`. Note that 10 isn't a value in the data; the median of an even count is generally not.

### What the roundabout did

15 was pushed into lower, where it became the maximum, and was immediately sent to the upper half. It ended up where it belongs: **a large value goes to the upper half.** The route through the lower heap isn't wasted: it guarantees that the thing sent up is the largest among everything in lower, including the newcomer.

### Why the sizes balance

After step 2, the lower has 1 and the upper has 1: equal, so rule 3 doesn't fire. For an even count, the sizes are equal, and for an odd count, the lower has one more. The three moves keep this automatically:

```
count n before │ lower │ upper │ after the three moves
───────────────┼───────┼───────┼──────────────────────
n even         │ k     │ k     │ push (k+1, k), move (k, k+1), rebalance (k+1, k)
n odd          │ k+1   │ k     │ push (k+2, k), move (k+1, k+1), no rebalance
```

In both cases the new state is valid: sizes (k+1, k) for an odd count, (k+1, k+1) for an even one.

### Check the order rule

Everything in lower (5) is ≤ everything in upper (15). ✓ And the roots are the two middle values, 5 and 15.

### The median with large values

Averaging two integers in Python gives a float: `(5 + 15) / 2` is `10.0`. If the values could be huge, `(a + b) / 2` in a fixed-width language might overflow. In Python integers don't overflow. If the problem wants an integer, say you'd use `//` and mention the rounding. The caption on this step shows `10.0` for that reason.

### Trace table

```
 add │ lower after    │ upper after │ median
─────┼────────────────┼─────────────┼────────
  5  │ [5]            │ []          │ 5
 15  │ [5]            │ [15]        │ 10.0
```

### Reading the diagram

The lower row reads 5 and the upper row reads 15, each tinted found, and the state box says `median 10.0`. **Each half has one item, and the median sits between them.** Predict where 1 will go: it is smaller than both. Which heap does it end up in, and which half will have the extra?

### What an interviewer will push on

*"What is the median of an even-sized set, and is it in the set?"* "The average of the two middle values, which usually isn't one of the elements. With two heaps it's the average of the two roots."

> **New words**
> - **Even / odd count:** whether the number of items is divisible by two.

### Check yourself

**1. After adding 5 and 15, what are the two heaps and the median?**
Lower `[5]`, upper `[15]`, and the median is 10.

**2. Why is a value passed through the lower heap even when it's clearly a large one?**
So that the maximum of the lower half, whichever it is, is what moves up. That keeps every lower value no larger than every upper value.

## 4
### Add 1: a small value stays below

The third price is **1**, smaller than everything so far.

### The steps

```
state before:   lower = {5}     upper = {15}

1. push 1 into lower        lower = {5, 1}      max = 5
2. move lower's max (5) to upper    lower = {1}      upper = {5, 15}
3. upper (2) > lower (1)?   YES.  move upper's smallest (5) back to lower
                            lower = {5, 1}      upper = {15}
```

```
lower (max at front):   [5, 1]
upper (min at front):   [15]
median:                 5      (three items: lower has one more)
```

### What just happened, in words

The 1 was pushed into lower and was *not* the largest there. The 5 was, so the **5 was sent up** (step 2). That left the upper heap with two items (5 and 15) and the lower with one, so the upper was too big. Step 3 sent the **smallest of the upper, which was again 5**, back down.

So the net effect: the 1 joined the lower half, and the 5 went on a round trip that returned it to where it started. The three moves are doing what you'd do by thinking, only blindly. They always produce a valid state.

### The median

Three items, one more in the lower half: the median is the root of the lower half, **5.** Check with sorted data: `1, 5, 15` has median 5. ✓ The state box shows `median 5`.

### A compact way to read the heaps

The picture shows the lower half as `[5, 1]` with 5 in front. A max-heap's array isn't necessarily sorted, but its first element is the maximum, and the row's title says *max at front*. The upper half is a min-heap with its minimum at the front. **Always read the fronts.**

### Why the round trip isn't wasteful

It seems silly to move 5 up and straight back. We could have written an `if`:

```python
def add_branching(self, x):
    if not self.lo or x <= -self.lo[0]:
        heapq.heappush(self.lo, -x)
    else:
        heapq.heappush(self.hi, x)
    # then rebalance by size
    if len(self.lo) > len(self.hi) + 1:
        heapq.heappush(self.hi, -heapq.heappop(self.lo))
    elif len(self.hi) > len(self.lo):
        heapq.heappush(self.lo, -heapq.heappop(self.hi))
```

This does fewer heap operations in the common case, and is a perfectly good solution. The three-move version is shorter, has fewer branches to get wrong, and is the one people usually write in interviews. Both are O(log n). Mention both if you like: the `if` version shows you understand the order rule explicitly.

### Trace table

```
 add │ lower after    │ upper after │ median
─────┼────────────────┼─────────────┼────────
  5  │ [5]            │ []          │ 5
 15  │ [5]            │ [15]        │ 10.0
  1  │ [5, 1]         │ [15]        │ 5
```

### Reading the diagram

The lower row has two values, 5 at the front and 1 behind, and the upper row has one: 15. The state box says `median 5`. **The lower half has the one extra item**, which is the rule for an odd count. Predict what happens when 3 arrives: it falls between 1 and 5.

### What an interviewer will push on

*"Can you avoid the extra heap operations?"* "Yes: compare the new value with the lower heap's root and push it to the matching heap directly, then fix the sizes with at most one move. It saves a couple of heap operations per add and keeps the same complexity."

> **New words**
> - **Round trip:** moving an item from one heap to the other and back.

### Check yourself

**1. After adding 1, why does the 5 move up and then back down?**
The 5 was the largest in the lower heap, so it's sent up in step 2, but then the upper heap is too big and its smallest, again 5, is moved back.

**2. What is the median of `1, 5, 15`?**
5.

## 5
### Add 3: the median moves down

The fourth price is **3**, between the 1 and the 5.

### The steps

```
state before:   lower = {5, 1}     upper = {15}

1. push 3 into lower        lower = {5, 3, 1}      max = 5
2. move lower's max (5) to upper    lower = {3, 1}     upper = {5, 15}
3. upper (2) > lower (2)?   no.  balanced
```

```
lower (max at front):   [3, 1]
upper (min at front):   [5, 15]
median:                 (3 + 5) / 2 = 4
```

### The median

Four items: an even count, with two in each half. The roots are 3 (the lower's largest) and 5 (the upper's smallest), and the median is **4.** Sorted: `1, 3, 5, 15`, with the middle two being 3 and 5. ✓

### The median moved

It went 5, then 10, then 5, and now 4. It changes with every arrival, and it's smooth: at most it jumps to the next value or the average. The dashboard can watch it respond to the data.

### Watch the 5

The 5 has moved between heaps again: it started in the lower, went up for a moment and stayed up this time. Which half a value belongs to depends on what else is present. A value is only "lower" or "upper" relative to the others at that moment, and as new items arrive, a value can switch sides. That's why we move items across, instead of just adding to the proper heap and never touching it again.

### Why the invariants are enough

Each time, we ended with:

1. **Size rule**: lower has the same count as upper, or one more
2. **Order rule**: every lower value ≤ every upper value

If both hold, then the roots are the middle values, and the median formula is correct. The correctness argument for the add procedure is just a check that these two survive the three moves, as we have seen in each of these cases. A short proof for the order rule:

- Before the add, every lower ≤ every upper
- We push x into lower, and then **remove lower's maximum** m and put it in upper
- Everything remaining in lower is ≤ m (since m was the max)
- And m ≤ every old upper? The old lower ≤ old upper, so any old lower value, including m if it came from there, is ≤ every old upper. If m is x (the newcomer, larger than everything in lower), then m might be bigger than some of the upper. Hmm: that is the case where x is big. But then x goes into upper, and that is right: x doesn't have to be smaller than the other upper values, it only has to be larger than everything in lower, which it is (it was lower's maximum). So the order rule holds: **everything in lower ≤ m, and m is in the upper, joined by the old upper values**, and the rule only asks that lower be ≤ the upper values: lower ≤ m is shown, and lower ≤ old upper values holds by the old rule ✓

### Trace table

```
 add │ lower after    │ upper after │ median
─────┼────────────────┼─────────────┼────────
  5  │ [5]            │ []          │ 5
 15  │ [5]            │ [15]        │ 10.0
  1  │ [5, 1]         │ [15]        │ 5
  3  │ [3, 1]         │ [5, 15]     │ 4.0
```

### Reading the diagram

The lower row reads 3 at the front followed by 1, and the upper reads 5 at the front followed by 15. The state box says `median 4.0`. **Both halves have two items.** The median sits halfway between the two fronts, 3 and 5. Predict the effect of adding 8: it's above both fronts, so which heap is it going to end up in, and which will have the extra?

### What an interviewer will push on

*"Prove that the invariant holds after an add."* "I push into the lower heap, move its maximum to the upper, and fix the sizes. The moved item is at least as large as everything left in the lower heap, and it joins the upper heap, so every lower value is still at most every upper value. The rebalancing step moves a root across the boundary, which preserves order as well, and the sizes end up equal or lower-heavy by one."

> **New words**
> - **Invariant:** a property that holds before and after every operation.

### Check yourself

**1. After adding 3, what are the two fronts and the median?**
The fronts are 3 and 5, and the median is 4.

**2. Can a value change from the lower half to the upper half over time?**
Yes. Halves are defined relative to the other values present, so a value can be moved across as items arrive.

## 6
### Add 8: five values, the median is 5

The fifth price is **8**, larger than the median.

### The steps

```
state before:   lower = {3, 1}     upper = {5, 15}

1. push 8 into lower        lower = {8, 3, 1}      max = 8
2. move lower's max (8) to upper    lower = {3, 1}     upper = {5, 8, 15}
3. upper (3) > lower (2)?   YES.  move upper's smallest (5) back to lower
                            lower = {5, 3, 1}      upper = {8, 15}
```

```
lower (max at front):   [5, 3, 1]
upper (min at front):   [8, 15]
median:                 5       (five items: lower has one more)
```

### The median

Odd count, so the median is the root of the lower: **5.** Sorted: `1, 3, 5, 8, 15`: the middle is 5. ✓

### The full sequence of medians

```
stream:    5   15   1   3   8
medians:   5   10   5   4   5
```

Compare with sorting each prefix by hand:

```
[5]                  → 5
[5, 15]              → (5 + 15)/2 = 10
[1, 5, 15]           → 5
[1, 3, 5, 15]        → (3 + 5)/2 = 4
[1, 3, 5, 8, 15]     → 5
```

All five agree. ✓

### The cost, one last time

```
add:     ≤ 3 heap operations, each O(log n)     →  O(log n)
median:  read ≤ 2 roots                         →  O(1)
space:   O(n)
```

For a stream of n items the total is O(n log n), the same as sorting once at the end, **but with the median available after every single item.** Sorting a growing list after each arrival would cost O(n² log n).

### The test

```python
mf = MedianFinder()
out = []
for x in [5, 15, 1, 3, 8]:
    mf.add(x)
    out.append(mf.median())
assert out == [5, 10.0, 5, 4.0, 5]
```

Compare against a brute-force sorted list for random data to catch a mistake.

### When data have a small range

If prices are bounded, say whole rupees from 1 to 100,000, there's a cheaper method: keep a **count array** or a **Fenwick tree** of counts per value. The median is then found by walking the counts, in O(range) or O(log range). Two heaps are for the general case, where values can be arbitrary.

### More uses of two heaps

| Problem | The two heaps hold |
|---|---|
| **Running median** | Lower half (max-heap) and upper half (min-heap) |
| **Sliding window median** | The same, with lazy removal of items that leave the window |
| **IPO (maximise capital)** | Projects you can afford (max-heap by profit) and those you cannot yet (min-heap by cost) |
| **Task scheduling with two priorities** | Available tasks and tasks not yet released |
| **Meeting rooms / find the next free resource** | Busy rooms by finish time, free rooms by number |

The IPO example shows the general theme: *two heaps, ordered by two different keys, with items moving from one to the other as conditions change.* The median problem is the neatest instance of it, but not the only one.

### The whole answer, in one minute

> "The median needs only the middle one or two values, so I split the data into a lower half in a max-heap and an upper half in a min-heap, so each root is next to the boundary. I keep the lower heap the same size as the upper or one larger. To add a value I push it into the lower heap, move that heap's largest to the upper, and if the upper has become larger, move its smallest back. That preserves both the order and the size rules. The median is the lower's root for an odd count, or the average of the two roots. Adds are O(log n) and the median is O(1)."

### Reading the diagram

The final frame: the lower row reads 5, 3, 1 and the upper row reads 8, 15, and the state box says `median 5`. **The lower half is the three smallest, the upper half the two largest**, with the median at the front of the lower. Say what the dashboard would show if the next price were 100, and which heap it would end up in.

### What an interviewer will push on

*"What changes for a sliding window median?"* "The same two heaps, but values leave the window, so I remove them lazily: record what has expired and discard it when it reaches a root, while tracking the logical sizes of the halves. Deleting from the middle of a heap directly would be O(n)."

*"What if the values come from a small known range?"* "Then a counting array or a Fenwick tree over the values lets me find the median by walking counts, which can beat the heaps. The heaps are for arbitrary values."

> **New words**
> - **Lazy removal:** leaving expired items in a heap and discarding them only when they reach the top.
> - **Fenwick tree:** a compact structure for prefix counts and sums with O(log n) updates.

### Check yourself

**1. What are the medians after each of `5, 15, 1, 3, 8`?**
5, 10, 5, 4, 5.

**2. If the next price after these is 100, what is the new median?**
The sorted values are `1, 3, 5, 8, 15, 100`, so the median is `(5 + 8) / 2 = 6.5`.

**3. Why is two heaps better than re-sorting after each arrival?**
Re-sorting costs O(n log n) per arrival, while each add to the heaps costs O(log n) and the median is read in O(1).
