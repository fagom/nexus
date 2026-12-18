## 1
### The leaderboard that never stops

A cricket scoring app in Mumbai receives a stream of run totals from thousands of matches: 5, 1, 9, 3, 7, 8, 2 and on and on, and the product team wants a live widget showing **the 3 highest scores so far**. The stream never ends, it can't all be kept, and the widget must refresh in an instant.

This is the **top-k** problem: out of n items, keep the k best. It appears everywhere: the 10 most-viewed videos, the 5 nearest restaurants, the k most frequent words, the 100 largest files on a disk, the k closest points to the origin.

### The simple way, and its costs

Collect everything, sort it, take the last three:

```python
def top_k_sort(nums, k):
    return sorted(nums)[-k:]

top_k_sort([5, 1, 9, 3, 7, 8, 2], 3)     # [7, 8, 9]
```

This is correct and short. But look at the cost:

```
time    O(n log n)     sorting everything, though we only wanted 3 items
space   O(n)           all the data must be in memory
```

For a stream of a billion scores, that fails twice: sorting a billion items just to read three, and storing a billion items you didn't need. Worst of all, a stream never finishes, so there is no moment at which to sort.

### What we actually need to remember

Think about it as a competition. We keep a **shortlist of the 3 best so far**: the current winners. When a new score arrives, it either beats one of the winners or it doesn't:

- If it's **lower than all three** winners, it can never be among the top 3, since three scores already beat it, and it can be thrown away
- If it's **higher than the weakest winner**, it replaces that winner

So we need to know one thing quickly: **who is the weakest of the current winners?** That's a "find the minimum" question, which a **min-heap** answers in O(1), and removing it costs O(log k).

### The counter-intuitive part: a min-heap for the largest

To find the *largest* k, you keep a **min**-heap, not a max-heap. Why? The heap holds the k winners, and what we want to know at each arrival is the **weakest winner**, the smallest among them. That is the heap's root.

```
winners so far:   {5, 9, 7}      weakest winner = 5 = the root of a MIN-heap
new score 8:      beats 5   →   remove 5, add 8
winners now:      {7, 8, 9}
```

If we used a max-heap, we'd have the strongest winner at the root, which is exactly the one we never need to compare against. The root of the heap should be the item we're about to **evict**.

### The method

```
for each value x in the stream:
    if the heap has fewer than k items:  push x
    elif x > the root (the weakest winner):  replace the root with x
    else:  ignore x
```

At the end, the heap holds the k largest values, and **the root is the k-th largest**.

### The code

```python
import heapq

def top_k(nums, k):
    heap = []
    for x in nums:
        if len(heap) < k:
            heapq.heappush(heap, x)
        elif x > heap[0]:
            heapq.heapreplace(heap, x)     # pop the smallest, push x, in one step
    return heap

top_k([5, 1, 9, 3, 7, 8, 2], 3)    # [7, 8, 9]  (a heap, not necessarily sorted)
```

`heapreplace` does a pop and a push together in one O(log k) pass. (The related `heappushpop` pushes first and pops the smallest afterwards.)

### The cost

```
each item: one comparison with the root, and sometimes a heap operation on k items

time    O(n log k)     log k, not log n: the heap never grows beyond k
space   O(k)           only the winners are stored
```

With n = a billion and k = 3, log k ≈ 1.6, essentially constant per item. The sorted approach has log n ≈ 30. And memory is three numbers, instead of a billion.

### Reading the diagram

Two rows are shown: the stream, `5, 1, 9, 3, 7, 8, 2`, and below it an empty array titled *heap (size ≤ 3)*. **The heap will never hold more than three items.** Before the next step, work out the answer by hand, then predict which items will be thrown away.

### What an interviewer will push on

*"Find the k largest elements of a stream."* "Keep a min-heap of size k. The root is the weakest of the current top k. For each new value, if the heap is not full I push it, otherwise if it beats the root I replace the root. At the end the heap has the k largest, and the root is the k-th largest. O(n log k) time and O(k) space."

