## 1
### The dictionary trick

You have a thick Kannada-English dictionary and want the word "mane" (house). You do not start at page 1 and flip one page at a time. You open it near the middle, see words starting with "ha", and think: *"m comes after h, so my word is in the back half."* You throw away the front half without reading it. Then you open the back half in its middle, and repeat. Within a handful of openings you are on the right page.

That is **binary search**: each look at one item lets you discard **half** of what is left. It only works because the dictionary is **sorted**. In an unsorted pile, seeing "ha" tells you nothing about where "mane" is.

```
1,000 pages     →  500  →  250  →  125  →  63  →  32  →  16  →  8  →  4  →  2  →  1
                    10 looks
1,000,000 pages →  about 20 looks
1,000,000,000   →  about 30 looks
```

Doubling the data adds **one** look. This is **O(log n)**, and it is the reason a database index can find one row among a billion in a blink.

### The usual version and its problem

Most people learn binary search as "find the target, return its index, or −1 if absent." That works, but it hides a trouble. Take this sorted array, with duplicates:

```
index   0   1   2   3   4   5   6    7
value   1   3   5   5   5   8   10   13
```

Ask for 5. A classic search might land on index 3, or 2, or 4. All three hold a 5. **Which one did you want?** Usually you want the *first* (to know where the run of 5s begins) or the *last* (to know where it ends), or the *count* of 5s. Plain "find it" cannot answer these cleanly. And if 5 is missing, say you ask for 6, you often want to know **where it would be inserted**, which "return −1" throws away.

### A better question: find the boundary

Change the question. Instead of "where is 5?", ask a yes/no question about **every** index:

> **Is `a[i] ≥ 5`?**

Answer it for the whole array:

```
index    0    1    2    3    4    5    6    7
value    1    3    5    5    5    8   10   13
a[i]≥5   F    F    T    T    T    T    T    T
                   ↑
            the flip happens here
```

Because the array is sorted, the answers always read **false, false, … false, true, true, … true**. There is exactly one flip. The index where it flips, the first `T`, is index 2: **the first position holding something ≥ 5.** That is the **lower bound** of 5.

This reframing is the most useful idea in binary search. You are not hunting for a value. You are hunting for the **place where a yes/no answer changes**. Everything else follows:

| You want | Ask this yes/no question | Answer |
|---|---|---|
| First index of 5 | `a[i] ≥ 5` | first `T` (index 2) |
| Where to insert 5 and keep order | `a[i] ≥ 5` | same index 2 |
| First index strictly after the 5s | `a[i] > 5` | first `T` (index 5) |
| Last index of 5 | `a[i] > 5`, then minus 1 | 5 − 1 = 4 |
| Count of 5s | (first `a[i] > 5`) − (first `a[i] ≥ 5`) | 5 − 2 = 3 |

One template, written once, answers all of them.

### The template

We search a **half-open range** `[lo, hi)`: `lo` is included and `hi` is *not*. Start with `lo = 0` and `hi = n`. The answer can be any index from 0 to n, where n means *"nothing qualifies, insert at the end"*.

```python
def lower_bound(a, t):
    lo, hi = 0, len(a)          # answer is somewhere in [lo, hi]
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] >= t:         # mid could be the answer
            hi = mid
        else:                   # mid is too small, answer is after it
            lo = mid + 1
    return lo

lower_bound([1, 3, 5, 5, 5, 8, 10, 13], 5)   # 2
```

Two lines carry all the meaning:

- `hi = mid` when the answer **might be** `mid` (we keep `mid` inside the range)
- `lo = mid + 1` when `mid` is **definitely not** the answer (we skip past it)

### Why the range never gets stuck

A famous bug in binary search is an infinite loop. This template cannot loop forever: with `lo < hi`, `mid` is strictly less than `hi`, so `hi = mid` shrinks the range, and `lo = mid + 1` shrinks it too. **Every pass makes the range smaller by at least one**, so it must finish.

### The cost

```
each pass halves [lo, hi)      →  at most about log₂(n) + 1 passes
extra memory                   →  a few integers

time    O(log n)
space   O(1)
```

For eight items that is at most 4 passes. For a billion, about 31.

