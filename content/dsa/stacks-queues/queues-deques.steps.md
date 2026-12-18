## 1
### The queue at the ticket counter

A queue at a railway ticket counter in Mysuru works the way everyone expects: **the person who has been waiting longest is served first.** First in, first out. **FIFO.**

```
back  →  [ Asha ][ Ravi ][ Mehul ][ Dev ]  →  front
 joins here                          served from here
```

A **queue** has two operations: add at the back (`enqueue`) and remove from the front (`dequeue`). It is the mirror of the stack from the previous lessons, which added and removed at the same end.

Queues turn up wherever things are handled **in the order they arrived**: print jobs, requests to a server, messages in a chat app, and **breadth-first search**, which you will meet in the graphs module.

### A trap with Python lists

A Python list makes a bad queue. Adding at the back is fast, `append`. **Removing from the front is `pop(0)`, which shifts every other element** and costs O(n), from the arrays lesson. A queue of a lakh jobs would shuffle a lakh items for every job served.

The right tool is `collections.deque`, short for **double-ended queue.** It is built so that adding or removing at either end is O(1):

```python
from collections import deque

q = deque()
q.append("Asha")        # join at the back      O(1)
q.append("Ravi")
q.popleft()             # serve from the front  O(1)   → 'Asha'
q.appendleft("Dev")     # join the front        O(1)
q.pop()                 # remove from the back  O(1)
```

A deque supports all four operations, and **that flexibility is what this lesson uses.**

### A problem that needs more than a plain queue

Here is the problem, called *Sliding Window Maximum*:

> Given an array and a window size k, report the **maximum of every window** of k consecutive elements.

```
a = [1, 3, -1, -3, 5, 3, 6],   k = 3

windows         maximum
[1, 3, -1]         3
[3, -1, -3]        3
[-1, -3, 5]        5
[-3, 5, 3]         5
[5, 3, 6]          6

answer  [3, 3, 5, 5, 6]
```

Think of a stock analyst who wants the highest price in each rolling three-day period.

### The sliding window lesson's trick doesn't work

In the fixed window lesson, we updated the sum by adding the new element and subtracting the one that left. **A maximum can't be updated that way.** If the maximum leaves the window, the new maximum could be anything in what remains, and finding it means looking at all of it again.

```
window [5, 3, 2]   max 5
slide → [3, 2, 1]   the 5 left. what's the max now? have to look
```

So the direct way is to scan each window, which is **O(n · k).** We'd like O(n).

### What do we actually need to remember?

Think about which elements in the current window could **ever become the maximum** of some future window. Take the window `[1, 3, -1]`.

- The **1** is before the **3**. It is smaller, and it will **leave the window first.** As long as the 1 is inside, the 3 is too, and the 3 is bigger. So the 1 can never be the maximum of any window. **It can be forgotten.**
- The **-1** is after the 3. It is smaller, but the 3 will leave the window *before* the −1 does. So after the 3 leaves, the -1 might become the maximum. **Keep it.**

The rule: **an element is useless as soon as a bigger element arrives after it**, because the bigger one is newer (so it stays longer) and larger. It is the same *domination* idea as in the monotonic stack.

### A deque of candidates

So we keep only the candidates: the elements that **could still be the maximum**. Those are, in order of position, a **decreasing** sequence. Look at the candidates for `[1, 3, -1]`:

```
candidates:   3,  -1       (decreasing)
```

The front is the largest, and it is **the maximum of the window.** New elements arrive at the back and, before joining, **throw out any smaller candidate from the back.** Old elements fall off the front when they leave the window.

That needs removal from **both ends**: the back, to drop dominated elements, and the front, to expire old ones. **A deque is exactly that.**

### The algorithm

```
for each index i, element x = a[i]:
    1. drop from the back while the back is smaller than x
    2. push i at the back
    3. if the front index has left the window (≤ i − k), drop it from the front
    4. once the first window is complete, the front's value is the maximum
```

We store **indexes**, not values, so that step 3 can tell when an element has expired.

### The code

```python
from collections import deque

def max_window(a, k):
    dq = deque()                 # indexes, values decreasing
    out = []
    for i, x in enumerate(a):
        while dq and a[dq[-1]] < x:
            dq.pop()             # dominated: drop from the back
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()         # expired: drop from the front
        if i >= k - 1:
            out.append(a[dq[0]]) # front is the maximum
    return out

max_window([1, 3, -1, -3, 5, 3, 6], 3)   # [3, 3, 5, 5, 6]
```

