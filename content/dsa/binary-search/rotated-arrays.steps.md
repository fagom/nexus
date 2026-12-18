## 1
### A sorted list that was cut and swapped

Imagine the numbers 1, 3, 5, 6, 8, 10, 13 written on a strip of paper in a bakery in Hyderabad, to list the weights of dough batches in order. Someone cuts the strip after the 6 and glues the two pieces back in the opposite order:

```
original:   1   3   5   6   8   10   13
cut here:             ↑
rotated:    8  10  13   1   3    5    6
```

The list is now **rotated**: it is still two sorted runs, but the smaller run has moved behind the larger one. This happens in real life: a circular buffer whose start has moved, a log file that wrapped around, a sorted list stored in a ring.

We are asked: **find 3 in `[8, 10, 13, 1, 3, 5, 6]`.** (We will assume all values are different, which is the usual starting version.)

### Why plain binary search fails

The previous lesson's search needs the whole array sorted, because it relies on the yes/no question flipping once. Here it flips twice. Ask "is `a[i] ≥ 3`?":

```
index    0    1    2    3    4    5    6
value    8   10   13    1    3    5    6
≥ 3?     T    T    T    F    T    T    T
```

True, true, true, **false**, true, true, true. If we look at the middle, `a[3] = 1`, and see it is less than 3, ordinary binary search would say "go right", which happens to be correct here. But with the target 10, it would say the same thing ("1 < 10, go right") and miss the 10 sitting on the left. A look at the middle no longer says which side the target is on.

### What is still true

Rotation breaks the whole array, but it leaves a structure we can use. The array is the **concatenation of two sorted runs**: `[8, 10, 13]` followed by `[1, 3, 5, 6]`, with a single drop between them.

Now pick **any** index `mid` and split the array there into a left part `[lo..mid]` and a right part `[mid..hi]`. The drop is somewhere. It can only be in **one** of the two parts, never both. So:

> **At least one of the two halves around `mid` is perfectly sorted.**

```
[8, 10, 13, 1, 3, 5, 6]     mid at 3
 └ left half ┘└ right ┘
 8 10 13  1    1  3  5  6
 (has the drop)  (sorted!)
```

Here the right half `[1, 3, 5, 6]` has no drop, so it's sorted. The left half `[8, 10, 13, 1]` contains the drop.

### The trick: ask the sorted half

A sorted half is easy to reason about. For a sorted half `[x … y]`, you can decide, with two comparisons, whether the target is inside it:

```
x ≤ target ≤ y   →  the target is in this half, if it is anywhere
otherwise        →  it is in the other half
```

So the strategy is:

1. Look at `mid`. Work out **which half is sorted**
2. Check whether the target lies inside the sorted half's value range
3. If yes, search that half. If no, search the other one
4. Either way, **half the array is discarded**

That is still halving, so still O(log n).

### How to tell which half is sorted

Compare `a[lo]` with `a[mid]`:

```
a[lo] ≤ a[mid]   →   the left half [lo..mid] has no drop: it is sorted
otherwise        →   the drop is in the left half, so the right half is sorted
```

Why? If `a[lo] ≤ a[mid]` and the values only drop once going around the circle, there cannot have been a drop between `lo` and `mid`: a drop would have made `a[mid]` smaller than `a[lo]`. (With distinct values, `a[lo] = a[mid]` only happens when `lo = mid`, a one-element left half, which is trivially sorted.)

### The code

```python
def search_rotated(a, t):
    lo, hi = 0, len(a) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if a[mid] == t:
            return mid
        if a[lo] <= a[mid]:                 # left half is sorted
            if a[lo] <= t < a[mid]:
                hi = mid - 1                # t is in the left half
            else:
                lo = mid + 1
        else:                               # right half is sorted
            if a[mid] < t <= a[hi]:
                lo = mid + 1                # t is in the right half
            else:
                hi = mid - 1
    return -1

search_rotated([8, 10, 13, 1, 3, 5, 6], 3)    # 4
```

This lesson uses an **inclusive** range `[lo, hi]` since we compare against `a[mid]` and can return as soon as we find the target. That is the right choice for "find this exact value," unlike the boundary question in the last lesson.

### The cost

```
each pass discards half the range   →  O(log n) passes
```

