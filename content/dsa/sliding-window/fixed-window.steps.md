## 1
### Best three days in a row

Anil runs a small chai stall near Marine Drive in Kochi and has written down how many cups he sold each day for six days:

```
day      Mon  Tue  Wed  Thu  Fri  Sat
cups       2    1    5    1    3    2
index      0    1    2    3    4    5
```

A friend who is thinking of renting the stall asks one question: **what is the best stretch of three days in a row?** Add up every run of three consecutive days and tell me the biggest total.

The runs of three are Mon–Wed, Tue–Thu, Wed–Fri and Thu–Sat. Four of them. Anil adds them by hand: 2+1+5 = 8, then 1+5+1 = 7, then 5+1+3 = 9, then 1+3+2 = 6. **The best is Wed–Fri, with 9 cups.**

That small chore is the whole lesson. It is called a **fixed-size sliding window**, and learning to do it cleverly is the difference between an answer that works on six days and one that works on six crore.

### Name the pieces

A **window** is a run of consecutive elements. Its **size**, here 3, is written `k`. The window **slides** by moving one place to the right at a time. The question asks for the largest sum over all windows of that size.

```
[ 2   1   5 ]  1   3   2         window 0, sum 8
  2 [ 1   5   1 ]  3   2         window 1, sum 7
  2   1 [ 5   1   3 ]  2         window 2, sum 9
  2   1   5 [ 1   3   2 ]        window 3, sum 6
```

With n elements and window size k there are `n − k + 1` windows. For us, 6 − 3 + 1 = 4.

### The direct way

Loop over every starting position and add up k numbers each time:

```python
def best_naive(a, k):
    best = float("-inf")
    for start in range(len(a) - k + 1):
        total = 0
        for i in range(start, start + k):
            total += a[i]
        best = max(best, total)
    return best

best_naive([2, 1, 5, 1, 3, 2], 3)   # 9
```

It is correct. The cost is the number of windows times the work per window, which is **O(n · k).** Six days and k of 3 is 12 additions and nobody cares.

Now Anil's friend wants the best 30 days out of ten years of data:

```
n = 3,650 days,  k = 30        3,621 windows × 30 = 108,630 additions   fine
n = 10,00,000, k = 1,00,000    900,001 windows × 1,00,000
                               = 90,000,000,000 additions               too slow
```

When k is large the direct way collapses.

### Look at what repeats

Put two neighbouring windows next to each other:

```
window 0     [ 2   1   5 ]  1
window 1       2 [ 1   5   1 ]
                   └───┘
                  shared by both
```

**Two of the three numbers are the same.** Adding 1 + 5 again to get window 1 is wasted effort, because we just added it a moment ago to get window 0.

This is the question from the Big-O lesson, *what am I computing more than once?*, and here the answer is very visible. Window 1 is window 0 with **one number removed from the left and one added on the right.**

### The key idea

```
new sum  =  old sum  −  (the element that leaves)  +  (the element that enters)
```

Check it: window 0 sums to 8. Moving to window 1, the 2 leaves and the 1 (Thursday) enters. 8 − 2 + 1 = 7. And 1 + 5 + 1 is indeed 7. **Two operations instead of three.** And it would still be two operations if k were a lakh.

This is the summary of the step: **build the first window once, then update it by what enters and what leaves.**

### In code

```python
def best_window(a, k):
    window = sum(a[:k])            # build the first window once
    best = window
    for r in range(k, len(a)):     # r is the entering element
        window += a[r]             # in
        window -= a[r - k]         # out
        best = max(best, window)
    return best
```

`r` is the index of the element entering on the right. The one leaving is exactly `k` places behind it, `a[r - k]`. That relationship is the whole trick, so say it aloud: **the leaver is k behind the enterer.**

### The cost

```
build the first window     k additions         once
each slide                 2 operations        n − k times
total                      O(k + 2(n − k))  =  O(n)

n = 10,00,000, k = 1,00,000
  naive    90,000,000,000
  sliding       1,000,000        90,000 times less
```

And memory: three variables. **O(1) extra space.**

### Where this applies

Whenever a question is about **a contiguous run of a fixed length**, think of it:

- The best sum of k days, or the highest average of k days
- The maximum number of vowels in any substring of length k
- Whether any window of length k contains a duplicate
- The minimum number of changes needed so that a window of length k is all the same colour

In all of them, the window's answer can be updated when one element enters and another leaves. The next three steps run it on Anil's data one slide at a time.

### Reading the picture

Six cells with the first three highlighted, **a window over indexes 0 to 2.** Beside it a small map titled *state* with two rows: `sum` 8 and `best` 8. Those two numbers are everything the algorithm remembers. Predict the next picture: which cell enters, which leaves and what the two state numbers become.