*"Why a min-heap and not a max-heap?"* "Because I need quick access to the element I'd evict, the smallest of the winners. The root of a min-heap is exactly that."

> **New words**
> - **Top-k:** selecting the k largest (or smallest, or best) items from a collection.
> - **Stream:** data that arrives one item at a time and may never end.
> - **Evict:** remove an item to make room.

### Check yourself

**1. Which heap would you use to find the k smallest items, and what would its root be?**
A max-heap of size k. Its root would be the largest of the current k smallest, the one to evict.

**2. What is the time cost when k is a constant like 3 and n is a billion?**
O(n log 3), which is linear in n for practical purposes.

## 2
### See 5: room in the heap

The first value arrives: **5.** The heap is empty, with room for three.

### The move

```
len(heap) = 0 < 3   →   push 5
heap = [5]
```

```
stream:   5 1 9 3 7 8 2
          ↑
heap:     [5]
```

### The rule while the heap is filling

For the first k items, **every item is a winner.** There aren't yet k items to compete against, so nothing can be rejected. The caption says it well: *the heap has room.*

```
if len(heap) < k:
    push
```

After this phase the heap holds the first k items, and the competition begins.

### Why not wait until we have seen everything?

That would need storing all n items first, defeating the point. The streaming method processes one item at a time and holds only k of them, so it works on inputs that don't fit in memory: a log file larger than the disk of the machine reading it, a real-time feed.

### Special cases

```
k = 0:     the answer is empty, so return at once
k ≥ n:     everything is kept: the heap just holds all items
k = 1:     the heap holds a single item, the running maximum. A heap isn't needed:
           a variable would do
```

For `k = 1` the heap collapses into `max(nums)`. Heaps earn their place when k is greater than one.

### The heap's shape at each step

It helps to see the heap as a tree as well as an array:

```
[5]           5
```

A one-item heap. The picture tints the single node amber, a colour used throughout this lesson for *the current weakest winner at the root*.

### The invariant

> **After each item, the heap holds the k largest values seen so far (or all values, if fewer than k have been seen), and the root is the smallest of them.**

At the start (zero items), it holds nothing, trivially true. After 5, it holds {5}, the only value so far. ✓

### Trace table

```
 item │ heap before │ action │ heap after │ weakest winner
──────┼─────────────┼────────┼────────────┼───────────────
  5   │ []          │ push   │ [5]        │ 5
```

### Reading the diagram

The first cell, 5, of the stream is tinted active, with the pointer `i` below it at 0, and the min-heap shows a single amber node: 5. **The amber node marks the weakest current winner**, which is also the root. With only one item it is also the strongest. Predict the next two: how will the heap look after the 1 and the 9 arrive?

### What an interviewer will push on

*"What if k is larger than the number of elements?"* "Then every element stays in the heap and the result is the whole input. The code handles it naturally, since the heap never reaches size k."

> **New words**
> - **Weakest winner:** the smallest value currently among the top k, kept at the root.

### Check yourself

**1. When is a new item always accepted without comparison?**
While the heap has fewer than k items.

**2. When is a heap unnecessary for top-k?**
When k is 1, since a single running maximum variable is enough.

## 3
### See 1: still room

The second value is **1**, a small one. The heap has room for it, so it goes in.

### The move

```
len(heap) = 1 < 3   →   push 1
heap = [1, 5]
```

The 1 is appended at index 1 and **sifts up** past 5, since 1 < 5. The heap array becomes `[1, 5]`, with the 1 now at the root.

```
         1
        /
       5
```

### The root changed

Look at what happened to "the weakest winner". Before, it was 5, and now it is **1**. The root of a min-heap is always the smallest, and the small 1 has taken it. Nothing was rejected, since while there's room every value gets in, even a poor one. But the weakest winner is now 1, and 1 is likely to be evicted soon.

