## 1
### Stacking a growing pile of books

You are walking along a shelf of books at a Bengaluru library, looking at their heights one after another: **10, 9, 2, 5, 3, 7, 101, 18** (centimetres, as an example). You want to pick out some of them, **keeping their order on the shelf**, so that each chosen book is **taller than the one before**. What is the largest number of books you can pick?

For instance, `2, 5, 7, 101` works: left to right they go up. So does `2, 3, 7, 18`. Both are length 4. Can you find five? Try it: no. The answer is **4**.

This is the **longest increasing subsequence (LIS)**.

- A **subsequence** keeps the original order but may skip items. `2, 3, 7, 18` is a subsequence of the list, because those items appear in that order, with gaps
- **Increasing** here means strictly bigger each time (no equal neighbours)
- It is **not** a contiguous run (that would be a *subarray*), and it is not the same as sorting

LIS shows up in stacking boxes, scheduling nested intervals, the "Russian doll envelopes" problem, and in comparing versions of files.

### The slow DP first: O(n²)

Following the previous lessons, define a table:

```
dp[i] = the length of the longest increasing subsequence that ENDS at position i
```

To fill `dp[i]`, look at every earlier position `j < i`. If `nums[j] < nums[i]`, the subsequence ending at `j` can be extended by `nums[i]`:

```
dp[i] = 1 + max(dp[j])  over all j < i with nums[j] < nums[i]       (or 1 if none)
```

```python
def lis_quadratic(nums):
    n = len(nums)
    dp = [1] * n
    for i in range(n):
        for j in range(i):
            if nums[j] < nums[i]:
                dp[i] = max(dp[i], dp[j] + 1)
    return max(dp) if nums else 0
```

For our input:

```
nums:  10   9   2   5   3   7  101  18
dp:     1   1   1   2   2   3    4   4
```

The answer is the maximum of `dp`, which is 4. It's correct and simple, but each element looks at **all earlier elements**: n²/2 comparisons. For n = 100,000 that's five billion. Too slow for large inputs. The caption puts it: *"The O(n²) DP asks each element about all earlier ones."*

### A smarter idea: keep the best "tails"

Here is the faster method, which turns the problem into a kind of sorted-list bookkeeping. Maintain an array called **tails**, where:

```
tails[k] = the SMALLEST possible last value of an increasing subsequence of length k + 1
```

Read that slowly. For each length (1, 2, 3, ...), we remember the smallest ending value that any increasing subsequence of that length has achieved so far. Why the smallest? Because **a smaller last value is easier to extend**: if two runs of length 3 end in 7 and 20, the one ending in 7 can later be followed by anything bigger than 7, which is more options than "bigger than 20". Keeping the smaller one never loses an option.

The picture shows the input and an empty `tails` array, waiting to grow.

### The rule for each new number x

Process the numbers left to right. For each `x`:

- If `x` is **bigger than every tail**, it extends the longest run: append it to `tails` (the length grows)
- Otherwise, find the **first tail that is ≥ x** and **replace it with x**. This keeps the same length but with a smaller (better) ending

Two important facts make this fast:

1. `tails` is always **sorted** (increasing), so we can find the right position with **binary search**
2. The length of `tails` at the end **is** the LIS length

```python
from bisect import bisect_left

def lis(nums):
    tails = []
    for x in nums:
        pos = bisect_left(tails, x)      # first index with tails[pos] >= x
        if pos == len(tails):
            tails.append(x)              # extends the longest run
        else:
            tails[pos] = x               # a smaller tail of the same length
    return len(tails)

lis([10, 9, 2, 5, 3, 7, 101, 18])        # 4
```

`bisect_left` is the binary search from the earlier module, in the standard library. Using `bisect_left` (rather than `bisect_right`) makes equal values **replace** instead of extend, which gives a *strictly* increasing result.

### The cost

```
each element:   one binary search over tails          O(log n)
total:          n elements

time    O(n log n)
space   O(n)       the tails array
```

For n = 100,000: about 1.7 million steps, not 5 billion.

### Reading the diagram

The top array holds the input `10 9 2 5 3 7 101 18`. Under it, an empty array titled `tails`. **We'll go through the numbers one by one and watch `tails` grow and change.** Before the next step, predict `tails` after the first number, and what should happen to a number smaller than the current only tail.

### What an interviewer will push on

*"Give the O(n²) DP for longest increasing subsequence."* "dp[i] is the length of the longest increasing subsequence ending at i. For each i, take 1 plus the maximum dp[j] over earlier j with nums[j] < nums[i]. The answer is the maximum of dp. That's O(n²)."