### The cost

Every index is appended once and removed at most once, from either end. **That's at most 2n deque operations**, each O(1).

```
time    O(n)
space   O(k)      the deque never holds more than k indexes
```

Against the direct way, on a million readings with k of 10,000: about ten billion comparisons, against two million deque operations.

### Reading the picture

Three things: **the seven numbers, a deque titled *deque (index)* that is empty, and an empty results row titled *maxima*.** Before the next step, work out the answer by hand to check the list above. Then predict the deque's contents after the first three elements: it will have two entries.

### What an interviewer will push on

*"Maximum of every window of size k, in O(n)."* "A deque of indexes whose values are decreasing. For each new element I pop smaller values from the back, since a newer, larger element dominates them. I push the new index, drop the front if it has fallen out of the window and report the front's value once the first window is full. Each index enters and leaves once, so O(n)."

> **New words**
> - **Queue (FIFO):** a collection that adds at the back and removes from the front.
> - **Deque:** a double-ended queue, with O(1) add and remove at both ends.
> - **Candidate:** an element that could still become the answer for some future window.

### Check yourself

**1. Why can't the "add the new, subtract the old" trick compute window maxima?**
A maximum can't be subtracted out. When the maximum leaves, the new one could be any remaining element, and finding it needs a search.

**2. Why does the deque hold indexes instead of values?**
The index tells you when an element has left the window and also gives you the value by lookup.

## 2
### The first element

The window hasn't filled yet, so no answer is due. We just take in the first element, **1**, at index 0.

### The state before

```
i = 0,  x = 1
deque:  [ ]
maxima: [ ]
```

### The four steps

```
1. drop from the back while a[back] < 1:   the deque is empty. nothing
2. push index 0:                            deque = [0]
3. front expired?   0 ≤ 0 − 3 = −3 ?       no
4. window complete?  i = 0 ≥ k − 1 = 2 ?   no.  nothing reported
```

```
deque (indexes):  [ 0 ]
deque (values):   [ 1 ]
maxima:           [ ]
```

### What "window complete" means

The first window consists of indexes 0, 1, 2. Until `i` reaches 2, **there are fewer than k elements seen**, so no full window exists, and nothing should be reported. The condition `i >= k - 1` ensures that. For k = 3 the first answer appears at `i = 2`.

A common slip is `i >= k`, which would skip the very first window.

```
k = 3:   i = 0, 1   building
         i = 2      first window complete  → report
         i = 3, 4, 5, 6   one report each
         total reports:  n − k + 1  =  5
```

### What the front is

Even though no answer is reported, the deque's **front** is already the maximum of everything seen so far in the window. With one element, it is that element. The deque is like a **ranked shortlist**: the front is the best candidate, the next is the second best that outlasts the front, and so on.

### Why the deque is decreasing

Let's state the shape you will maintain, because it is the whole algorithm:

```
front                                back
 large  ────────────────────────▶  small
 oldest                              newest
```

The values **decrease** from front to back, while the positions **increase.** The oldest candidate is the largest. When it expires, the next one, which is smaller and newer, becomes the maximum.

Why can't it be anything else? Suppose a smaller candidate sat **before** a larger one (smaller and older). It would never be the maximum, because the larger one outlasts it. So it would not be a candidate, it would have been dropped. The only candidates that survive are those that are older and larger than everything after them. That's a decreasing sequence.

### The invariant

> **The deque holds the indexes of the elements in the current window that are larger than every element after them in the window, in increasing order of index. The front is the window's maximum.**

Check it at i = 0: the window `[1]`, and 1 is larger than all elements after it (there are none). The deque is `[0]`. ✓

### Trace table

```
 i │  x │ deque before │ drop back │ push │ expire front │ report
───┼────┼──────────────┼───────────┼──────┼──────────────┼───────
 0 │  1 │ []           │ none      │ [0]  │ no           │ —
```

### Reading the picture

The window `[0, 0]` is highlighted, and **the deque, titled *deque (index)*, shows a single item.** The array shows the 1 as found. The results row is empty. Predict step two before reading it: the next element is 3, bigger than the 1. What happens to the 1?