```
time    O(log n)
space   O(1)
```

A linear scan would be O(n). For a million batches that is a million looks against about 20.

### Reading the diagram

The picture shows seven cells: `8 10 13 1 3 5 6`, and nothing else is marked yet. Look at the values and **find the drop** between 13 and 1. Everything before it is large and rising, everything after is small and rising. Before the next step, guess which half will turn out to be sorted when the middle is looked at.

### What an interviewer will push on

*"Search for a target in a rotated sorted array."* "At every step one of the two halves around mid is sorted. I find which by comparing `a[lo]` with `a[mid]`, check whether the target falls inside that sorted half's range, and keep that half or discard it. That halves the range each time, so O(log n)."

> **New words**
> - **Rotated sorted array:** a sorted array whose front part has been moved to the back.
> - **Pivot (the drop):** the one place where a value is smaller than the one before it.
> - **Inclusive range `[lo, hi]`:** both ends are part of the search.

### Check yourself

**1. In `[4, 5, 6, 1, 2, 3]`, where is the drop?**
Between 6 and 1, at indexes 2 and 3.

**2. Why can the drop not be in both halves around `mid`?**
There is only one drop in the array, so it lies on one side of `mid` only.

## 2
### The first look

We begin with the whole array: `lo = 0`, `hi = 6`, and `mid = (0 + 6) // 2 = 3`, which holds the value **1**.

### The state before

```
index    0    1    2    3    4    5    6
value    8   10   13    1    3    5    6
         lo             mid            hi
target = 3
```

### Step A: is mid the target?

`a[3] = 1`, and 1 ≠ 3. Not found.

### Step B: which half is sorted?

Compare `a[lo]` with `a[mid]`: `8 ≤ 1`? **No.** So the left half `[8, 10, 13, 1]` is **not** sorted: the drop is inside it, between 13 and 1. Therefore the right half `[1, 3, 5, 6]` **is** sorted.

```
left  [8, 10, 13, 1]   has the drop   → unreliable
right [1, 3, 5, 6]     sorted         → we can reason about it
```

### Step C: is the target inside the sorted half?

The right half runs from `a[mid] = 1` up to `a[hi] = 6`. Is `1 < 3 ≤ 6`? **Yes.**

```
a[mid] < t ≤ a[hi]   →   the target, if present, is in the right half
lo = mid + 1 = 4
```

Why `a[mid] < t` and not `≤`? We already ruled out `a[mid] == t` in step A, so strict is right. And `t ≤ a[hi]` is inclusive because `hi` is still in play.

### The new range

```
index    0    1    2    3    4    5    6
value    8   10   13    1    3    5    6
        ───── discarded ─────  lo        hi
                               4         6
```

Four cells, indexes 0 to 3, are gone with a single comparison. The range went from seven candidates to three.

### Why we were allowed to throw away the unsorted half

That is the part people find strange, so let's be careful. The left half has the drop in it, and we haven't searched it. Yet we can still discard it. **The reason is that a sorted half can positively tell us the target is inside it.** The right half holds exactly the values from 1 to 6. Our target, 3, fits in that range. Since the array has no duplicates, the 3 can only exist once, and if it exists, it must be among the values in the right half's range. The left half holds 8, 10, 13, 1: not a 3 among them anyway, but the reasoning must work even without looking, and it does. A target inside a sorted half's range **must** be in that half if it is in the array at all.

(The 1 at index 3 belongs to both halves, since `mid` is in both. That is why we compare to `a[mid]` and exclude it separately.)

### What if the target were not in the sorted half?

Try the target 10 on the same array. At `mid = 3`, the right half is sorted again, covering 1 to 6, and `1 < 10 ≤ 6` is false. So the target must be in the left half. Set `hi = mid − 1 = 2`. The range is `[8, 10, 13]`, which is a sorted run, and the search finds 10 at index 1. So the same check sends the search left when it needs to go left.

```
target 3:   inside right half's range  → go right
target 10:  outside it                 → go left
target 7:   outside it                 → go left, and it will eventually fail (7 is absent)
```

### Table so far