*"How do you get O(n log n)?"* "Keep an array of tails, where tails[k] is the smallest possible last value of an increasing subsequence of length k + 1. It stays sorted, so for each number I binary-search the first tail that is at least as large and replace it, or append if none. The final length of the array is the answer."

> **New words**
> - **Subsequence:** items taken in order, with gaps allowed.
> - **Subarray:** a contiguous run of items.
> - **Increasing (strictly):** each item larger than the one before it.
> - **Tails array:** for each length, the smallest last value of any increasing subsequence of that length.
> - **`bisect_left`:** Python's binary search for the first position where an item could be inserted without breaking the sorted order.

### Check yourself

**1. What is the difference between a subsequence and a subarray?**
A subsequence keeps order but may skip items. A subarray must be a contiguous block.

**2. Why keep the smallest tail for each length?**
A smaller last value can be extended by more numbers, so it never loses an option.

## 2
### See 10: the first number

The first number is **10**. The `tails` array is empty, so 10 is bigger than every tail (there are none). It **extends the longest run**: append it.

```
x = 10        tails = []      →   tails = [10]
```

The caption: *"It beats every tail, so the length grows."* The picture shows 10 tinted active, with the pointer `i` at index 0, and `tails (sorted)` holding `[10]`.

### What the tail means

`tails[0] = 10` says: *"the smallest last value of any increasing subsequence of length 1 seen so far is 10."* Right: there's only one number so far, so the only length-1 run ends in 10.

### Current longest run: length 1

The length of `tails` is 1, so the longest increasing subsequence in `[10]` has length 1. ✓

### The binary search on an empty list

`bisect_left([], 10)` returns 0, which equals `len(tails)`: so we append. Python's bisect handles the empty case. In a hand-written binary search, `lo = 0, hi = len(tails)` with `lo < hi` false from the start returns 0 straight away.

```python
def lower_bound(tails, x):
    lo, hi = 0, len(tails)
    while lo < hi:
        mid = (lo + hi) // 2
        if tails[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo                          # first index with tails[lo] >= x
```

This is the "first position at least x" search from the binary search module. It returns `len(tails)` when x is bigger than all tails. In an interview, writing this explicitly shows you know the technique and not only the library call.

### Trace table

```
 x   │ search result (first tail ≥ x) │ action        │ tails
─────┼────────────────────────────────┼───────────────┼────────────
 10  │ none (empty list)              │ append        │ [10]
```

### Reading the diagram

The input has its first element tinted active with the pointer `i` over it, and the `tails (sorted)` array has one cell, `10`, tinted found. **The array has grown by one.** Predict what happens with the next number, 9: it is smaller than 10. Does the length grow?

### What an interviewer will push on

*"Write the binary search you rely on."* "A lower-bound search: keep lo and hi, and while lo < hi, take the middle; if tails[mid] < x move lo past it, otherwise move hi to mid. It returns the first index whose tail is at least x, or the length if there is none."

> **New words**
> - **Lower bound:** the first position in a sorted list whose value is not less than x.

### Check yourself

**1. After processing 10, what is `tails` and what does its one entry mean?**
`[10]`: the smallest last value of an increasing subsequence of length 1 is 10.

**2. What does the lower-bound search return if x is larger than all tails?**
The length of the array, meaning "append".

## 3
### See 9: replaces 10

Next is **9**. It's not bigger than the tail 10. The first tail that is ≥ 9 is `tails[0] = 10`, so we **replace** it:

```
x = 9         tails = [10]     →    tails = [9]
```

The caption: *"A smaller tail of the same length leaves more room later. The length doesn't change."*

### Why replacing is right

Consider the two runs of length 1 so far: just `[10]` and just `[9]`. Both have length 1. Any number that could follow `10` could also follow `9`, plus more (numbers between 9 and 10, such as 9.5). So **9 is a better ending than 10** for a run of length 1: it has strictly more room. We keep only the best, and 10 is discarded.

```
a run ending in 10 can be followed by:  x > 10
a run ending in 9  can be followed by:  x > 9       ← a superset of the above
```

### An important subtlety