### What an interviewer will push on

*"Find the maximum sum of any k consecutive elements."* State the O(n·k) approach and spot the overlap between neighbouring windows. Then: "I compute the first window once, and each slide adds the new element and subtracts the one that leaves, so it's O(n) time and O(1) space."

> **New words**
> - **Window:** a contiguous run of elements of an array.
> - **Sliding window:** a technique that moves a window along the array, updating its summary instead of recomputing it.
> - **Fixed-size window:** a window whose length k never changes.

### Check yourself

**1. How many windows of size 4 are there in an array of 10 elements?**
7, which is 10 − 4 + 1.

**2. The window is currently `a[5..9]` and slides one place right. Which element leaves and which enters?**
`a[5]` leaves and `a[10]` enters.

## 2
### Thursday comes in, Monday goes out

The first window is built: Mon, Tue and Wed, summing to **8.** `best` is 8 too, since nothing else has been seen. Now the window moves, and this is the heart of the technique.

### The state before

```
[ 2   1   5 ]  1   3   2
  window 0
  sum = 8,  best = 8
```

### The slide

The index of the entering element is `r = 3`, Thursday's 1. The leaving element is `a[r − k] = a[0]`, Monday's 2.

```
IN    a[3] = 1      window = 8 + 1 = 9    (briefly four elements)
OUT   a[0] = 2      window = 9 − 2 = 7
```

```
        out                in
         ↓                  ↓
[ 2 ]  [ 1   5 ]  [ 1 ]  3   2
  gone   stays      new
          window 1 = 1 + 5 + 1 = 7
```

The window sum is 7. `best` stays 8, because 7 is smaller.

### Add first, then remove

The order, adding before subtracting, looks like a detail and is worth understanding. **For a sum it doesn't matter**: 8 + 1 − 2 and 8 − 2 + 1 are the same. But for other summaries, such as the maximum or a set of distinct letters, the window briefly holds k + 1 elements while you update. Getting into the habit of *in, then out* means the structure never underflows, and it matches the picture of a window growing by one and then trimming.

### A check you can always do

It is a good habit to confirm an incremental update against the definition. The window after the slide is Tue, Wed, Thu, which is `1 + 5 + 1`.

```
update:      8 + 1 − 2   = 7
definition:  1 + 5 + 1   = 7     ✓
```

If these ever disagree in a trace, you have the wrong index for the leaver, which is the usual bug.

### The off-by-one that gets everyone

Here are the two wrong indexes people write for the leaving element, and what each does:

```python
window -= a[r - k - 1]    # one too far back: removes Sunday's number
window -= a[r - k + 1]    # one too far forward: removes a number still inside
```

To get it right without memorising, **count the window**. When `r` is 3 and the window has size 3, the window after the slide holds indexes 1, 2 and 3. So the index that has just left is **0**, which is `r − k = 3 − 3`. The leaver is always the element immediately to the left of the new window: `new_left − 1`, where `new_left = r − k + 1`.

```
new window  [r − k + 1 .. r]  =  [1 .. 3]
leaver is one to the left       =  index 0   =  r − k   ✓
```

### What the window is made of

A way to picture the whole run. Imagine a frame of fixed width moving over a strip of cloth. At any moment you can see k threads. **Each time the frame moves, one thread disappears at the left edge and one appears at the right.** You never need to re-examine the threads in the middle, because they were visible before and are visible now.

### The trace table

```
 r │ in │ out │ window │ best
───┼────┼─────┼────────┼──────
 — │  — │  —  │   8    │  8     (first window, built once)
 3 │  1 │  2  │   7    │  8
```

### What if k is bigger than n?

A boundary worth checking before it bites. If the array has 2 elements and k is 3, **there is no window at all.** `sum(a[:3])` would quietly add what exists and `range(3, 2)` is empty, so the function would return 3 elements' worth of nothing sensible. Decide what you want and write it explicitly:

```python
if k > len(a):
    return None      # or raise ValueError, or 0, as the problem says
```

Asking the interviewer *"what if k is larger than the array?"* is a good early question.

### Reading the picture

The window has moved to cover indexes 1 to 3. **Cell 3 is marked found, because the 1 has just entered, and cell 0 is marked bad, because the 2 has just left.** The pointers `in` and `out` sit under those two cells. The state shows `sum` 7 and `best` 8. Look at the distance between the `in` and `out` pointers: it is exactly k. Check that it is still k in the next picture.

### What an interviewer will push on

*"Walk me through the first two slides."* Use a small table with r, the entering value, the leaving value and the new sum, and show the check against the definition for the first window. Pointing out that the leaver is `a[r − k]` shows you've reasoned about the indexes rather than guessed.