### Reading the diagram

The picture shows the eight values with a small **F or T under each cell**. That row of letters is the yes/no answer to *"is a[i] ≥ 5?"*. Notice it is two blocks: F F, then T T T T T T. Binary search never computes the whole row. It only asks about a few cells and uses the fact that the row has this two-block shape to know where the flip is. Before the next step, point at the flip yourself and say its index.

### What an interviewer will push on

*"Find the first and last position of a target in a sorted array."* "I run the same boundary search twice: the first index with `a[i] ≥ t`, and the first index with `a[i] > t` minus one. If the first lands beyond the array or on a value that isn't `t`, the target is absent. Both are O(log n)."

*"Why half-open ranges?"* "With `[lo, hi)`, `hi` is a valid answer meaning 'none qualify', the loop condition is simply `lo < hi`, and the two updates `hi = mid` and `lo = mid + 1` never leave the range empty by accident."

> **New words**
> - **Binary search:** repeatedly checking the middle of a sorted range and discarding the half that cannot contain the answer.
> - **Lower bound:** the first index whose value is at least the target.
> - **Half-open range `[lo, hi)`:** includes `lo` and excludes `hi`.
> - **O(log n):** the work grows by one step each time the data doubles.

### Check yourself

**1. In `[2, 4, 4, 9]`, what is the lower bound of 4, and of 5?**
Of 4 it is index 1, the first value ≥ 4. Of 5 it is index 3, the first value ≥ 5, which is 9.

**2. What does a lower bound equal to `len(a)` tell you?**
Every element is smaller than the target, so it would be inserted at the very end.

## 2
### Looking at the middle

We run the template on `[1, 3, 5, 5, 5, 8, 10, 13]` with `t = 5`. The range is `[0, 8)`: every index is still a candidate.

### The state before

```
lo = 0,  hi = 8
mid = (0 + 8) // 2 = 4
```

### The move

Look at one cell only: `a[4] = 5`. Ask the yes/no question: is `5 ≥ 5`? **Yes.**

```
a[mid] ≥ t   →   index 4 might be the answer, or the answer is to its left.
                 hi = mid = 4
```

```
before:  lo=0                        hi=8        range [0, 8)  → 8 candidates
after:   lo=0            hi=4                    range [0, 4)  → 4 candidates
```

Half the array, indexes 4 to 7, has been thrown away with a single comparison.

### Why `hi = mid` and not `mid − 1`

This is the one place to slow down. A "yes" at `mid` means `mid` is **a** position where the condition holds. We want the **first** such position. There might be more `T`s to the left, but `mid` itself could still be the very first one. If we wrote `hi = mid − 1`, we would **throw away a possible answer**.

Picture the T/F row:

```
index   0   1   2   3   4   5   6   7
        F   F   T   T   T   T   T   T
                        ↑ mid = 4 says T
```

Everything to the right of `mid` is also `T` (the row never flips back), so nothing there can be the *first* `T`. Everything at `mid` or to its left remains possible. So the new range is `[lo, mid)`, which has `hi` excluded: `hi = mid`.

### Everything to the right is also true, why?

The array is sorted ascending. If `a[4] ≥ 5`, then `a[5] ≥ a[4] ≥ 5`, and so on. **A true can only be followed by trues.** This property, that the row of answers is monotonic, is the only thing binary search needs. Without it, a "yes" at the middle tells you nothing about the right side.

### Where the diagram stands

The picture marks index 4 with the `mid` pointer and tints it as found, and the `lo` pointer sits at 0. The title above the array repeats the question: *first index with a[i] ≥ 5*. We have not found the answer yet. We have only learned that it is at index 4 or earlier.

### A table to keep as we go

```
 pass │  lo │  hi │ mid │ a[mid] │ a[mid] ≥ 5 ? │ action
──────┼─────┼─────┼─────┼────────┼──────────────┼───────────
  1   │  0  │  8  │  4  │   5    │     yes      │ hi = 4
```

### Computing `mid` safely

`mid = (lo + hi) // 2` is fine in Python, where integers never overflow. In Java, C++ or Go with 32-bit integers, `lo + hi` can exceed 2,147,483,647 for huge arrays and wrap to a negative number, a real bug that lived in the Java standard library for years. The portable form is:

```python
mid = lo + (hi - lo) // 2
```

It gives the same value and cannot overflow, because `hi − lo` is never larger than `hi`. Using it from habit shows the interviewer you know the history.

### What happens with an even-sized range

For `[0, 8)` there are 8 candidates, and the middle is index 4, the *upper* of the two middle cells (3 and 4). Floor division always picks the lower of two middles when counted from `lo`, which, in `[lo, hi)` terms, lands on the upper-middle index. This matters because `mid` must be **strictly less than `hi`** so that `hi = mid` makes progress, and it is, since `lo < hi` guarantees `(lo + hi) // 2 < hi`.

### Reading the diagram

The array is drawn with the **`lo` pointer at index 0 and the `mid` pointer at index 4**, and cell 4 is highlighted. Nothing is dimmed yet, since this is the first look. Predict the next frame: after `hi = 4`, which cells will be dimmed, and where will `mid` fall in the new range `[0, 4)`?

### What an interviewer will push on

*"Why does `hi = mid` and not `hi = mid − 1`?"* "Because `mid` itself might be the first position where the condition is true. A true at `mid` only proves the answer is at `mid` or before it. Dropping `mid` could discard the answer."

> **New words**
> - **Monotonic:** moving in one direction only, here F…F then T…T, never flipping back.
> - **Integer overflow:** a number growing past the largest value a fixed-size integer can hold.

### Check yourself

**1. If `a[mid] ≥ t` is true, what can you say about indexes greater than `mid`?**
They are also true, since the array is sorted. None of them can be the first true, so they are discarded.

**2. Why is `lo + (hi − lo) // 2` preferred in languages with fixed-size integers?**
`lo + hi` can overflow past the maximum integer for very large arrays. `hi − lo` cannot.

## 3
### Narrowing again

The range is now `[0, 4)`: indexes 0, 1, 2 and 3. The cells at 4 to 7 are dimmed, which means they are out of play.

### The state before

```
lo = 0,  hi = 4
mid = (0 + 4) // 2 = 2
```

### The move

Look at `a[2] = 5`. Is `5 ≥ 5`? **Yes**, again.

```
hi = mid = 2
```

```
index   0   1   2   3   4   5   6   7
        F   F   T   .   .   .   .   .          range [0, 2) now: indexes 0 and 1
        lo      mid hi(before)
```

Two more candidates, 2 and 3, were reduced: index 3 is dropped (it is true, but not the first true as long as index 2 is true), and index 2 stays as a possibility **because it is `mid`**, which we keep by writing `hi = mid`.

Wait, why is index 2 still alive if `hi = 2` excludes it? Because the range is half-open: `[0, 2)` holds 0 and 1, and `hi = 2` itself is **a valid final answer** meaning "the first true is at 2". If indexes 0 and 1 turn out to be false, the loop ends with `lo = 2 = hi`, and we return 2. That is how a true at `mid` is "kept": `hi` stands for the best answer found so far.

### The best answer so far

Here is a useful way to see it. Think of `hi` as **the leftmost index known to be true** (or `n` if none is known). Every time we see a true at `mid`, we lower `hi` to it. Every time we see a false at `mid`, we raise `lo` beyond it. The two pointers close in from both sides:

```
        lo  ───────────▶ ... ◀─────────── hi
   all F up to lo−1                       all T from hi onward
```

When they meet, **everything before is false and everything from there on is true**, so the meeting point is exactly the flip.

That is the invariant:

> **Every index below `lo` is false. Every index at or above `hi` is true (or `hi = n`).** The answer is somewhere in `[lo, hi]`.

At the start, `lo = 0` (nothing below it) and `hi = 8 = n` (nothing at or above it), so it holds trivially. Each move preserves it.

### Table so far

```
 pass │  lo │  hi │ mid │ a[mid] │ a[mid] ≥ 5 ? │ action
──────┼─────┼─────┼─────┼────────┼──────────────┼───────────
  1   │  0  │  8  │  4  │   5    │     yes      │ hi = 4
  2   │  0  │  4  │  2  │   5    │     yes      │ hi = 2
```