```
winners: {5, 1}     weakest = 1
```

### Why we keep a score we know is poor

At this point we hold 1, a weak score. It seems wasteful. But we cannot know yet that it's weak *relative to the final top 3*, because we haven't seen the rest of the stream. If the next hundred scores were all below 1, the 1 would belong in the top 3. **Until the heap is full, everything is potentially a winner.** After it is full, the competition starts.

### The data structure is doing two jobs

- **Membership**: it holds exactly the current winners
- **The minimum**: it exposes the weakest at the root, in O(1), which is the item to evict

The heap does not keep the winners in order. We don't need to know who is second best, only who is last.

### The sift happens inside `heappush`

You don't write the sift-up in practice. `heapq.heappush` does it. But it's worth being able to say what it did: *appended 1 at index 1, compared it with its parent at index 0, saw that 1 < 5, and swapped.* It was a push with one swap.

### Trace table

```
 item │ heap before │ action        │ heap after │ weakest winner
──────┼─────────────┼───────────────┼────────────┼───────────────
  5   │ []          │ push          │ [5]        │ 5
  1   │ [5]         │ push, 1 rises │ [1, 5]     │ 1
```

### Reading the diagram

The stream's pointer `i` is at index 1, on the value 1, and the heap now shows two nodes with **1 at the amber root and 5 below it.** The structure of the tree moved the smallest item to the top. Say what the array is for this heap, and predict the heap after 9 arrives.

### What an interviewer will push on

*"Why keep an item that looks too small?"* "Until the heap holds k items, every item might belong in the top k, because I haven't seen the rest of the stream. Only once the heap is full can I start rejecting."

> **New words**
> - **Potential winner:** an item that could still belong to the top k given what has been seen.

### Check yourself

**1. After pushing 5 then 1, what is the heap array?**
`[1, 5]`.

**2. Who is the weakest winner at that moment?**
1, the root.

## 4
### See 9: the heap fills up

The third value is **9**, a big one. The heap still has room, so it is pushed.

### The move

```
len(heap) = 2 < 3   →   push 9
heap = [1, 5, 9]
```

The 9 is appended at index 2, whose parent is index 0 (value 1). 9 > 1, so there's no swap.

```
         1
       /   \
      5     9
```

### The heap is now full

It holds three items, which is k. From the next item on, every value must **compete.**

```
winners: {1, 5, 9}     weakest = 1  ← the item any newcomer must beat
```

### The bar to beat

This is a useful way to think of the root: it's **the bar**. A newcomer must exceed the root to get in. At the moment the bar is 1, a very low bar, because the first three items happened to include a 1. As better scores arrive, the bar rises, and fewer newcomers pass.

```
bar:   1  ...  3  ...  5  ...  7
        (rises as winners improve; it never falls)
```

**The bar only goes up.** Each time we replace the root with a larger value, the new root is at least as large as the old (when a larger value takes the place of the smallest, the minimum of the group can only increase). That fact lets some systems skip the heap entirely for most items: a quick comparison with the cached bar rejects the vast majority of a long stream, and only the rare high scorers touch the heap.

### A note on expected cost

For a random stream, the probability that the i-th item enters the top k is about k / i. So the expected number of heap operations over n items is about k · ln(n), far fewer than n. Everything else costs a single comparison. That is why the practical cost is closer to **O(n + k log k log n)**, practically linear.

```
n = 1,000,000,  k = 100:
heap operations ≈ 100 × ln(1,000,000) ≈ 100 × 14 = 1,400
the rest of the million items: one comparison each
```

### Trace table

```
 item │ heap before │ action │ heap after │ weakest winner (the bar)
──────┼─────────────┼────────┼────────────┼─────────────────────────
  5   │ []          │ push   │ [5]        │ 5
  1   │ [5]         │ push   │ [1, 5]     │ 1
  9   │ [1, 5]      │ push   │ [1, 5, 9]  │ 1     ← the heap is now full
```