### What an interviewer will push on

*"When do you start reporting maxima?"* "Once the first window is complete, at index k − 1. The number of windows is n − k + 1, so there are that many reports."

> **New words**
> - **Shortlist:** the deque of candidates, ordered from largest and oldest to smallest and newest.

### Check yourself

**1. For n = 10 and k = 4, how many maxima are reported and at which indexes does reporting begin?**
Seven, starting at index 3.

**2. What shape do the values in the deque have from front to back?**
Decreasing. The front is the largest and oldest candidate.

## 3
### A bigger arrival

The next element is **3**, at index 1. It is larger than the 1, so the 1 can never be the maximum of any window: **it is dominated.**

### The state before

```
i = 1,  x = 3
deque:  [ 0 ]      (values: [1])
```

### The four steps

```
1. a[back] = a[0] = 1 < 3 ?   yes.   pop it from the BACK.  deque = [ ]
   deque empty. stop
2. push 1.                    deque = [ 1 ]
3. front expired?  1 ≤ 1 − 3 = −2 ?   no
4. window complete? i = 1 ≥ 2 ?        no
```

```
deque (indexes):  [ 1 ]
deque (values):   [ 3 ]
maxima:           [ ]
```

### The key operation

That first step, **popping from the back**, is what makes this a deque and not a queue. A plain queue only removes from the front. Here we remove from the *newest* end, because that is where the dominated elements are: the ones that the new arrival just made useless.

```
back                   front
      new 3 arrives
      │
      ▼
 [ 1 ]  ← compare: 1 < 3, remove
 [ ]
 [ 3 ]  ← push
```

### Why the back and not the front

A moment's thought about which candidates are dominated by a new arrival `x`. They are the **smaller ones**, and because the deque is decreasing from front to back, **the smaller ones are at the back.** So the dominated candidates are always a suffix of the deque, and removing them from the back is natural:

```
deque values:   9   7   5   2  1         x = 6 arrives
                          └──┴──┴─ dominated  (5, 2, 1  < 6)
                
after:          9   7   6
```

We stop at the first candidate that is not smaller, 7, because everything in front of it is larger still. Same early stop as in the monotonic stack.

### Equal values

What if the arrival is *equal* to the back? `a[back] < x` is false, so we keep the older one and push the new. The deque then has two equal values, which is fine: the older one will expire first, the newer one stays. Using `<=` would drop the older equal one instead, which is also correct and shorter. Either way works for this problem.

### This is a monotonic stack from the back

Look at what's happening at the back of the deque: elements are popped while they are smaller than the new one, and then the new one is pushed. **That is exactly the monotonic stack from the previous lesson**, on the back end. The only addition is the front end, where elements are removed because they have **left the window**, not because they were dominated.

```
back end:   dominated elements are removed       (monotonic stack)
front end:  expired elements are removed         (queue)
```

So a monotonic deque is a monotonic stack plus a window boundary.

### Trace table

```
 i │  x │ deque before │ drop back  │ push │ expire front │ report
───┼────┼──────────────┼────────────┼──────┼──────────────┼───────
 0 │  1 │ []           │ none       │ [0]  │ no           │ —
 1 │  3 │ [0]          │ 0 (1 < 3)  │ [1]  │ no           │ —
```

### Reading the picture

The window is `[0, 1]`. **The deque holds only index 1, the 3**, and the picture marks index 1 as found in the array. The 1 has gone from the deque, though it is still in the window. Say why the deque is allowed to forget an element that is still in the window. Then predict the third step: the new element is −1, smaller than 3.

### What an interviewer will push on

*"Why pop from the back and not the front?"* "The deque is decreasing from front to back, so the elements smaller than a new arrival are at the back. The ones in front are larger, so they stay. Removing from the back is also what makes this a deque and not a plain queue."

> **New words**
> - **Suffix:** the last part of a sequence, from some position to the end.

### Check yourself

**1. A deque of values `[9, 6, 4]` receives 5. What is it after the back pops?**
`[9, 6]`, then 5 is pushed, giving `[9, 6, 5]`. Only the 4 is smaller than 5.

**2. Where does a monotonic deque differ from a monotonic stack?**
It also removes from the front, to expire elements that have left the window.