`tails` does **not** hold an actual subsequence. After this step, `tails = [9]`, and the real longest increasing subsequence "so far" could be `[10]` or `[9]`: both are valid, of length 1. But as the array grows, `tails` can contain a mixture of elements from different candidate subsequences that **never appear together in the input in that order**. For example, `tails = [2, 3, 7, 18]` is an actual subsequence for our input, but consider `[4, 5, 1]`: tails go `[4]`, `[4,5]`, `[1,5]`. The array `[1, 5]` is **not** a subsequence of the input (1 comes after 5). Its **length** (2) is correct, but its contents are not a real run. The final caption warns of this: *"`tails` is **not** the subsequence itself."*

### What replacement preserves

The invariant: `tails[k]` is the smallest ending of **any** increasing subsequence of length `k + 1` within the numbers seen **so far**. Replacing 10 with 9 keeps the invariant: 9 is now the smallest ending of a length-1 run. And the **sorted** property is preserved: we replace the first tail ≥ x with x, so it's still greater than the tail before it (which was < x) and no greater than before.

```
before:  ... a  b  c ...     where a < x ≤ b
after:   ... a  x  c ...     still sorted, since a < x ≤ b < c
```

### Trace table

```
 x   │ search result (first tail ≥ x) │ action        │ tails
─────┼────────────────────────────────┼───────────────┼────────────
 10  │ none (empty list)              │ append        │ [10]
 9   │ index 0 (10 ≥ 9)               │ replace       │ [9]
```

### Reading the diagram

The input's second element, 9, is tinted active and the pointer `i` is at index 1. `tails (sorted)` shows `[9]`. **The length stayed 1, but the tail got smaller.** Predict the effect of the next number, 2: it's smaller than 9 again.

### What an interviewer will push on

*"Why can replacing a tail never hurt?"* "A smaller last value allows every continuation the larger one did, and more. So after replacement the array is at least as useful for future numbers, and the invariant about smallest endings still holds."

> **New words**
> - **Invariant:** a property that is true after every step.

### Check yourself

**1. After seeing 9, what is `tails` and why isn't it `[10, 9]`?**
`[9]`: 9 isn't bigger than 10, so it can't extend the run. It replaces 10 as a better ending for length 1.

**2. Why does a smaller tail never hurt?**
Anything that could follow the bigger tail can follow the smaller one too.

## 4
### See 2: replaces 9

**2** is smaller than 9 and replaces it:

```
x = 2         tails = [9]      →    tails = [2]
```

The caption: *"A smaller tail of the same length leaves more room later. The length doesn't change."* The picture shows the third input element active and `tails (sorted)` holding `[2]`.

### What the array says now

`tails = [2]`: the best (smallest) single-element run ends in 2. We've seen 10, 9 and 2: all are runs of length 1 (they only decrease), and 2 is the smallest. The longest increasing subsequence so far is still 1.

### A decreasing prefix is cheap

The first three numbers `10, 9, 2` are strictly decreasing, so no two of them form an increasing pair. That's why the length is stuck at 1. Each new smaller number replaced the one tail. This shows the algorithm's cost doesn't depend on the data's shape: each element costs one binary search of O(log n), here on an array of size 1 (so effectively O(1)).

### The best case and worst case

```
input sorted increasing:  [1, 2, 3, 4, ...]   tails keeps growing; length n
input sorted decreasing:  [9, 8, 7, 6, ...]   tails stays at length 1
random input:             length ≈ 2√n        (a known result)
```

For random data, the LIS is only about `2√n`, so `tails` stays small and each search is fast. In the worst case, tails reaches size n and each search is O(log n). The bound O(n log n) holds either way.

### Equal numbers

What if the input has duplicates, like `[2, 2, 2]`? With `bisect_left`, the second 2 finds `tails[0] = 2` (which is ≥ 2) and replaces it with the same value: no growth. The LIS (strictly increasing) is 1. ✓ If the problem asked for the **longest non-decreasing** subsequence, use `bisect_right` instead: the second 2 would find no tail **greater** than 2, so it would append, giving length 3. A one-word change, and one of the most common slips: **check whether the problem says "strictly".**

```python
bisect_left(tails, x)     # strictly increasing
bisect_right(tails, x)    # non-decreasing (equal values allowed)
```

### Trace table

```
 x   │ search result (first tail ≥ x) │ action        │ tails
─────┼────────────────────────────────┼───────────────┼────────────
 10  │ none (empty list)              │ append        │ [10]
 9   │ index 0 (10 ≥ 9)               │ replace       │ [9]
 2   │ index 0 (9 ≥ 2)                │ replace       │ [2]
```

### Reading the diagram