### Reading the diagram

The pointer is at index 2, on 9, and the heap shows three nodes with the **amber root 1 on top and 5 and 9 below it.** It is now at full size. Everything from here on involves a comparison with the root. Predict what happens with the next item, a 3: is it above the bar?

### What an interviewer will push on

*"How often does a new element actually change the heap?"* "For random data, the i-th element enters the top k with probability about k over i, so the expected number of heap operations is about k ln n. Most elements cost only one comparison against the root."

> **New words**
> - **The bar:** the root value that a newcomer must beat to enter the top k.
> - **Full heap:** one holding exactly k items.

### Check yourself

**1. What is the bar after the first three items 5, 1, 9?**
1.

**2. Can the bar ever go down once the heap is full?**
No. Replacing the smallest with a larger value can only raise the new minimum.

## 5
### See 3: it beats 1

The fourth value is **3.** The heap is full, `[1, 5, 9]`, and the bar is 1.

### The comparison

```
3 > heap[0] = 1   →   3 beats the weakest winner
```

### The move

Evict the 1 and take the 3:

```python
heapq.heapreplace(heap, 3)
```

Inside, this removes the root (1), puts 3 at the root and sifts down:

```
after removing 1 and placing 3 at the root:   [3, 5, 9]
sift down: children of the root are 5 and 9; the smaller is 5; 3 < 5 → stop
heap = [3, 5, 9]
```

```
        3
      /   \
     5     9
```

The 1, our weakest score, is gone for good. **It won't ever come back**, and we don't need to remember it.

### The bar rose

The root is now 3, so the bar went from 1 up to 3. Any future item must be above 3 to be considered.

```
winners: {3, 5, 9}     weakest = 3  ← the new bar
```

### Why discarding is safe

The 1 left the heap because three better scores exist: 3, 5 and 9. Since the top 3 can only hold three items, and these three all beat 1, the 1 can never be part of the final top 3. **If three values are already better than x, then x is out forever**, because the set of better values only grows.

This is the same *dominance* argument as in the monotonic stack lesson: discard anything that can no longer be the answer.

### `heapreplace` versus pop-then-push

You could write:

```python
heapq.heappop(heap)
heapq.heappush(heap, x)
```

It is correct, but does two sifts (one down, one up). `heapreplace` does a single sift-down and is about twice as fast. If you wanted to push first and then pop (when the new item might itself be the smallest), the right tool is `heappushpop`:

```python
heapq.heappushpop(heap, x)     # pushes x, then pops and returns the smallest
```

With `heappushpop`, we can write the whole loop body without the comparison:

```python
for x in nums:
    heapq.heappush(heap, x)
    if len(heap) > k:
        heapq.heappop(heap)        # drop the smallest of k + 1
```

It's even simpler: push every item, and when the heap exceeds k, remove its minimum. Slightly more work per item than comparing with the root first, but easier to get right in an interview.

### Trace table

```
 item │ heap before │ compare  │ action            │ heap after │ bar
──────┼─────────────┼──────────┼───────────────────┼────────────┼─────
  5   │ []          │ —        │ push              │ [5]        │ 5
  1   │ [5]         │ —        │ push              │ [1, 5]     │ 1
  9   │ [1, 5]      │ —        │ push              │ [1, 5, 9]  │ 1
  3   │ [1, 5, 9]   │ 3 > 1    │ evict 1, keep 3   │ [3, 5, 9]  │ 3
```

### Reading the diagram

The pointer is on 3 at index 3 of the stream, and the heap tree reads `3, 5, 9`, with **the amber root now 3.** The 1 has vanished. In the stream above, the 1 is still there at index 1, but it no longer matters. Predict the next arrival, 7: is it above the bar of 3, and what will the heap contain after?

### What an interviewer will push on