## 4
### The first window is complete

The next element is **−1**, at index 2. It is smaller than the 3, so it isn't dominated, and it joins the back as a candidate for later windows. And now the first window is full, so we report.

### The state before

```
i = 2,  x = −1
deque:  [ 1 ]      (values: [3])
```

### The four steps

```
1. a[back] = a[1] = 3 < −1 ?   no.  stop
2. push 2.                     deque = [ 1, 2 ]
3. front expired?  1 ≤ 2 − 3 = −1 ?   no
4. window complete?  2 ≥ 2 ?  YES.  report a[front] = a[1] = 3
```

```
deque (indexes):  [ 1, 2 ]
deque (values):   [ 3, -1 ]
maxima:           [ 3 ]
```

The first window, `[1, 3, -1]`, has maximum **3**, and it is at the front of the deque.

### Why the −1 stays

It looks pointless: the −1 is smaller than the 3 and not the maximum. But the 3 will leave the window in a couple of steps. **When it does, the −1 might be the maximum**, if nothing larger arrives first. So we keep it. This is the fact that separates this deque from "just keep the maximum": the deque keeps a backup chain.

```
now        window [1, 3, -1]     max 3     backup: -1
after 3    window [3, -1, ?]     ...
leaves     [-1, ?, ?]            -1 is the best remaining so far
```

### The maximum is always at the front

Whenever the window is full, `a[dq[0]]` is the answer. That is O(1) to read. No scanning, no comparison. **All of the cost has been moved to the pushes and pops, and those are amortised O(1).**

### Window boundaries and the expiry check

Let's look at step 3 carefully, since the arithmetic is easy to get wrong. At index `i`, the window is `[i − k + 1, i]`. An index `j` has **left** the window when `j < i − k + 1`, which is the same as `j ≤ i − k`:

```
k = 3,  i = 5:   window is indexes 3, 4, 5
                 index 2 has left:   2 ≤ 5 − 3 = 2   ✓ expired
                 index 3 is inside:  3 ≤ 2 ?  no
```

So the test is `dq[0] <= i - k`. Writing `<` instead of `<=` leaves an expired index in for one extra step, so the front can briefly be an element from outside the window. It is an off-by-one that passes small tests.

### Can the front expire more than once in a step?

At most once. **The window moves by one place each step, so at most one index leaves**, and indexes in the deque are increasing, so only the front can be that one. That's why step 3 uses an `if`, not a `while`.

### Trace table

```
 i │  x │ deque before │ drop back  │ push    │ expire │ report
───┼────┼──────────────┼────────────┼─────────┼────────┼───────
 0 │  1 │ []           │ none       │ [0]     │ no     │ —
 1 │  3 │ [0]          │ 0          │ [1]     │ no     │ —
 2 │ -1 │ [1]          │ none       │ [1, 2]  │ no     │ 3
```

### Reading the picture

The window `[0, 2]` is highlighted, **and the deque holds indexes 1 and 2, with the maximum row beginning to fill: it shows 3.** Cell 1, the 3, is marked found: it is the maximum of this window. Predict the next step: the window slides to `[1, 3]`. Does anything expire?

### What an interviewer will push on

*"When does an element expire?"* "Index j has left the window at index i when j ≤ i − k. Only the front can expire, since indexes are increasing, and only one index leaves per step, so a single `if` suffices."

> **New words**
> - **Expire:** leave the window because it has moved past.

### Check yourself

**1. At i = 7 with k = 4, which indexes are in the window, and which index expires now?**
Indexes 4 to 7 are in the window, and index 3 expires.

**2. Why is the front check an `if` and not a `while`?**
The window moves one place per step, so at most one index leaves, and it can only be the front.

## 5
### The maximum is still in the window

The next element is **−3**, at index 3. The window slides to `[1, 3]`, and index 0 leaves, which is not in the deque anyway.

### The state before

```
i = 3,  x = −3
deque:  [ 1, 2 ]      (values: [3, -1])
```

### The four steps

```
1. a[back] = a[2] = -1 < -3 ?   no.  stop
2. push 3.                      deque = [ 1, 2, 3 ]
3. front expired?  1 ≤ 3 − 3 = 0 ?   no.  index 1 is still inside
4. report  a[1] = 3
```