### Duplicates are why we keep going

You might be tempted to stop here, since `a[2] = 5` is the target. **But index 2 might not be the first 5.** We have not yet checked what is to its left. In this array it is the first 5, but the algorithm does not know that. Duplicates are exactly the reason this template keeps shrinking after a hit: a hit says "the first one is here **or earlier**," not "here."

Compare with the classic search that returns on the first match:

```python
if a[mid] == t:
    return mid        # could be ANY of the 5s
```

For `[5, 5, 5, 5, 5, 5, 5]`, that returns index 3, the middle one, not the first. The boundary template returns 0.

### What the template does on a worst case

Consider a million copies of 5. The classic search might finish in one step. The boundary search still takes about 20 passes, always shrinking left, to prove there is nothing earlier. That cost is the price of answering the *first* question. It is still O(log n).

### Reading the diagram

Cells 4 to 7 are dimmed to show they are gone, the `lo` pointer is still at 0, the `hi` pointer is at 4, and the `mid` pointer is at 2, tinted found. The title still asks for the first index with a[i] ≥ 5. Predict the next pass before reading on: with `[0, 2)`, where is `mid`, and is `a[mid]` big enough?

### What an interviewer will push on

*"Why not return as soon as you see the target?"* "With duplicates that returns an arbitrary copy. To get the first one I keep narrowing toward the left on every true, and the loop ends exactly at the flip point."

*"What invariant does your loop maintain?"* "Everything before `lo` fails the condition, and everything from `hi` on satisfies it. When `lo` meets `hi`, that index is the first one that satisfies it."

> **New words**
> - **Invariant:** a fact that is true at the start and after every pass of the loop.
> - **Leftmost known true:** the role `hi` plays: the smallest index confirmed to satisfy the condition.

### Check yourself

**1. In `[5, 5, 5, 5]` with `t = 5`, what are the `mid` values visited?**
Range `[0, 4)` gives mid 2, then `[0, 2)` gives mid 1, then `[0, 1)` gives mid 0. Each is a true, so `hi` shrinks to 0 and the answer is 0.

**2. What does `hi` represent as the loop runs?**
The leftmost index so far known to satisfy the condition, or `n` if none has been seen.

## 4
### A "no" at last

The range is `[0, 2)`: indexes 0 and 1. The `mid` is 1, the value 3, and for the first time the answer is **no**.

### The state before

```
lo = 0,  hi = 2
mid = (0 + 2) // 2 = 1
```

### The move

`a[1] = 3`. Is `3 ≥ 5`? **No.**

```
a[mid] < t   →   index 1 is definitely too small.
                 So is everything to its left (sorted, so all ≤ 3).
                 lo = mid + 1 = 2
```

```
index   0   1   2   3   4   5   6   7
        F   F   T
            ↑
          mid says F  →  discard 0 and 1 together
```

### Why `lo = mid + 1`

Where the `hi = mid` case keeps `mid`, here we **skip past it**. A false at `mid` proves `mid` is not the first true, because it is not true at all. So `mid` cannot be the answer, and neither can anything before it: those indexes hold values at most `a[mid]`, which is below the target. Moving `lo` to `mid + 1` removes them all.

If we wrote `lo = mid`, then with `lo = 0` and `hi = 1`, `mid = 0`, and a false there would set `lo = 0` again: **the range would never shrink, and the loop would run forever.** The `+ 1` is what guarantees progress on this side.

### The range closes

```
lo = 2,  hi = 2      →   lo < hi is false.  Stop.
```

The loop ends because the range `[2, 2)` is empty. **There is nothing left to check**, and `lo`, which equals `hi`, is the answer: index 2.

### The full trace

```
 pass │  lo │  hi │ mid │ a[mid] │ a[mid] ≥ 5 ? │ action
──────┼─────┼─────┼─────┼────────┼──────────────┼───────────
  1   │  0  │  8  │  4  │   5    │     yes      │ hi = 4
  2   │  0  │  4  │  2  │   5    │     yes      │ hi = 2
  3   │  0  │  2  │  1  │   3    │     no       │ lo = 2
 end  │  2  │  2  │     │        │              │ return 2
```