*"What's the difference between `heapreplace` and `heappushpop`?"* "`heapreplace` pops the smallest first, then pushes the new item, so it needs a non-empty heap and may return something smaller than the new item. `heappushpop` pushes first, then pops the smallest, so it can return the new item itself. Both are a single sift."

*"Why can the evicted element never matter again?"* "Once k better elements exist, the evicted one can't be in the top k, and the set of better elements only grows as the stream continues."

> **New words**
> - **`heapreplace` / `heappushpop`:** heapq functions combining a pop and a push into one sift.
> - **Dominated:** already beaten by enough others that it can never be among the best.

### Check yourself

**1. After 3 enters, what are the winners and the new bar?**
The winners are 3, 5 and 9, and the bar is 3.

**2. Why is `heapreplace` faster than a pop followed by a push?**
It performs one sift-down instead of a sift-down and a sift-up.

## 6
### See 7: it beats 3

The next value is **7.** The heap is `[3, 5, 9]`, bar 3.

### The comparison and move

```
7 > heap[0] = 3   →   7 beats the weakest
heapreplace(heap, 7)
```

Evict 3, place 7 at the root: `[7, 5, 9]`. Now sift down: the root's children are 5 and 9, and the smaller is 5. 7 > 5, so **swap** with the 5:

```
[7, 5, 9]  →  swap root with the smaller child (5)  →  [5, 7, 9]
```

```
        5
      /   \
     7     9
```

The heap is valid again: 5 ≤ 7 and 5 ≤ 9.

### The bar rose again

The root is 5, so the bar went from 3 up to 5.

```
winners: {5, 7, 9}     weakest = 5
```

### Watching the winners improve

Let's follow the three winners over time:

```
after 5, 1, 9:     {1, 5, 9}
after 3:           {3, 5, 9}      1 replaced by 3
after 7:           {5, 7, 9}      3 replaced by 7
```

Each replacement raised the lowest score. The winners converge on the real top 3 as better items arrive. At no point did we ever sort anything.

### Sift down in this step

This was the first time the replacement needed a real sift-down. The new root, 7, was larger than one of its children (the 5) and had to sink one level:

- Compare with the smaller child, 5: 7 > 5, so swap
- The 7 is now at index 1, a leaf (children would be at indexes 3 and 4, outside the heap of size 3). Stop

That's one swap, within the log₂ 3 ≈ 1.6 levels of this tiny heap. For k = 1,000, a replacement can take up to about 10 swaps.

### The cost of one arrival

```
reject:    1 comparison
accept:    1 comparison + O(log k) sift
```

### Trace table

```
 item │ heap before │ compare  │ action            │ heap after │ bar
──────┼─────────────┼──────────┼───────────────────┼────────────┼─────
  3   │ [1, 5, 9]   │ 3 > 1    │ evict 1, keep 3   │ [3, 5, 9]  │ 3
  7   │ [3, 5, 9]   │ 7 > 3    │ evict 3, keep 7   │ [5, 7, 9]  │ 5
```

### Reading the diagram

The pointer is on 7 at index 4 of the stream. The heap tree shows **5 at the amber root, with 7 and 9 below it.** The 7 sank one level when it replaced the 3. The bar is now 5, and two values remain to arrive: 8 and 2. Predict their fates.

### What an interviewer will push on

*"What does one accepted element cost?"* "One comparison with the root, then a `heapreplace`: an O(log k) sift-down. Rejected elements cost one comparison only."

> **New words**
> - **Converge:** approach the final answer as more data is seen.

### Check yourself

**1. After 7 arrives, what are the winners?**
5, 7 and 9.

**2. How many swaps did the sift-down take for the 7, and why no more?**
One. After swapping with 5 the 7 was at a leaf, so nothing remained below.

## 7
### See 8: it beats 5

The next value is **8.** The heap is `[5, 7, 9]`, bar 5.

### The comparison and move

```
8 > heap[0] = 5   →   8 beats the weakest
heapreplace(heap, 8)
```