```
deque (indexes):  [ 1, 2, 3 ]
deque (values):   [ 3, -1, -3 ]
maxima:           [ 3, 3 ]
```

The second window, `[3, -1, -3]`, has maximum **3.** The deque is now at its longest possible: it has three items, which is k.

### The deque can fill the whole window

When the window is strictly decreasing, **every element is a candidate**, and the deque holds all k of them. That is the maximum size, and that is why the space is O(k).

```
a = [9, 7, 5, 3, 1],  k = 3

window [9, 7, 5]    deque [9, 7, 5]   all three
```

At the other extreme, a rising window leaves only one candidate:

```
a = [1, 3, 5, 7, 9],  k = 3

window [1, 3, 5]    deque [5]          one
```

The deque is a measure of how decreasing the window is.

### What the deque predicts

You can read the future off the deque. The window is about to lose the 3 (at index 1), and the next maximum is whatever is next in the deque, −1, **unless something larger arrives first.** That is exactly why we kept it:

```
now:       [3, -1, -3]       front 3
next:      [-1, -3, new]     front -1, or new if it is bigger
```

### Trace table

```
 i │  x │ deque before │ drop back  │ push       │ expire │ report
───┼────┼──────────────┼────────────┼────────────┼────────┼───────
 2 │ -1 │ [1]          │ none       │ [1, 2]     │ no     │ 3
 3 │ -3 │ [1, 2]       │ none       │ [1, 2, 3]  │ no     │ 3
```

### A different problem on the same structure

Since this deque keeps window candidates, it also solves the **minimum**, by flipping the comparison: keep a deque with *increasing* values and drop from the back while the back is **greater** than the new element.

```python
def min_window(a, k):
    dq, out = deque(), []
    for i, x in enumerate(a):
        while dq and a[dq[-1]] > x:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            out.append(a[dq[0]])
    return out
```

And with both, you can answer *"the longest subarray where max minus min is at most a limit"*, a well-known problem: two deques, one for the max and one for the min, with a variable window that shrinks when the difference gets too large.

### A real use

Traders compute the highest high over the last 20 periods, called a Donchian channel, on every tick. With a naive scan that's 20 comparisons per tick across thousands of instruments. With the deque it is amortised constant per tick. The same structure appears in telemetry systems that track the highest latency in the last minute.

### Reading the picture

The window `[1, 3]` is highlighted, **and the deque has three entries: 1, 2 and 3.** The maxima row reads 3, 3. Cell 1 is marked found: it is still the maximum, with one step before it expires. Predict the next step: the arriving element is 5, the largest seen so far. What does it do to the deque?

### What an interviewer will push on

*"What's the largest the deque can get?"* "k elements, when the window is strictly decreasing, since every element is then a candidate. So space is O(k)."

*"How would you get the minimum instead?"* "Flip the comparison: keep values increasing and pop from the back while the back is greater than the new element."

> **New words**
> - **Donchian channel:** the highest high and lowest low over a recent number of periods, used in trading charts.

### Check yourself

**1. For `[9, 7, 5, 3]` with k = 3, what is the deque after processing index 2?**
`[0, 1, 2]`: all three elements, since each is smaller than the one before.

**2. How do you change the code to get window minimums?**
Reverse the comparison in the back-popping loop, to pop while the back is greater than the new value. The deque is then increasing and the front is the minimum.

## 6
### A new champion

The next element is **5**, at index 4, and it is bigger than everything in the deque. **It clears the whole thing.**

### The state before

```
i = 4,  x = 5
deque:  [ 1, 2, 3 ]      (values: [3, -1, -3])
```

### The four steps

```
1. a[3] = -3 < 5   pop.     deque = [1, 2]
   a[2] = -1 < 5   pop.     deque = [1]
   a[1] =  3 < 5   pop.     deque = [ ]
   empty. stop
2. push 4.                  deque = [ 4 ]
3. front expired?  4 ≤ 4 − 3 = 1 ?   no
4. report  a[4] = 5
```

```
deque (indexes):  [ 4 ]
deque (values):   [ 5 ]
maxima:           [ 3, 3, 5 ]
```

The window `[-1, -3, 5]` has maximum **5.**

### Three pops, one step