> **New words**
> - **Enter / leave:** the element added at the right edge, and the element dropped at the left edge, when the window slides.
> - **Incremental update:** computing a new result from the previous one and the change, instead of from scratch.

### Check yourself

**1. A window of size 4 has sum 20. The element 3 leaves and 9 enters. What is the new sum?**
26, which is 20 − 3 + 9.

**2. At `r = 7` with k = 3, which index leaves?**
Index 4, which is `r − k`.

## 3
### A new record

The next day Anil sells **3 cups on Friday**, and Tuesday's 1 drops out of the window.

### The state before

```
 2  [ 1   5   1 ]  3   2
      window 1
      sum = 7,  best = 8
```

### The slide

`r = 4`. The element entering is `a[4] = 3`. The element leaving is `a[4 − 3] = a[1] = 1`.

```
IN    window = 7 + 3 = 10
OUT   window = 10 − 1 =  9
```

```
 2  [ 1 ]  [ 5   1   3 ]  2
     out      window 2 = 5 + 1 + 3 = 9
```

Window sum 9. **That is more than the previous best of 8**, so `best` becomes 9. The Wednesday-to-Friday stretch is the best so far.

### Update the best correctly

The line `best = max(best, window)` runs after every slide. It is easy to forget when a branch is added, so keep it in one place right after the update:

```python
window += a[r] - a[r - k]
best = max(best, window)
```

(You can write the in and out as a single expression like this. It does the same thing.)

### Remember where it was

An interviewer may ask: **"not just the sum, but which days?"** Store the start index along with the best:

```python
def best_window_with_start(a, k):
    window = sum(a[:k])
    best, best_start = window, 0
    for r in range(k, len(a)):
        window += a[r] - a[r - k]
        if window > best:
            best, best_start = window, r - k + 1
    return best, best_start

best_window_with_start([2, 1, 5, 1, 3, 2], 3)   # (9, 2)
```

The new start of the window after sliding at `r` is `r − k + 1`. Here it is 2, which is Wednesday. The strict `>` keeps the earliest window if two tie. Use `>=` if the problem wants the latest.

### The average version

"Highest average of k days" is the same problem with a division at the end. **Don't divide inside the loop.** Slide on sums and divide once:

```python
def best_average(a, k):
    return best_window(a, k) / k
```

Dividing at each step would add floating-point rounding error in every slide, and the incremental update compounds it. With integers, summing exactly and dividing last gives an exact answer.

### Negative numbers

Does the technique care about the signs of the numbers? **No.** The update `− leaver + enterer` is valid for any numbers. This is a real contrast with the variable-size window in the next lesson, where positivity matters. For fixed size, the window's size does the job that "positive numbers" does for the variable kind.

```
a = [-3, -1, -4, 2, -2],  k = 2
windows:  -4, -5, -2, 0         best 0
```

If every number is negative, `best` should start from the first window and not from 0. That is why the code initialises `best = window` and not `best = 0`. Starting from 0 would report 0 for an array of all negatives, for a window that doesn't exist.

### Trace so far

```
 r │ in │ out │ window │ best
───┼────┼─────┼────────┼──────
 — │  — │  —  │   8    │  8
 3 │  1 │  2  │   7    │  8
 4 │  3 │  1  │   9    │  9   ◀── new best
```

### Reading the picture

The window is now over indexes 2 to 4, **and the `sum` and `best` entries are both 9.** The new best is the first time the second number changes. Cell 4 is marked found, as it entered, and cell 1 is marked bad as it left. One slide remains. Predict `sum` and say whether `best` will change.

### What an interviewer will push on

*"Return the starting index of the best window, not just the sum."* Track the best start alongside the best sum, updating both when a strictly larger window sum is seen. The start after sliding at r is `r − k + 1`.

> **New words**
> - **Tie-break:** the rule that decides which answer to report when two are equally good.

### Check yourself

**1. Why does `best` start as the first window's sum and not 0?**
If every window sum is negative, a start of 0 would be larger than all of them and would wrongly be reported as the answer.

**2. Why compute a window average by sliding on sums and dividing at the end?**
Dividing in each slide accumulates rounding error. Exact integer sums and one final division are accurate.

## 4
### The last slide, and the answer

Saturday. **Anil sells 2 cups**, Wednesday falls out of the window and the final comparison is made.

### The state before

```
 2   1  [ 5   1   3 ]  2
        window 2
        sum = 9,  best = 9
```

### The slide

`r = 5`. Enters `a[5] = 2`. Leaves `a[5 − 3] = a[2] = 5`.