The pointer `i` sits at index 2 (the value 2), tinted active, and `tails (sorted)` reads `[2]`. **Three numbers in, still length 1.** Predict the next number, 5: it's larger than the only tail. What will the array look like?

### What an interviewer will push on

*"What is the LIS of a strictly decreasing array, and what does your algorithm do?"* "Length 1. Every new number is smaller than the tail, so it replaces it, and the array stays at size one."

*"How do you change it for non-decreasing subsequences?"* "Use bisect_right instead of bisect_left, so an equal value is appended rather than replacing an equal tail."

> **New words**
> - **Strict vs. non-strict:** requiring each item to be larger, or allowing equal items.

### Check yourself

**1. Which bisect function gives a strictly increasing result?**
`bisect_left`.

**2. How long is the LIS of `[2, 2, 2]` when strict, and when non-decreasing?**
1 when strict, 3 when equal values are allowed.

## 5
### See 5: extends the run

**5** is bigger than the only tail (2), so it **extends** the longest run:

```
x = 5         tails = [2]      →    tails = [2, 5]
```

The caption: *"It beats every tail, so the length grows."* The picture shows 5 active with the pointer at index 3, and `tails (sorted)` holding `[2, 5]` with the last cell tinted found.

### Reading `tails` now

- `tails[0] = 2`: the smallest end of a length-1 run is 2
- `tails[1] = 5`: the smallest end of a length-2 run is 5 (the run `2, 5`)

The longest increasing subsequence so far has length 2. ✓ (`2, 5`.)

### The length only ever grows by appending

The length of `tails` increases **only** when a number is larger than all the tails. That's the only way a longer run can arise: a number bigger than the end of the longest run extends it. Replacements never change the length. So LIS length = number of appends = final length of `tails`.

### How a binary search finds the position

For the numbers coming up, the search has more to do. With `tails = [2, 5]`:

```
x = 3:   bisect_left([2, 5], 3)
         lo = 0, hi = 2:  mid = 1: tails[1] = 5 ≥ 3 → hi = 1
         lo = 0, hi = 1:  mid = 0: tails[0] = 2 < 3 → lo = 1
         lo = hi = 1  →  position 1: replace tails[1] (5) with 3
```

Two comparisons for an array of two. In general log₂(length) comparisons.

### Trace table

```
 x   │ search result (first tail ≥ x) │ action        │ tails
─────┼────────────────────────────────┼───────────────┼────────────
 9   │ index 0 (10 ≥ 9)               │ replace       │ [9]
 2   │ index 0 (9 ≥ 2)                │ replace       │ [2]
 5   │ none (5 > every tail)          │ append        │ [2, 5]
```

### Reading the diagram

The pointer is at index 3 (value 5), and `tails (sorted)` shows `[2, 5]` with the last cell found. **The first growth since the very first number.** Predict the next number, 3: where does it belong in `[2, 5]`, and does the array grow?

### What an interviewer will push on

*"When does the tails array grow?"* "Only when the new number is larger than every tail, meaning it extends the longest increasing run. Otherwise it replaces a tail and the length stays."

> **New words**
> - **Extend (a run):** appending a larger value to the end of an increasing run.

### Check yourself

**1. After 5, what do `tails[0]` and `tails[1]` mean?**
The smallest end of a length-1 run is 2, and the smallest end of a length-2 run is 5.

**2. What is the only way the array's length can increase?**
By appending a number larger than every existing tail.

## 6
### See 3: replaces 5

**3** is not bigger than the last tail (5). The first tail ≥ 3 is `tails[1] = 5`, so it **replaces** it:

```
x = 3         tails = [2, 5]      →    tails = [2, 3]
```

The caption: *"A smaller tail of the same length leaves more room later. The length doesn't change."* The picture shows 3 active at index 4 and `tails (sorted)` holding `[2, 3]` with the replaced cell tinted found.

### What changed

The smallest end of a length-2 run is now **3** (the run `2, 3`), better than 5 (the run `2, 5`). Both are valid increasing pairs; the one ending in 3 leaves more room: it can be followed by 4, 5, 6, ... but the one ending in 5 only by 6, 7, ... **The array records the better ending.**

### Proof by example that this matters

If we had kept `[2, 5]` and the next number were 4: we'd *replace* 5 and reach `[2, 4]`, still length 2. With `[2, 3]`, the 4 *extends* it to `[2, 3, 4]`: length 3. Because we kept the smaller tail, we found the longer run. The next number in our input is 7, which extends either, so the effect isn't visible here. But it would for an input like `10 9 2 5 3 4`: the correct LIS is `2, 3, 4`, length 3, and the tails method gets it: `[2]`, `[2,5]`, `[2,3]`, `[2,3,4]`.