This step did more work than the previous ones: three pops from the back. **But those three elements are gone forever.** They will never be popped again, because they are no longer in the deque. So the cost has been **prepaid**: each was pushed once, and each is popped once.

### Why index 1 was dropped by a different route

Look at index 1, the 3. It had to leave the window at this step, since the window is now `[2, 4]` and index 1 has fallen off the left. But the expiry check in step 3 didn't find it: **it had already been removed from the back by the new maximum.** Two different mechanisms can remove an element, and either may get there first:

```
index 1 (value 3):   would expire at i = 4  (1 ≤ 4 − 3)
                     but was dominated by 5 at i = 4
```

At the same step. It doesn't matter which fires. What matters is that the deque never holds an index outside the window, and never holds a dominated element.

### The check that protects the front

Try writing the expiry before the back-popping instead:

```python
if dq and dq[0] <= i - k:       # expiry first
    dq.popleft()
while dq and a[dq[-1]] < x:     # then back-popping
    dq.pop()
dq.append(i)
```

It still works, **but it needs the `dq and` guard**, because the deque can be empty. In our order (pop back, push, then expire), the deque is never empty at the expiry check, since we have just pushed an element. That's a small reason to prefer our order.

### The invariant

> **After processing index i, the deque holds the indexes in the window `[i − k + 1, i]` of elements larger than everything after them, with the front being the window's maximum.**

After index 4: the window is `[-1, -3, 5]`, and the only element larger than everything after it is the 5, so the deque is `[4]`. ✓

### What this does to the future

With the new champion at the front, the deque is minimal, and it will stay at the front for as long as it is in the window, **which is for the next two windows**, unless something bigger arrives. Compare with the sequence of maxima, which is about to read 5, 5, 6: **a champion lasts.**

### Trace table

```
 i │  x │ deque before │ drop back     │ push   │ expire │ report
───┼────┼──────────────┼───────────────┼────────┼────────┼───────
 3 │ -3 │ [1, 2]       │ none          │ [1,2,3]│ no     │ 3
 4 │  5 │ [1, 2, 3]    │ 3, 2, 1       │ [4]    │ no     │ 5
```

### Reading the picture

The window is now `[2, 4]` and **the deque has a single item, index 4, shown as found, with the maximum row reading 3, 3, 5.** The old candidates have all been cleared. Predict the next step, in which a 3 arrives: smaller than 5. What does the deque look like afterwards, and what is reported?

### What an interviewer will push on

*"What's the cost of a step that pops many elements?"* "It can be large for that step, but each element is popped at most once, having been pushed once. So the total across all steps is at most n pops, and the amortised cost per element is O(1)."

> **New words**
> - **Prepaid:** a cost already counted when the element was pushed.

### Check yourself

**1. When 5 arrives at index 4 with k = 3, which index would have expired this step, and why isn't it removed by the expiry check?**
Index 1. It had already been removed from the back by the new element, so the deque no longer holds it.

**2. Why does the code push before checking expiry?**
After the push the deque is never empty, so the expiry check can look at the front without a guard.

## 7
### A smaller follower

The next element is **3**, at index 5. It is smaller than the 5 in the deque, so it is **not dominated**: it joins the back as a backup.

### The state before

```
i = 5,  x = 3
deque:  [ 4 ]      (values: [5])
```

### The four steps

```
1. a[4] = 5 < 3 ?   no.  stop
2. push 5.          deque = [ 4, 5 ]
3. front expired?  4 ≤ 5 − 3 = 2 ?   no
4. report  a[4] = 5
```

```
deque (indexes):  [ 4, 5 ]
deque (values):   [ 5, 3 ]
maxima:           [ 3, 3, 5, 5 ]
```

The window `[-3, 5, 3]` has maximum **5.**

### The same shape, again

This step is the same as step 4 and 5: a smaller element arriving, joining the back as a backup. The deque's shape is the same decreasing staircase: 5, then 3. **The structure is stable**: most steps are cheap, and the occasional big element rearranges the deque.

### Backups are what make expiry cheap

Suppose the 5 were to leave the window next. We'd need the new maximum immediately, in O(1). **It's right there, behind the 5: the 3.** That is why backups are kept. Without them, an expiry would trigger a rescan of the window. With them, the next maximum is already in place.

```
front          back
 5     3
 │     └── becomes the maximum when 5 expires
 └── current maximum
```