```
 pass │ lo │ hi │ mid │ a[mid] │ sorted half │ t in its range? │ move
──────┼────┼────┼─────┼────────┼─────────────┼─────────────────┼───────────
  1   │ 0  │ 6  │  3  │   1    │ right       │ 1 < 3 ≤ 6  yes  │ lo = 4
```

### Reading the diagram

The picture shows `lo` at 0, `mid` at 3 and `hi` at 6, and cell 3 is tinted active. The value there, 1, is the **smallest in the array**, and it happens to be right at the drop. Predict which cells will be dimmed in the next frame: only the old left half and the middle, indexes 0 to 3.

### What an interviewer will push on

*"How do you decide which half is sorted?"* "Compare `a[lo]` with `a[mid]`. If `a[lo] ≤ a[mid]`, no drop lies between them, so the left half is sorted. Otherwise the drop is in the left half and the right half must be sorted."

*"Why can you discard the other half?"* "Because the sorted half's two end values bound everything inside it. If the target is within those bounds, then it can only be in that half. If it is outside them, it can only be in the other."

> **New words**
> - **Bounded by its ends:** in a sorted run, every value lies between the first and the last.

### Check yourself

**1. At `lo = 0`, `hi = 6`, `mid = 3` on this array, which half is sorted and why?**
The right half. `a[0] = 8` is greater than `a[3] = 1`, so the drop is in the left half.

**2. If the target were 2 here, which way would the search go?**
Right. The sorted right half spans 1 to 6, and 1 < 2 ≤ 6.

## 3
### The second look

The range is `[4, 6]`: values 3, 5, 6. So `mid = (4 + 6) // 2 = 5`, which holds **5**.

### The state before

```
index    0    1    2    3    4    5    6
value    8   10   13    1    3    5    6
                             lo  mid  hi
                             4    5    6
target = 3
```

### Step A: is mid the target?

`a[5] = 5`, and 5 ≠ 3.

### Step B: which half is sorted?

Compare `a[lo] = 3` with `a[mid] = 5`: `3 ≤ 5`? **Yes.** So the left half, `[3, 5]`, is sorted. (Here the whole range is sorted, since the drop is behind us, so both halves are. The test picks the left one first, and that is fine.)

### Step C: is the target inside the sorted half?

The left half spans `a[lo] = 3` to `a[mid] = 5`. Is `3 ≤ 3 < 5`? **Yes.**

```
a[lo] ≤ t < a[mid]   →   t is in the left half
hi = mid − 1 = 4
```

### Why `a[lo] ≤ t` is inclusive here

Look at the comparison: **`a[lo] ≤ t`**, with the equals sign. The target 3 *equals* `a[lo]`. If we had written `a[lo] < t`, the test would fail and we would go right, away from the 3, and the search would end with "not found." This is the most common bug in this problem. The rule:

> **Include the end you haven't tested yet; exclude the end you have.**

We have already tested `a[mid]` against `t` (step A), so `mid` is excluded: `t < a[mid]`. We have *not* tested `a[lo]`, so `lo` is included: `a[lo] ≤ t`. The mirror image applies for the right half: `a[mid] < t ≤ a[hi]`.

### A subtle case: the equals in `a[lo] ≤ a[mid]`

That earlier comparison also has an equals sign, and for a reason. When the range is down to two cells, `lo` and `mid` are the **same index** (because `mid = (lo + hi) // 2` rounds down). Then `a[lo] == a[mid]`. The left half is a single cell, trivially sorted, so it must count as "sorted." With a strict `<`, we would wrongly treat the right half as the sorted one and go the wrong way.

```
range [4, 5]:  lo = 4, mid = 4, hi = 5
a[lo] ≤ a[mid]  →  3 ≤ 3  true  →  left (one cell) is sorted  ✓
a[lo] <  a[mid] →  3 < 3  false →  would treat the right as sorted  ✗
```

### The range now

```
index    0    1    2    3    4    5    6
value    8   10   13    1    3    5    6
                             lo,hi
                              4
```

Only one cell remains: `lo = hi = 4`.

### Table so far

```
 pass │ lo │ hi │ mid │ a[mid] │ sorted half │ t in its range? │ move
──────┼────┼────┼─────┼────────┼─────────────┼─────────────────┼───────────
  1   │ 0  │ 6  │  3  │   1    │ right       │ 1 < 3 ≤ 6  yes  │ lo = 4
  2   │ 4  │ 6  │  5  │   5    │ left        │ 3 ≤ 3 < 5  yes  │ hi = 4
```