Evict 5, place 8 at the root: `[8, 7, 9]`. Sift down: children are 7 and 9, the smaller is 7. 8 > 7, so swap:

```
[8, 7, 9]  →  [7, 8, 9]
```

```
        7
      /   \
     8     9
```

The bar is now **7.**

```
winners: {7, 8, 9}     weakest = 7
```

### The three winners are now the real top three

Look at the stream: `5, 1, 9, 3, 7, 8, 2`. The three largest are 9, 8 and 7. Our heap holds exactly those. There is one more value, 2, left to read. It cannot change anything, as the next step shows.

### The heap is a sorted array here, by luck

`[7, 8, 9]` happens to be sorted. That's coincidence. The heap guarantees only that the root is the smallest. If we had arrived at `[7, 9, 8]`, it'd still be a valid heap. If you need the final k in sorted order, sort the heap at the end:

```python
sorted(heap, reverse=True)       # [9, 8, 7], O(k log k)
```

Or pop repeatedly. That costs O(k log k) once, which is small compared to the n log k of the main loop.

### Why we compare with `heap[0]` and not with the maximum

A common mistake is to compare the new item with the *largest* element of the heap. We want to know if the newcomer can displace the weakest winner, so we compare with the root, the minimum. Look at 8: it is smaller than 9 (the best so far) but larger than 5 (the weakest), and it deserves a place. Comparing with the maximum would reject it incorrectly.

### Counting the effort so far

```
7 items seen so far? 6.   Heap operations: 6 (3 pushes, 3 replacements)
```

For a longer stream, most arrivals would be rejected for the price of one comparison, as the bar is now high.

### Trace table

```
 item │ heap before │ compare  │ action            │ heap after │ bar
──────┼─────────────┼──────────┼───────────────────┼────────────┼─────
  7   │ [3, 5, 9]   │ 7 > 3    │ evict 3, keep 7   │ [5, 7, 9]  │ 5
  8   │ [5, 7, 9]   │ 8 > 5    │ evict 5, keep 8   │ [7, 8, 9]  │ 7
```

### Reading the diagram

The pointer is on index 5, the 8, and the heap tree reads **7 at the root, 8 and 9 below.** The stream's earlier smaller values, 5, 1, 3, are no longer in the heap. Only one stream item remains: the 2. Predict whether it will enter, and what the bar will be at the end.

### What an interviewer will push on

*"What do you compare a new item with?"* "The root of the min-heap, which is the weakest of the current top k. Comparing with the largest would wrongly reject items that beat the weakest but not the best."

> **New words**
> - **Displace:** take the place of an existing winner.

### Check yourself

**1. What is the bar after 8 is accepted?**
7.

**2. If you need the k largest in descending order at the end, what do you do?**
Sort the heap in reverse order, which costs O(k log k).

## 8
### See 2: too small

The last value is **2.** The heap is `[7, 8, 9]`, bar 7.

### The comparison

```
2 > heap[0] = 7 ?   no
```

2 does not beat the weakest winner, so it cannot beat any. **Ignore it.** The heap is unchanged:

```
heap = [7, 8, 9]
```

### The cheapest outcome

This is the common case in a long stream. After the heap is full and the bar has risen, most values fail the single comparison and cost nothing else. No push, no sift, no memory change.

```
the 2:   one comparison, then forgotten
```

That's what makes top-k so efficient on big data. Of a million random items with k = 10, nearly all are rejected after one comparison.

### What if there were ties?

If a new value *equals* the root, such as another 7, should it replace? With `>`, no. The heap keeps the earlier 7, and the answer is the same set of values either way. If the question asks for the k-th largest **distinct** value, you'd need to track duplicates, for example with a set of values already in the heap. If ties are broken by something else (the earliest seen, or a name), say how: with `>=` the later one wins, with `>` the earlier one.

### Working on objects, not just numbers