### Compare with other approaches

It helps to see this algorithm's competitors so that you can say why you choose it.

| Method | Time | Space | Notes |
|---|---|---|---|
| Scan each window | O(n·k) | O(1) | Too slow for large k |
| **Monotonic deque** | **O(n)** | **O(k)** | The standard answer |
| Max-heap with lazy deletion | O(n log n) | O(n) | Simpler to think of, slower |
| Sparse table | O(n log n) build, O(1) query | O(n log n) | Good for many arbitrary ranges, overkill here |
| Two-pass block trick | O(n) | O(n) | Prefix and suffix maxima per block |

The **heap** approach is worth knowing as a fallback. Push `(−value, index)` for each element, and when the top has an index outside the window, pop it and look again:

```python
import heapq

def max_window_heap(a, k):
    h, out = [], []
    for i, x in enumerate(a):
        heapq.heappush(h, (-x, i))
        while h[0][1] <= i - k:
            heapq.heappop(h)
        if i >= k - 1:
            out.append(-h[0][0])
    return out
```

It is O(n log n) because every push costs O(log n). In an interview, **if you can't recall the deque, the heap is a correct answer** and you can mention that a deque improves it to O(n).

### Trace table

```
 i │  x │ deque before │ drop back  │ push    │ expire │ report
───┼────┼──────────────┼────────────┼─────────┼────────┼───────
 4 │  5 │ [1, 2, 3]    │ 3, 2, 1    │ [4]     │ no     │ 5
 5 │  3 │ [4]          │ none       │ [4, 5]  │ no     │ 5
```

### Reading the picture

The window `[3, 5]` is highlighted. **The deque shows two entries: 4 and 5.** The maxima row reads 3, 3, 5, 5. Cell 4 is marked found, as the current maximum. Predict the last step: a 6 arrives. What does it pop, and what is the final answer row?

### What an interviewer will push on

*"What if you can't think of the deque?"* "A max-heap of (value, index) pairs works: push each element and, before reading the top, pop any whose index has left the window. It's O(n log n), and the deque brings it down to O(n)."

> **New words**
> - **Lazy deletion:** leaving stale entries in a heap and removing them only when they reach the top.

### Check yourself

**1. At the end of this step, what would the deque become if the 5 expired and nothing larger arrived?**
Index 5, the 3, would be the front, and so the maximum.

**2. Why is the heap solution O(n log n) while the deque solution is O(n)?**
Every heap push costs O(log n), while deque pushes and pops cost O(1).

## 8
### The last element

The final element is **6**, at index 6. It is larger than everything in the deque, so it clears it, as the 5 did earlier.

### The state before

```
i = 6,  x = 6
deque:  [ 4, 5 ]      (values: [5, 3])
```

### The four steps

```
1. a[5] = 3 < 6   pop.     deque = [4]
   a[4] = 5 < 6   pop.     deque = [ ]
2. push 6.                 deque = [ 6 ]
3. front expired?  6 ≤ 6 − 3 = 3 ?   no
4. report  a[6] = 6
```

```
deque (indexes):  [ 6 ]
deque (values):   [ 6 ]
maxima:           [ 3, 3, 5, 5, 6 ]
```

**The answer: `[3, 3, 5, 5, 6]`.**

### The whole run

```
 i │  x │ deque before │ drop back  │ push       │ expire │ report
───┼────┼──────────────┼────────────┼────────────┼────────┼───────
 0 │  1 │ []           │ none       │ [0]        │ no     │ —
 1 │  3 │ [0]          │ 0          │ [1]        │ no     │ —
 2 │ -1 │ [1]          │ none       │ [1, 2]     │ no     │ 3
 3 │ -3 │ [1, 2]       │ none       │ [1, 2, 3]  │ no     │ 3
 4 │  5 │ [1, 2, 3]    │ 3, 2, 1    │ [4]        │ no     │ 5
 5 │  3 │ [4]          │ none       │ [4, 5]     │ no     │ 5
 6 │  6 │ [4, 5]       │ 5, 4       │ [6]        │ no     │ 6
```

### Count the work

```
indexes pushed:   7
indexes popped from the back:  1 + 3 + 2 = 6
indexes popped from the front: 0           (nobody expired by the check)
```