### Where does the "2" come from, if 3 came later?

Notice that the run behind `tails = [2, 3]` is `2, 3`: 2 came at index 2 and 3 at index 4. Is that a real subsequence? Yes: index 2 < index 4, values 2 < 3. In this case the array does correspond to a real subsequence, though in general it need not (see the earlier `[4, 5, 1]` example).

### How to reconstruct a real subsequence

If the problem asks for the **sequence itself**, store, for each element, which tail position it landed in and a pointer to the previous tail's element:

```python
from bisect import bisect_left

def lis_sequence(nums):
    tails_idx = []                 # indices into nums, of the current tails
    prev = [-1] * len(nums)        # prev[i] = index of the element before nums[i] in its run
    for i, x in enumerate(nums):
        pos = bisect_left([nums[k] for k in tails_idx], x)    # (see note below)
        if pos > 0:
            prev[i] = tails_idx[pos - 1]
        if pos == len(tails_idx):
            tails_idx.append(i)
        else:
            tails_idx[pos] = i
    out, k = [], tails_idx[-1] if tails_idx else -1
    while k != -1:
        out.append(nums[k])
        k = prev[k]
    return out[::-1]
```

(Rebuilding the list of values for each search, as written, makes it O(n²); a production version keeps a parallel `tail_values` list so the binary search stays O(log n). The idea matters more than the detail: each element remembers its predecessor in the run it extended.)

### Trace table

```
 x   │ search result (first tail ≥ x) │ action        │ tails
─────┼────────────────────────────────┼───────────────┼────────────
 2   │ index 0 (9 ≥ 2)                │ replace       │ [2]
 5   │ none (5 > every tail)          │ append        │ [2, 5]
 3   │ index 1 (5 ≥ 3)                │ replace       │ [2, 3]
```

### Reading the diagram

The pointer is at index 4 (value 3), and `tails (sorted)` reads `[2, 3]`, with the second cell tinted found. **The run's end is smaller than before.** Predict the next number, 7: it's bigger than every tail. What will happen to the array?

### What an interviewer will push on

*"Why is `[2, 3]` better than `[2, 5]` for future numbers?"* "A run ending in 3 can be extended by any number above 3, a run ending in 5 only by numbers above 5. So the smaller ending is at least as useful and sometimes lets the run grow when the other couldn't."

*"How do you recover the actual subsequence?"* "Keep, for each element, a pointer to the element that preceded it in its run, found from the tail just before its insertion position. Follow the pointers from the last tail's element and reverse."

> **New words**
> - **Predecessor pointer:** a link from an element to the one before it in a run.

### Check yourself

**1. Why does 3 replace 5 instead of being appended?**
3 is not larger than the last tail, 5, so it can't lengthen the run; it improves the length-2 ending.

**2. What do you store to reconstruct a real subsequence?**
For each element, the index of its predecessor in its run, taken from the tail just before its position.

## 7
### See 7: extends again

**7** is bigger than every tail (`[2, 3]`), so it **extends**:

```
x = 7         tails = [2, 3]      →    tails = [2, 3, 7]
```

The caption: *"It beats every tail, so the length grows."* The picture shows 7 active at index 5, with `tails (sorted)` holding `[2, 3, 7]`.

### The run `2, 3, 7`

The longest increasing subsequence so far has length 3: `2, 3, 7`. (Also `2, 5, 7`, equally long.) `tails` stores the smallest ends: 2, 3, 7.

### The "sorted" invariant

`tails` is `[2, 3, 7]`: sorted, increasing. This is **always** true, and it's what makes binary search valid. Prove it in a sentence: *if `tails[k] ≥ tails[k+1]`, then the length-(k+2) run ending in `tails[k+1]` contains a length-(k+1) run ending in something smaller than `tails[k+1]`, contradicting `tails[k]` being the smallest end for that length.* So tails must be increasing. A short argument worth having ready: it's the justification for using binary search.

### What the length counts

The array has 3 entries after 6 of the 8 numbers. Two numbers to go: 101 and 18. One is large, one in the middle: they show the two behaviours (append and replace) one last time.

### A different view: patience sorting

The `tails` method is the heart of a card game called **patience**. Deal cards one at a time onto piles: place each card on the **leftmost pile whose top is ≥ the card**, or start a new pile on the right. The number of piles at the end is the LIS length. The pile tops are exactly the `tails`. It's a lovely picture, and it explains the name "patience sorting" if an interviewer mentions it.