Real problems have records: a video with a view count, a restaurant with a distance. Push a **tuple** whose first element is the sort key:

```python
heap = []
for video in videos:
    entry = (video.views, video.id)
    if len(heap) < k:
        heapq.heappush(heap, entry)
    elif entry > heap[0]:
        heapq.heapreplace(heap, entry)
```

Python compares tuples element by element, so the views decide, and the id breaks a tie. Including a unique id stops Python from trying to compare two video objects directly (which would raise an error).

### Closest points, with a max-heap

*"Find the k points closest to the origin."* Now we want the **smallest** distances, so the heap should keep the k closest, with the **farthest** of them on top, ready to evict. That's a **max**-heap, built by negating the distances:

```python
def k_closest(points, k):
    heap = []
    for x, y in points:
        d = -(x * x + y * y)                      # negative: a max-heap by distance
        if len(heap) < k:
            heapq.heappush(heap, (d, x, y))
        elif d > heap[0][0]:                      # closer than the farthest kept
            heapq.heapreplace(heap, (d, x, y))
    return [(x, y) for _, x, y in heap]
```

The rule to remember, stated as a table:

| You want | Heap type | Root holds |
|---|---|---|
| The k **largest** | **Min**-heap of size k | The weakest of the k, to evict |
| The k **smallest** (or closest) | **Max**-heap of size k | The worst of the k, to evict |

### Trace table

```
 item │ heap before │ compare  │ action            │ heap after │ bar
──────┼─────────────┼──────────┼───────────────────┼────────────┼─────
  8   │ [5, 7, 9]   │ 8 > 5    │ evict 5, keep 8   │ [7, 8, 9]  │ 7
  2   │ [7, 8, 9]   │ 2 > 7 no │ ignore            │ [7, 8, 9]  │ 7
```

### Reading the diagram

The pointer is on the last stream value, 2, at index 6. **The heap tree has not changed:** it still reads 7, 8, 9, with the amber root 7. The little value failed the one comparison it faced. The whole stream has been read, and the answer is in the heap. Say what the third-largest value of the stream is.

### What an interviewer will push on

*"Find the k closest points to the origin."* "A max-heap of size k keyed on distance, so the root is the farthest of the current k. For each point, if the heap isn't full I push it, and otherwise if it's closer than the root I replace the root. At the end the heap has the k closest. O(n log k)."

*"What do you put in the heap to carry extra data?"* "A tuple whose first element is the sort key, followed by the payload, usually with a unique tiebreaker so Python never needs to compare the payload objects."

> **New words**
> - **Tie-breaker:** a second field in a tuple used when the first fields are equal.
> - **Payload:** the data carried along with a sort key.

### Check yourself

**1. To keep the k smallest values, which heap and which comparison do you use?**
A max-heap (store negatives in Python), replacing the root when the new value is smaller than the root's value.

**2. Why does the heap not change for the value 2?**
2 is not greater than the weakest winner, 7, so it can't be in the top 3.

## 9
### The answer: 7

The stream is finished. The heap holds **7, 8, 9**: the three largest. The **root, 7, is the 3rd largest.**

### The final picture

```
stream:   5  1  9  3  7  8  2
heap:          7
              / \
             8   9

the 3 largest:  {7, 8, 9}
the 3rd largest (k-th largest): 7  ← the root
```

This is why the **k-th largest element** problem is solved by exactly this code: the answer is `heap[0]` at the end.

```python
def kth_largest(nums, k):
    heap = []
    for x in nums:
        if len(heap) < k:
            heapq.heappush(heap, x)
        elif x > heap[0]:
            heapq.heapreplace(heap, x)
    return heap[0]

kth_largest([5, 1, 9, 3, 7, 8, 2], 3)    # 7
```

### The cost

```
time    O(n log k)    n arrivals, each at most one O(log k) heap operation
space   O(k)          only k items kept
```

### Compare the approaches