Three looks, for an array of eight. We expect log₂(8) = 3. ✓

### What if the target were bigger than everything?

Try `t = 20` on the same array. Every cell is false, so the T/F row is all F:

```
 pass │  lo │  hi │ mid │ a[mid] │ ≥ 20 ? │ action
──────┼─────┼─────┼─────┼────────┼────────┼───────────
  1   │  0  │  8  │  4  │   5    │  no    │ lo = 5
  2   │  5  │  8  │  6  │  10    │  no    │ lo = 7
  3   │  7  │  8  │  7  │  13    │  no    │ lo = 8
 end  │  8  │  8  │     │        │        │ return 8
```

It returns **8 = len(a)**, which means "insert at the end." No special case is needed: because `hi` started at `n`, the answer `n` was available all along.

### And smaller than everything?

`t = 0`: every cell is true, so `hi` keeps shrinking: 8 → 4 → 2 → 1 → 0, and the loop ends with `lo = 0 = hi`. The answer is 0: "insert at the front."

### The edge cases to test

```python
a = [1, 3, 5, 5, 5, 8, 10, 13]
assert lower_bound(a, 5) == 2        # first of a run
assert lower_bound(a, 4) == 2        # absent: where it would go
assert lower_bound(a, 0) == 0        # smaller than all
assert lower_bound(a, 20) == 8       # larger than all
assert lower_bound(a, 13) == 7       # the last element
assert lower_bound([], 5) == 0       # empty array
assert lower_bound([7], 7) == 0
assert lower_bound([7], 8) == 1
```

The empty array works too: `lo = hi = 0`, the loop never runs, and 0 is returned.

### Using the standard library

Python ships this exact function:

```python
from bisect import bisect_left, bisect_right

bisect_left(a, 5)     # 2   lower bound:  first a[i] ≥ 5
bisect_right(a, 5)    # 5   upper bound:  first a[i] > 5
```

In an interview you are usually expected to write it by hand, but mentioning `bisect` shows you know the tool exists. In production code, use it.

### Reading the diagram

This frame shows the `lo` pointer at 0, the `mid` pointer at 1, the `hi` pointer at 2, and cells 2 to 7 dimmed. **Cell 1 is tinted as bad**: it is the first "no" we have seen. After this, `lo` jumps to 2, and the two pointers meet. Say what the answer must be before looking at the next step.

### What an interviewer will push on

*"What goes wrong if you write `lo = mid` instead of `lo = mid + 1`?"* "If `mid` equals `lo` and the test fails, `lo` doesn't change, so the range doesn't shrink and the loop never ends. The `+ 1` is what guarantees progress."

*"What does your function return for a target larger than everything?"* "`len(a)`, the insertion point at the end. That's why `hi` starts at `n` and not `n − 1`."

> **New words**
> - **Insertion point:** the index at which a value could be inserted to keep the array sorted.
> - **`bisect`:** Python's standard-library module for binary search on sorted lists.

### Check yourself

**1. What does `lower_bound([1, 2, 3], 10)` return, and why?**
3. Every element is smaller than 10, so the answer is the end of the array.

**2. If a false at `mid` is seen, why can everything before `mid` be discarded too?**
The array is sorted, so everything before `mid` is no larger than `a[mid]`, which is already below the target.

## 5
### The answer

The two pointers have met at index 2. **`lo == hi == 2`** is the boundary: the first position where `a[i] ≥ 5`.

### The state

```
lo = 2,  hi = 2
a = [1, 3, 5, 5, 5, 8, 10, 13]
          ↑
       first 5
```

Everything before index 2, which is the 1 and the 3, is below 5. Everything from index 2 on is at least 5. The flip is exactly here.

### One more check before trusting it

If we were searching for a value that might be **absent**, the boundary is not proof the value exists. For `t = 4`, the template also returns 2, since index 2 is the first value ≥ 4, but `a[2] = 5 ≠ 4`. To turn the boundary into "found or not found," add one test:

```python
def find_first(a, t):
    i = lower_bound(a, t)
    if i < len(a) and a[i] == t:
        return i
    return -1
```