```
IN    window = 9 + 2 = 11
OUT   window = 11 − 5 =  6
```

Window sum 6, which is less than 9. `best` stays 9.

### The whole run

```
 r │ in │ out │ window │ best
───┼────┼─────┼────────┼──────
 — │  — │  —  │   8    │  8
 3 │  1 │  2  │   7    │  8
 4 │  3 │  1  │   9    │  9
 5 │  2 │  5  │   6    │  9
```

The loop is finished because `r` has reached the end of the array. **The answer is 9: Wednesday to Friday.**

### Count the work

For n = 6 and k = 3:

```
direct way      4 windows × 3 additions   =  12 additions
sliding         3 (first) + 3 slides × 2  =   9 operations
```

It hardly matters for six days. The difference is in the growth. **The direct method grows with n times k, the sliding method with n alone.** Every element enters once and leaves once, which is why the lesson's summary says exactly that: each element is touched twice, however large k is.

### The finished code

```python
def best_window(a, k):
    if k > len(a):
        return None
    window = sum(a[:k])
    best = window
    for r in range(k, len(a)):
        window += a[r] - a[r - k]
        best = max(best, window)
    return best
```

### Tests that catch the usual bugs

```python
assert best_window([2, 1, 5, 1, 3, 2], 3) == 9
assert best_window([5], 1) == 5            # k = n: one window
assert best_window([1, 2, 3], 3) == 6      # loop body never runs
assert best_window([1, 2], 3) is None      # k > n
assert best_window([-2, -5, -1], 2) == -6  # all negative
assert best_window([4, 4, 4, 4], 2) == 8   # ties
```

The second and third are the ones that fail when the initial window is built wrongly. If `k == n` the `for` loop never runs, and the answer must come from the first window alone.

### The pattern beyond sums

The window update works for anything you can add to and remove from. Here are two other fixed-size problems that use the same loop with a different summary.

**Most vowels in any substring of length k:**

```python
def max_vowels(s, k):
    vowels = set("aeiou")
    count = sum(c in vowels for c in s[:k])
    best = count
    for r in range(k, len(s)):
        count += s[r] in vowels
        count -= s[r - k] in vowels
        best = max(best, count)
    return best

max_vowels("abciiidef", 3)   # 3
```

**Does any window of size k contain a duplicate?** The summary is a set, plus a count so that a value present twice isn't removed too early:

```python
from collections import Counter

def has_dup_in_window(a, k):
    seen = Counter()
    for r, x in enumerate(a):
        if seen[x]:
            return True
        seen[x] += 1
        if r >= k - 1:
            seen[a[r - k + 1]] -= 1     # oldest leaves
    return False
```

Same idea: **keep a summary of the window; update it by what enters and leaves.**

### Fixed or variable?

A decision worth being able to make quickly when a new problem arrives:

| The problem says | Window |
|---|---|
| "any k consecutive", "of length exactly k" | **Fixed**: this lesson |
| "longest", "shortest" subarray with a condition | Variable: next lesson |
| "at most k distinct", "sum at least s" | Variable |

If the length is given, it is fixed.

### The whole answer, in one minute

> "A brute force sums every window, which is O(n·k). Neighbouring windows share k − 1 elements, so I compute the first window once, then slide: add the element entering at index r and subtract the one leaving at r − k, tracking the maximum. Each element enters and leaves once, so it's O(n) time and O(1) space. I'd handle k larger than n explicitly and start the best from the first window so all-negative input works."

### Reading the picture

The final frame. **The window covers indexes 3 to 5, with `sum` 6 and `best` still 9.** Cell 5 is found, and cell 2 is bad: the 5, the highest value in the array, has just left. Explain why the best window had to be found before this slide and could not have been rescued by it, then find the window that gives 9 in the original array and highlight it with your finger.

### What an interviewer will push on

*"Does this work if the numbers can be negative?"* "Yes. The update only subtracts the element that leaves and adds the one that enters, so signs don't matter for a fixed window. I'd initialise the best from the first window and not zero."

> **New words**
> - **Summary (of a window):** the value maintained about the elements inside it, such as a sum, a count or a set.

### Check yourself

**1. What does `best_window([3, 1], 2)` return, and does the loop body run?**
4, and the loop body does not run. The first window is the whole array.

**2. What changes in the code to find the highest sum of k consecutive elements in a circular array?**
Treat the array as extended by its first k − 1 elements, so windows can wrap around the end. The slide itself doesn't change.

**3. A problem asks for the longest subarray with sum at most 10. Is this lesson's loop enough?**
No. The length isn't fixed, so the window must grow and shrink. That is the variable-size window of the next lesson.