```
piles after 10 9 2 5 3 7:       tops (the tails)
   [10]  [9]  [2] [5] [7]
              [3]      ...
```

(Piles: `10` then `9` on top of it then `2` on top; `5`, with `3` on top; `7`. Tops: 2, 3, 7.)

### Trace table

```
 x   │ search result (first tail ≥ x) │ action        │ tails
─────┼────────────────────────────────┼───────────────┼────────────
 5   │ none (5 > every tail)          │ append        │ [2, 5]
 3   │ index 1 (5 ≥ 3)                │ replace       │ [2, 3]
 7   │ none (7 > every tail)          │ append        │ [2, 3, 7]
```

### Reading the diagram

The pointer is at index 5 (value 7), and `tails (sorted)` shows `[2, 3, 7]` with the last cell found. **Length 3.** Predict 101: it's far larger than anything seen. Does it replace or append?

### What an interviewer will push on

*"Why is the tails array always sorted?"* "If a shorter run had a larger or equal ending than a longer run, the longer run's prefix would be a run of the shorter length with a smaller ending, contradicting that tail being the smallest. So the tails strictly increase, and binary search is valid."

*"What is patience sorting?"* "A card-pile process equivalent to the tails array: put each card on the leftmost pile whose top is at least as large, or start a new pile. The number of piles equals the LIS length."

> **New words**
> - **Patience sorting:** a pile-based process whose pile count equals the LIS length.

### Check yourself

**1. After 7, what is the length of `tails`, and what does it tell you?**
3: there's an increasing subsequence of length 3 so far.

**2. Why must `tails` be strictly increasing?**
Otherwise a longer run would contain a shorter run with a smaller end, contradicting the definition of the smallest tail.

## 8
### See 101: extends

**101** is bigger than all the tails, so it extends:

```
x = 101       tails = [2, 3, 7]      →    tails = [2, 3, 7, 101]
```

The caption: *"It beats every tail, so the length grows."* The picture shows 101 active at index 6 and `tails (sorted)` holding `[2, 3, 7, 101]`.

### Length 4

The longest increasing subsequence so far is 4: `2, 3, 7, 101` (or `2, 5, 7, 101`). One number left: 18.

### A big number is not always good

101 is a very large tail: it can only be followed by numbers greater than 101. It's the end of a length-4 run, the longest so far, but a poor ending. If the next number were 18, we'd want to remember a length-4 run ending in 18, which has far more room. That's exactly what the next step does.

### What this algorithm cannot do

It gives the **length** and the *smallest ends*. It can't directly answer questions like "how many different longest subsequences are there?" (that needs the O(n²) DP with a count array, or a smarter structure with a Fenwick tree), or "what is the LIS ending at each position?" (the quadratic dp array does this, and the fast method gives it too: the position found by the binary search plus one is the LIS length ending at that element).

```python
def lis_lengths_ending_here(nums):
    tails, out = [], []
    for x in nums:
        pos = bisect_left(tails, x)
        out.append(pos + 1)                 # the LIS ending at x has length pos + 1
        if pos == len(tails): tails.append(x)
        else: tails[pos] = x
    return out

lis_lengths_ending_here([10, 9, 2, 5, 3, 7, 101, 18])
# [1, 1, 1, 2, 2, 3, 4, 4]   ← matches the O(n²) dp array
```

Notice that this equals the `dp` array from step 1: `[1, 1, 1, 2, 2, 3, 4, 4]`. A good consistency check between the two methods.

### Trace table

```
 x    │ search result (first tail ≥ x) │ action        │ tails
──────┼────────────────────────────────┼───────────────┼───────────────────
 3    │ index 1 (5 ≥ 3)                │ replace       │ [2, 3]
 7    │ none (7 > every tail)          │ append        │ [2, 3, 7]
 101  │ none (101 > every tail)        │ append        │ [2, 3, 7, 101]
```

### Reading the diagram

The pointer is at index 6 (value 101), and `tails (sorted)` shows `[2, 3, 7, 101]`, the last cell found. **Four entries, and one number left.** Predict how 18 fits: between which two tails does it belong, and which tail will it replace?

### What an interviewer will push on

*"How can the fast method give the LIS length ending at each element?"* "The binary-search position plus one is the length of the longest increasing subsequence ending at that element. That matches the dp array from the quadratic method."