**The order of the two conditions matters.** `i < len(a)` must come first, because `i` can be `len(a)`, which is out of range, and `a[i]` would raise an error.

### From the first to the last

The prompt says: *the last occurrence is `lower_bound(t + 1) − 1`*. For integers, the first index holding something ≥ 6 is the first index **after** the run of 5s. Step back one, and you are on the last 5.

```
a = [1, 3, 5, 5, 5, 8, 10, 13]

lower_bound(a, 5) = 2        first 5
lower_bound(a, 6) = 5        first value ≥ 6, which is 8
last 5 = 5 − 1 = 4
count of 5s = 5 − 2 = 3
```

For values that are not integers, such as prices with cents or strings, `t + 1` has no meaning. Use the "strictly greater" question directly, which is what `bisect_right` does:

```python
def upper_bound(a, t):
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] > t:          # only this line differs
            hi = mid
        else:
            lo = mid + 1
    return lo
```

The single change from `>=` to `>` moves the boundary to the end of the run.

### The pattern in one line

Almost every binary search problem is the same loop with a different condition:

```python
def first_true(lo, hi, ok):      # ok(i) is False...False True...True
    while lo < hi:
        mid = (lo + hi) // 2
        if ok(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo
```

Lower bound is `ok = lambda i: a[i] >= t`. Insertion point is the same. The next lessons reuse this exact skeleton, even on questions that have no array at all.

### Cost and tests

```
time    O(log n)      each pass halves the range
space   O(1)
```

```python
a = [1, 3, 5, 5, 5, 8, 10, 13]
assert bisect_left(a, 5) == lower_bound(a, 5)
assert upper_bound(a, 5) - lower_bound(a, 5) == 3     # three 5s
assert find_first(a, 4) == -1                         # absent
assert find_first(a, 13) == 7
```

### Common mistakes

| Mistake | What happens |
|---|---|
| `hi = n − 1` with `while lo < hi` | The last index can never be the answer |
| `lo = mid` | Infinite loop |
| `hi = mid − 1` in the boundary template | Skips a possible answer |
| `a[i]` before `i < len(a)` | Index error when the answer is `n` |
| Binary searching an unsorted array | Silently wrong results |

The last one deserves emphasis: **binary search does not check that the data is sorted.** Run it on unsorted input and it returns an answer with total confidence, and the answer is nonsense.

### The whole answer, in one minute

> "I don't look for the value, I look for the boundary where the question 'is a[i] at least the target?' flips from false to true, which exists because the array is sorted. I keep a half-open range `[lo, hi)`. If the middle is true, the answer is there or to the left, so `hi = mid`. If false, it's strictly to the right, so `lo = mid + 1`. When `lo` meets `hi`, that's the first true. Each pass halves the range, so O(log n) time and O(1) space. The last occurrence is the lower bound of `t + 1`, minus one."

### Reading the diagram

The final frame shows a single pointer, `lo`, at index 2, and cell 2 tinted found. **That one cell is the whole answer**: everything to its left is smaller than 5 and it is the first 5. Try one extra check: say what the picture would show for `t = 6`, and which cell it would point at.

### What an interviewer will push on

*"How do you find how many times a number appears in a sorted array?"* "Two boundary searches: the first index with `a[i] ≥ t` and the first with `a[i] > t`. The difference is the count, in O(log n) total."

*"How do you binary search on something that isn't an array?"* "As long as I can write a yes/no function that flips once, false then true, I can search over any ordered range of candidates. The next lessons do that."

> **New words**
> - **Upper bound:** the first index whose value is strictly greater than the target.
> - **Predicate:** a function that returns true or false, here the yes/no question being searched.

### Check yourself

**1. In `[2, 2, 3, 3, 3, 4]`, how many 3s are there, using boundaries?**
`lower_bound(3) = 2` and `upper_bound(3) = 5`, and 5 − 2 = 3.

**2. Why can't `lower_bound(a, t) == i` alone prove that `t` is in the array?**
It only says where `t` would be inserted. The element there might be larger. You must also check `i < len(a)` and `a[i] == t`.

**3. What breaks if the input array is not sorted?**
The T/F row no longer has a single flip, so discarding half after one look is invalid, and the function returns a wrong answer without any warning.