### Compare with the previous lesson

Notice how this loop differs from the boundary template. There, we kept `mid` as a possible answer (`hi = mid`). Here we **exclude** `mid` after testing it (`hi = mid − 1`, `lo = mid + 1`), because we are looking for an exact value and have already compared it. This is why the range is inclusive on both ends, and the loop condition is `lo <= hi`.

```
boundary search:   [lo, hi)   while lo < hi    hi = mid      lo = mid + 1
exact search:      [lo, hi]   while lo <= hi   hi = mid − 1  lo = mid + 1
```

Both are correct. Mixing the two styles in one loop is the usual source of off-by-one errors, so pick one per problem and stay with it.

### Reading the diagram

Cells 0 to 3 are dimmed, and the pointers are `lo` at 4, `mid` at 5 and `hi` at 6, with cell 5 tinted active. The value being compared is 5. Notice that **all three live cells are in sorted order: 3, 5, 6.** The drop is behind us. One step remains: predict where `mid` falls in `[4, 4]`.

### What an interviewer will push on

*"Which ends of the inequality are inclusive?"* "The end I haven't compared with the target yet. After testing `a[mid]` for equality, `mid` is excluded, so `a[lo] ≤ t < a[mid]` on the left and `a[mid] < t ≤ a[hi]` on the right."

> **New words**
> - **Off-by-one error:** a boundary mistake of exactly one position, such as `<` where `≤` was needed.

### Check yourself

**1. Why must the sorted-half test use `a[lo] ≤ a[mid]` and not `<`?**
When `lo` and `mid` are the same index, the two values are equal, and that single cell is a sorted half. A strict test would send the search to the wrong side.

**2. In `a[mid] < t ≤ a[hi]`, why is the left end strict?**
`a[mid]` has already been compared with `t` and found unequal, so `mid` can be left out.

## 4
### Found

The range is a single cell: `lo = hi = mid = 4`. The value there is **3**, which is the target.

### The state

```
index    0    1    2    3    4    5    6
value    8   10   13    1    3    5    6
                            found
```

`a[4] == 3`, so the function returns **4**.

### The whole run

```
 pass │ lo │ hi │ mid │ a[mid] │ sorted half │ t in its range? │ move
──────┼────┼────┼─────┼────────┼─────────────┼─────────────────┼───────────
  1   │ 0  │ 6  │  3  │   1    │ right       │ 1 < 3 ≤ 6  yes  │ lo = 4
  2   │ 4  │ 6  │  5  │   5    │ left        │ 3 ≤ 3 < 5  yes  │ hi = 4
  3   │ 4  │ 4  │  4  │   3    │ —           │ a[mid] == t     │ return 4
```

Three looks for seven cells, which is log₂(7) ≈ 2.8, rounded up to 3. ✓

### A missing target

Run it for 7, which is absent:

```
 pass │ lo │ hi │ mid │ a[mid] │ sorted half │ t in its range?  │ move
──────┼────┼────┼─────┼────────┼─────────────┼──────────────────┼───────────
  1   │ 0  │ 6  │  3  │   1    │ right       │ 1 < 7 ≤ 6   no   │ hi = 2
  2   │ 0  │ 2  │  1  │  10    │ left        │ 8 ≤ 7 < 10  no   │ lo = 2
  3   │ 2  │ 2  │  2  │  13    │ left        │ 13 ≤ 7 < 13 no   │ lo = 3
 end  │ 3  │ 2  │     │        │             │ lo > hi          │ return −1
```

The range becomes empty (`lo > hi`) and the loop stops with `-1`.

### Test inputs worth trying

```python
a = [8, 10, 13, 1, 3, 5, 6]
assert search_rotated(a, 3) == 4
assert search_rotated(a, 8) == 0            # first element
assert search_rotated(a, 6) == 6            # last element
assert search_rotated(a, 10) == 1           # in the big run
assert search_rotated(a, 7) == -1
assert search_rotated([1, 2, 3, 4, 5], 4) == 3    # not rotated at all
assert search_rotated([1], 1) == 0
assert search_rotated([3, 1], 1) == 1       # two cells, lo == mid
assert search_rotated([], 1) == -1
```