> **New words**
> - **LIS ending at i:** the longest increasing subsequence whose last element is nums[i].

### Check yourself

**1. After 101, what's the longest length found so far, and what run shows it?**
4, for example `2, 3, 7, 101`.

**2. What does the binary-search position tell you about the current element?**
The LIS length ending at that element is the position plus one.

## 9
### See 18: replaces 101

The last number is **18**. It's not bigger than 101. The first tail ≥ 18 is `tails[3] = 101`, so it **replaces** it:

```
x = 18        tails = [2, 3, 7, 101]      →    tails = [2, 3, 7, 18]
```

The caption: *"A smaller tail of the same length leaves more room later. The length doesn't change."* The picture shows 18 active at index 7 and `tails (sorted)` holding `[2, 3, 7, 18]`.

### The binary search, in full

```
tails = [2, 3, 7, 101],  x = 18
lo = 0, hi = 4
mid = 2: tails[2] = 7 < 18   →  lo = 3
mid = 3: tails[3] = 101 ≥ 18 →  hi = 3
lo = hi = 3                    →  replace tails[3]
```

Two comparisons, instead of scanning four. For `tails` of a million entries, about 20.

### What replacing achieves

The best ending for a run of length 4 improves from 101 to 18. If more numbers followed (say 19, 20), they could now extend it to length 5, which 101 would have blocked. There are no more numbers here, so the length stays 4, but the principle is the whole point of the algorithm.

### The full run

```
 x    │ first tail ≥ x   │ action    │ tails
──────┼──────────────────┼───────────┼───────────────────
 10   │ none (empty)     │ append    │ [10]
 9    │ index 0          │ replace   │ [9]
 2    │ index 0          │ replace   │ [2]
 5    │ none             │ append    │ [2, 5]
 3    │ index 1          │ replace   │ [2, 3]
 7    │ none             │ append    │ [2, 3, 7]
 101  │ none             │ append    │ [2, 3, 7, 101]
 18   │ index 3          │ replace   │ [2, 3, 7, 18]
```

Four appends, four replaces. The length is the number of appends: **4**.

### Variants built on LIS

| Problem | Link to LIS |
|---|---|
| **Russian Doll Envelopes** | Sort by width ascending (and height descending on ties), then LIS on heights |
| **Longest Non-decreasing Subsequence** | `bisect_right` |
| **Longest Decreasing Subsequence** | Negate the numbers, or reverse the comparison |
| **Number of LIS** | O(n²) DP with a count array |
| **Minimum deletions to make a sequence increasing** | n − LIS |
| **Longest Bitonic Subsequence** | LIS from the left plus LDS from the right, combined at each peak |
| **Maximum Height by Stacking Cuboids** | Sort dimensions, then LIS-style DP |
| **Longest Chain of Pairs** | Sort by end, then greedy or LIS |

The envelope problem's trick is memorable: after sorting by width, the problem is purely about heights; sorting equal widths by **descending** height prevents two envelopes of the same width from being counted as nested.

### Trace table

```
 x    │ search result (first tail ≥ x) │ action        │ tails
──────┼────────────────────────────────┼───────────────┼───────────────────
 7    │ none (7 > every tail)          │ append        │ [2, 3, 7]
 101  │ none (101 > every tail)        │ append        │ [2, 3, 7, 101]
 18   │ index 3 (101 ≥ 18)             │ replace       │ [2, 3, 7, 18]
```

### Reading the diagram

The pointer is at the last index (value 18), and `tails (sorted)` reads `[2, 3, 7, 18]`, with the last cell found. **The final tail dropped from 101 to 18.** Count the appends in the full run table and compare with the final length.

### What an interviewer will push on

*"Russian doll envelopes: how does LIS apply?"* "Sort envelopes by width ascending and, for equal widths, by height descending. Then the longest strictly increasing subsequence of heights is the longest nesting chain, since the descending order within equal widths stops two same-width envelopes from both being used."

*"Minimum number of deletions to make an array strictly increasing?"* "n minus the LIS length: keep the longest increasing subsequence and delete everything else."

> **New words**
> - **Bitonic:** a sequence that increases and then decreases.
> - **Nested:** one item fitting entirely inside another.

### Check yourself

**1. Why does 18 replace 101?**
It isn't larger than 101, so it can't extend the run, but 18 is a better (smaller) ending for a length-4 run.

**2. How many appends and how many replaces happened in this run?**
Four appends (10, 5, 7, 101) and four replaces (9, 2, 3, 18).

## 10
### The answer: length 4