Nobody was ever expired from the front in this example, because **every index that fell out of the window had already been dominated.** That is not typical: on a decreasing sequence, the front-expiry check does all the work. Try it: `max_window([5, 4, 3, 2, 1], 3)` gives `[5, 4, 3]`, with the front check firing at every step after the first window.

### The finished code

```python
from collections import deque

def max_window(a, k):
    dq, out = deque(), []
    for i, x in enumerate(a):
        while dq and a[dq[-1]] < x:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            out.append(a[dq[0]])
    return out
```

### Tests

```python
assert max_window([1, 3, -1, -3, 5, 3, 6], 3) == [3, 3, 5, 5, 6]
assert max_window([1], 1) == [1]
assert max_window([1, 2, 3], 1) == [1, 2, 3]       # k = 1
assert max_window([5, 4, 3, 2, 1], 3) == [5, 4, 3]  # front expiry does the work
assert max_window([1, 2, 3, 4, 5], 5) == [5]        # k = n
assert max_window([2, 2, 2, 2], 2) == [2, 2, 2]     # ties
```

The fourth is the one that catches a missing expiry check, and the third catches an off-by-one in `i >= k - 1`.

### Other places a queue helps

You have seen the deque. The plain queue has its own uses, and it is worth knowing them for the interview:

**Breadth-first search** explores things level by level: first everything one step away, then two steps, and so on. A queue gives that order, because earlier discoveries are processed first:

```python
def bfs(graph, start):
    seen, q = {start}, deque([start])
    order = []
    while q:
        node = q.popleft()
        order.append(node)
        for nb in graph[node]:
            if nb not in seen:
                seen.add(nb)
                q.append(nb)
    return order
```

**A ring buffer** is a fixed-size queue that overwrites the oldest entry when full, used for the last N log lines or sensor readings. `deque(maxlen=N)` does exactly that:

```python
recent = deque(maxlen=3)
for x in [1, 2, 3, 4, 5]:
    recent.append(x)
print(list(recent))      # [3, 4, 5]
```

**A queue from two stacks**, a classic: push onto an input stack, and when the output stack is empty, pour the input into it, reversing the order. Each element moves at most twice, so every operation is amortised O(1).

### Choosing a structure

```
need the NEWEST unresolved item?                  → stack
need the OLDEST item, in arrival order?           → queue
need both ends, or window candidates?             → deque
need to keep a sorted shortlist of candidates?    → monotonic stack or deque
need the largest or smallest at any time,
   with arbitrary insertion order?                → heap
```

### The whole answer, in one minute

> "A maximum can't be updated by subtracting, so I keep a deque of candidate indexes whose values are decreasing from front to back. For each new element I pop from the back every index with a smaller value, since the new one is newer and larger, then push the new index. If the front index has fallen out of the window, I pop it from the front. Once the first window is complete, the front is the maximum. Each index is pushed and popped at most once, so it's O(n) time and O(k) space."

### Reading the picture

The last frame. **The window `[4, 6]` is highlighted, the deque holds only index 6 and the maxima row is complete: 3, 3, 5, 5, 6.** Check each of the five against the windows from the start of the lesson. Then take the deque and say what would happen to it if the array continued with a 2: would anything pop, and what would it hold?

### What an interviewer will push on

*"What is the difference between a stack, a queue and a deque, and when is each used?"* "A stack is last in, first out, for nesting and undo. A queue is first in, first out, for processing in arrival order and breadth-first search. A deque allows both ends, and a monotonic deque keeps sorted window candidates, as in sliding window maximum."

> **New words**
> - **Ring buffer:** a fixed-size queue that overwrites its oldest element when full.
> - **Breadth-first search:** exploring a graph level by level, using a queue.

### Check yourself

**1. What does `max_window([5, 4, 3, 2, 1], 3)` do at the front-expiry check, and why does it matter?**
The deque holds every index in the window, so the front is removed by expiry at each step after the first window. A missing expiry check would return wrong values.

**2. How do you make a fixed-size "last N items" buffer in Python?**
`deque(maxlen=N)`. Appending to a full deque discards the oldest item automatically.

**3. Why is a queue, and not a stack, used for breadth-first search?**
Breadth-first search must process nodes in the order they were discovered, so that all nodes one step away are handled before any two steps away. That is first in, first out.