The two-cell case `[3, 1]` is the one that catches the `<` versus `≤` bug from step 3.

### A related question: find the minimum

Closely related is *"find the smallest element in a rotated array,"* which is where the drop is. We can find it with the boundary template from the last lesson, using a different yes/no question: **"is `a[i]` ≤ the last element `a[-1]`?"**

```
index    0    1    2    3    4    5    6
value    8   10   13    1    3    5    6
≤ 6?     F    F    F    T    T    T    T
```

False, false, false, then true, true, true, true: **a single flip** again. The first `T` is the minimum.

```python
def find_min_index(a):
    lo, hi = 0, len(a) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] <= a[-1]:
            hi = mid
        else:
            lo = mid + 1
    return lo

find_min_index([8, 10, 13, 1, 3, 5, 6])      # 3
```

Once you know where the minimum is, there is a second way to search: split the array at the drop into two sorted halves, and run an ordinary binary search on whichever half can hold the target. It's two passes but conceptually simpler, and many interviewers accept either.

### When duplicates are allowed

The harder variant allows repeated values, such as `[2, 5, 6, 0, 0, 1, 2]` or the nasty `[1, 1, 1, 1, 0, 1, 1]`. Then `a[lo] == a[mid]` no longer proves the left half is sorted, because the drop could hide among equal values:

```
[1, 1, 1, 0, 1]     lo = 0, mid = 2:   a[lo] == a[mid] == 1
                    but the drop is inside the left half (between the third 1 and 0)
```

When `a[lo] == a[mid] == a[hi]`, we can't tell which side the drop is on, so the safe move is to shrink by one: `lo += 1` (and/or `hi -= 1`). In the worst case, an array of all equal values, that degrades to **O(n)**. This is not a flaw in the algorithm: any algorithm must be O(n) on `[1, 1, 1, 1, 0, 1, 1]`, since the single 0 could be anywhere and nothing smaller than a full scan can find it. A good answer says this.

### Where rotation shows up in real systems

- **Ring buffers**: a circular log whose oldest entry has moved
- **Consistent hashing**: servers placed on a ring, and the successor of a key is a boundary search on the sorted list of server positions, with wrap-around
- **Circular schedules**: a bus timetable that runs from 5 am to 1 am and wraps past midnight

### The whole answer, in one minute

> "A rotated sorted array is two sorted runs, so at any `mid` at least one half is fully sorted. I tell which by comparing `a[lo]` and `a[mid]`. Then I check whether the target lies within that sorted half's two end values. If it does, I keep that half. If not, I keep the other. Either way half the array goes, so O(log n) time and O(1) space. With duplicates, when `lo`, `mid` and `hi` are equal I can only step in by one, so the worst case becomes O(n)."

### Reading the diagram

The final frame shows `lo`, `mid` and `hi` all on index 4, with every other cell dimmed and cell 4 tinted found. The value 3 sits right after the drop, in the small run. Say aloud the three comparisons made on the way: which half was sorted each time, and why the target fell inside it.

### What an interviewer will push on

*"What changes if there are duplicates?"* "When `a[lo] == a[mid] == a[hi]` I can't tell which half is sorted, so I can only drop one end. The worst case goes to O(n), which is unavoidable, since a single different element in a sea of equal ones could be anywhere."

*"How would you find the rotation point?"* "A boundary search with the question 'is a[i] ≤ a[-1]?'. It reads false then true, and the first true is the minimum, which is where the drop is."

> **New words**
> - **Rotation point:** the index of the smallest element, where the array wraps.
> - **Consistent hashing:** placing servers and keys on a ring so adding a server moves few keys.

### Check yourself

**1. What does `search_rotated([4, 5, 6, 7, 0, 1, 2], 0)` return?**
4, the index of 0.

**2. Why is O(n) unavoidable for `[1, 1, 1, 1, 0, 1, 1]` with duplicates?**
The one different element could be anywhere, and equal values give no hint about which side it is on, so every position may have to be checked.

**3. How does the "find the minimum" question become a boundary search?**
Ask "is `a[i] ≤ a[-1]`?". The answers read false for the large run and true from the minimum on, so there is a single flip.