The final picture shows only `tails`, `[2, 3, 7, 18]`, with the caption: *"`tails` is **not** the subsequence itself; keep parent links to reconstruct it."* The longest increasing subsequence has length **4**.

### Is `[2, 3, 7, 18]` the answer subsequence?

Here, yes: the positions are 2 (index 2), 3 (index 4), 7 (index 5), 18 (index 7), in increasing order of index and value. So it's a real run. But, as seen in step 3, that's **a coincidence of this input**. Take `[1, 5, 2]`: the final tails `[1, 2]` happen to be real, but `[4, 5, 1]` ends with `[1, 5]`, which is not a subsequence. **The length is always right; the contents are not guaranteed.** If the problem asks for the sequence, reconstruct it with predecessor pointers.

### Summary of the two methods

| | O(n²) DP | Tails + binary search |
|---|---|---|
| State | `dp[i]` = LIS ending at i | `tails[k]` = smallest end of a run of length k + 1 |
| Time | O(n²) | **O(n log n)** |
| Space | O(n) | O(n) |
| Gives the length | yes | yes |
| Gives the sequence | easily (parent array) | needs predecessor pointers |
| Counts the number of LIS | yes (with a count array) | no |
| Easy to adapt to extra rules | yes | harder |

Use the quadratic DP when n is a few thousand, or when the problem adds a twist (counting, weights, extra conditions). Use the tails method when n is large, or when the interviewer asks "can you do better?"

### A short proof that the algorithm is correct

Invariant: *after processing the first t numbers, `tails[k]` is the smallest last value of an increasing subsequence of length k + 1 among those t numbers.* Check the two cases:

- If `x` exceeds all tails, there's a run of length `len(tails)` ending below x, so appending x gives a run of length `len(tails) + 1`, and nothing smaller could have that length yet: correct
- Otherwise, let `pos` be the first tail ≥ x. There's a run of length `pos` ending at `tails[pos-1] < x`, so x extends it to a run of length `pos + 1` ending in x, which is ≤ the old `tails[pos]`: replacing keeps the invariant. No other length is affected

At the end, the length of the longest run is `len(tails)`, because `tails[k]` exists exactly when a run of length k + 1 exists.

### The whole answer, in one minute

> "A direct DP gives dp[i] as the longest increasing subsequence ending at i, taking 1 plus the best dp[j] over smaller earlier values: O(n²). For O(n log n) I keep an array tails, where tails[k] is the smallest possible last value of an increasing subsequence of length k + 1. It's always sorted. For each number, I binary-search the first tail that is at least as large: if there isn't one, I append, so the length grows; otherwise I replace it with the smaller number, which leaves more room later. The array's final length is the answer. For `[10, 9, 2, 5, 3, 7, 101, 18]` it's 4. The tails array isn't the subsequence itself; to recover it I'd store a predecessor pointer for each element. For non-decreasing sequences I'd use bisect_right."

### Reading the diagram

The picture shows only the final `tails` array: `2 3 7 18`. **Four cells, so the answer is 4.** Say what each of the four numbers means, in words, and why 18 and not 101 is in the last cell.

### What an interviewer will push on

*"Prove the tails method correct."* "The invariant is that tails[k] is the smallest last value of any increasing subsequence of length k + 1 among the numbers seen. A number larger than all tails extends the longest run, so appending is right. Otherwise it extends the run of length pos, giving a run of length pos + 1 ending in a value no larger than the old tail, so replacing is right and other lengths are unchanged."

*"When would you pick the O(n²) DP instead?"* "When n is small, or when the problem needs more than the length: counting the number of longest subsequences, weighted sums, or extra conditions, because the quadratic DP adapts easily."

*"Is the tails array the longest increasing subsequence?"* "No. It's the smallest ends for each length, which may mix elements from different candidate runs. Its length is right but not its contents. I'd keep predecessor pointers to rebuild a real subsequence."

> **New words**
> - **Candidate run:** one of the increasing subsequences considered along the way.

### Check yourself

**1. What does the final `tails = [2, 3, 7, 18]` tell you for sure?**
The longest increasing subsequence has length 4. Its entries are the smallest possible ends for lengths 1 to 4, not necessarily one real subsequence.

**2. When is the quadratic DP the better choice?**
When n is small or the problem asks for counts or extra conditions that the tails method can't express.

**3. How does the algorithm change for a non-decreasing subsequence?**
Use `bisect_right`, so an equal value is appended after equal tails instead of replacing one.