| Method | Time | Space | Works on a stream? |
|---|---|---|---|
| Sort everything | O(n log n) | O(n) | No |
| **Min-heap of size k** | **O(n log k)** | **O(k)** | **Yes** |
| Max-heap of all n, pop k times | O(n + k log n) | O(n) | No |
| **Quickselect** | O(n) average, O(n²) worst | O(1) in place | No |
| Counting (small value range) | O(n + range) | O(range) | Yes, if bounded |

Two points worth saying in an interview:

- **Quickselect** is the standard answer when all the data is in memory and you want the k-th element in average O(n). It partitions the array like quicksort but recurses on one side only. It beats the heap on a single query of in-memory data, but it changes the array and can't handle a stream
- The heap wins when the data **streams**, when **k is small**, or when you will **keep asking** as new items arrive

### Frequent elements

The same pattern solves *"the k most frequent words"*: count the frequencies first with a hash map (from the arrays-and-hashing module), then keep a min-heap of size k over `(count, word)` pairs:

```python
from collections import Counter

def top_k_frequent(words, k):
    counts = Counter(words)
    heap = []
    for w, c in counts.items():
        if len(heap) < k:
            heapq.heappush(heap, (c, w))
        elif c > heap[0][0]:
            heapq.heapreplace(heap, (c, w))
    return [w for c, w in sorted(heap, reverse=True)]
```

The hash map costs O(n), and the heap runs over the m distinct words, O(m log k). Python's `Counter.most_common(k)` does this for you with `heapq.nlargest`, and the standard library function `heapq.nlargest(k, nums)` is the one-line answer to this lesson's problem.

### Common bugs

| Bug | Symptom |
|---|---|
| Max-heap for the k largest | Evicts the best items |
| Comparing the new item with the largest instead of the root | Rejects valid winners |
| Forgetting that Python's `heapq` is a min-heap | Wrong direction |
| Pushing objects with no tie-breaker | `TypeError` on equal keys |
| Returning the heap and assuming it's sorted | Wrong order |

### The whole answer, in one minute

> "Sorting everything costs O(n log n) and needs all the data. Instead I keep a min-heap of size k holding the best k so far, whose root is the weakest winner. For each new item, if the heap isn't full I push it. Otherwise, if it beats the root, I replace the root, and if not I ignore it. At the end the heap holds the k largest and its root is the k-th largest. That's O(n log k) time and O(k) memory, and it works on streams. For the k smallest I flip it, using a max-heap, and if the data is all in memory and I need one answer, quickselect gives O(n) on average."

### Reading the diagram

The final frame shows the heap alone, `7, 8, 9`, with the root **tinted found.** The stream is gone from the picture: its work is finished. The root, 7, answers the third-largest question, and the other two nodes are the values above it. Compare with the sorted stream, `1, 2, 3, 5, 7, 8, 9`, and check that 7 is third from the end.

### What an interviewer will push on

*"Find the k-th largest element in an array."* "A min-heap of size k, giving O(n log k), where the root at the end is the answer. If the whole array fits in memory and it's a one-off, quickselect gets O(n) on average. If it streams, only the heap works."

*"Find the k most frequent elements."* "Count with a hash map, then keep a min-heap of size k of `(count, item)` pairs, replacing the root when a count is larger. Python also offers `heapq.nlargest`."

> **New words**
> - **Quickselect:** a partitioning algorithm that finds the k-th smallest element in O(n) on average.
> - **`nlargest` / `nsmallest`:** Python heapq helpers that return the k largest or smallest items.

### Check yourself

**1. What does the root of the final heap represent?**
The k-th largest element of the stream, here the 3rd largest: 7.

**2. When would you prefer quickselect over the heap?**
When all the data is in memory, you need a single answer and you can modify the array, since it averages O(n) with O(1) extra space.

**3. For the k most frequent words, what is stored in the heap and what is the heap's size?**
`(count, word)` pairs, and the heap has at most k entries.
