## 1
### A banana problem with no array to search

Ravi's friend Meena is a parkour fan with a sweet tooth, and she is about to be locked out of a fruit shed in 8 hours. Four piles of bananas lie in it:

```
piles = [3, 6, 7, 11]
```

Each hour she picks **one** pile and eats up to `s` bananas from it, her **speed**. If the pile has fewer than `s` bananas she finishes it and wastes the rest of that hour. She cannot move to another pile in the same hour.

**What is the slowest speed `s` at which she still finishes everything within 8 hours?** Slower is better because she wants to stay comfortable. (This is the problem LeetCode calls *Koko Eating Bananas*.)

### Try some speeds by hand

For a speed `s`, a pile of `p` bananas takes `ceil(p / s)` hours. Add them up.

```
speed 11:  ceil(3/11)+ceil(6/11)+ceil(7/11)+ceil(11/11) = 1+1+1+1 =  4 hours   fits
speed  6:  1 + 1 + 2 + 2                                          =  6 hours   fits
speed  4:  1 + 2 + 2 + 3                                          =  8 hours   fits (just)
speed  3:  1 + 2 + 3 + 4                                          = 10 hours   too slow
speed  1:  3 + 6 + 7 + 11                                         = 27 hours   too slow
```

The answer sits between 3 and 4: **speed 4** is the slowest that works.

### The trouble: there is no formula

Notice we found the answer by *trying*. We have no formula that goes from the piles and the time limit straight to the speed, because of the "wasted partial hour" rounding. We can't rearrange an equation to solve for `s`.

But we have something just as good. Given **any** speed, we can **check** it quickly:

```python
def hours_needed(piles, s):
    return sum((p + s - 1) // s for p in piles)    # ceil(p / s)
```

`(p + s − 1) // s` is a well-known integer trick for rounding up without floating point. This takes O(n) for n piles.

So the question has changed shape. We are no longer *computing* the answer. We are *searching* for it among candidate speeds, with a cheap test.

### The candidates form a sorted list

What are the possible answers? Speeds from 1 up to the largest pile, 11. (A speed above 11 gains nothing, since every pile already takes one hour.)

```
candidate speeds:  1  2  3  4  5  6  7  8  9  10  11
```

That is a sorted list of 11 numbers. We do not need to build it in memory: it is just the range 1 to 11. But in our mind it is an array, and we can binary search an array.

### Linear is already possible, binary is better

The naive plan: try 1, then 2, then 3, … and stop at the first that fits. For this input it stops at 4. But piles in the real problem hold up to a billion bananas, so the candidate range could be a billion speeds, each test costing O(n). Far too slow.

The better plan is binary search over the speeds. That is the whole lesson: **binary search does not need an array of data. It needs an ordered range of candidate answers and a way to test one.**

### The recipe

1. Decide the range of possible answers: `[lo, hi]`
2. Write a function `feasible(x)` that says whether `x` works
3. Make sure it flips once (monotonic, next step)
4. Use the first-true boundary template from the bounds lesson

### The code

```python
def min_speed(piles, h):
    lo, hi = 1, max(piles)
    while lo < hi:
        mid = (lo + hi) // 2
        if hours_needed(piles, mid) <= h:     # fits: try slower
            hi = mid
        else:                                 # too slow: need faster
            lo = mid + 1
    return lo

min_speed([3, 6, 7, 11], 8)     # 4
```

It is the same skeleton as the last lesson. The only new piece is that `a[mid] >= t` has become `hours_needed(piles, mid) <= h`.

### The cost

```
number of passes   ≈ log₂(M)        M = the largest pile = size of the answer range
cost of each pass  = O(n)           one call to hours_needed

time    O(n log M)
space   O(1)
```

With a million piles and speeds up to a billion, that is 30 passes of a million operations: 30 million, against up to a billion tries for the linear plan.

### Reading the diagram

Two rows of cells are drawn. The top, titled *piles*, holds 3, 6, 7, 11. The bottom, titled *candidate speeds*, holds 1 to 11. **The bottom row is the thing we binary search.** We never read the piles to decide where to look. We read them only inside the check. Before the next step, work out which speed in the bottom row you expect to be the answer, then see if the search agrees.

### What an interviewer will push on

*"Koko eating bananas."* "The answer is a speed between 1 and the largest pile. For a given speed I can compute the hours needed in O(n). Since a faster speed never takes more hours, feasibility flips once, so I binary search the speed for the first value that fits, in O(n log max)."

> **New words**
> - **Binary search on the answer:** searching a range of candidate answers using a quick test, instead of searching data.
> - **Feasibility check:** a function that says whether a candidate answer satisfies the constraints.
> - **Ceiling division:** dividing and rounding up, done on integers as `(p + s − 1) // s`.

### Check yourself

**1. How many hours does speed 5 need for `[3, 6, 7, 11]`?**
1 + 2 + 2 + 3 = 8 hours.

**2. Why is the upper end of the candidate range the largest pile?**
At that speed every pile takes exactly one hour, and going faster saves nothing.

## 2
### The flip

Before we trust binary search, we must check its one requirement: **the yes/no answers must flip only once.** Here is the argument, and then the picture.

### The claim

> If speed `s` finishes in time, every speed **faster** than `s` also finishes in time.

Why? A faster eater takes no more hours on any pile. For each pile, `ceil(p / s)` is non-increasing as `s` grows. A sum of non-increasing numbers is non-increasing. So the total hours never go up as the speed goes up.

```
speed     1    2    3    4    5    6    7    8    9   10   11
hours    27   14   10    8    8    6    5    5    5    5    4
fits 8?   F    F    F    T    T    T    T    T    T    T    T
```

Let me verify a few of those, to be sure:

```
speed 2:  ceil(3/2)=2, ceil(6/2)=3, ceil(7/2)=4, ceil(11/2)=6   → 2+3+4+6 = 15
```

So the hours at speed 2 are 15, not 14. Let's recompute the whole row carefully:

```
speed  1:  3 + 6 + 7 + 11                  = 27
speed  2:  2 + 3 + 4 + 6                   = 15
speed  3:  1 + 2 + 3 + 4                   = 10
speed  4:  1 + 2 + 2 + 3                   =  8
speed  5:  1 + 2 + 2 + 3                   =  8
speed  6:  1 + 1 + 2 + 2                   =  6
speed  7:  1 + 1 + 1 + 2                   =  5
speed  8:  1 + 1 + 1 + 2                   =  5
speed 11:  1 + 1 + 1 + 1                   =  4
```

The hours are 27, 15, 10, 8, 8, 6, 5, 5, 5, 5, 4. They go **down or stay level**, never up. ✓

Checking against 8 hours, the row of answers is:

```
speed     1    2    3    4    5    6    7    8    9   10   11
fits?     F    F    F    T    T    T    T    T    T    T    T
                          ↑
                    the first true: speed 4
```

**False, false, false, then true all the way.** The picture in the lesson shows exactly that shape: three F's, then eight T's.

### This is the same shape as before

It is the very shape from the first lesson in this module, where `a[i] ≥ 5` read F F T T T T T T. The difference is that the "array" here is the list of speeds, and the question `fits?` replaces `a[i] ≥ t`. **The template cannot tell the difference**, and does not need to.

### How to prove monotonicity in an interview

This is the step interviewers care about most, more than the code. For any "search on the answer" problem, say a sentence of this form:

> "If **x** works, then anything **easier** than x works too."

| Problem | Statement |
|---|---|
| Eating speed | If speed `s` works, so does any faster speed |
| Ship packages in D days, capacity `c` | If capacity `c` works, any larger capacity works |
| Split an array into k parts, minimising the largest sum | If a limit `L` works, any larger limit works |
| Place k cows as far apart as possible, distance `d` | If gap `d` is possible, any smaller gap is possible |

In the last row the direction is reversed (it's true for small and false for large), so we search for the **last true** instead of the first. The idea does not change.

### When it fails

Not every question flips once. "Is `x` prime?" does not: the answers are F, T, T, F, T, F, T, F, F, F, T… There is no ordering to exploit. And a check that is *not* monotonic can be silently wrong: binary search would still return some number and look confident. **Always state the monotonic claim before writing the loop.**

### The picture of the idea

Think of a dimmer switch with a "just bright enough" setting. Below the threshold the room is too dark, and above it the room is bright enough. You do not need to test every level. You need the *threshold*, and a monotone switch means you can find it by halving.

```
speed:   1  2  3 | 4  5  6  7  8  9  10  11
                  ↑
      too slow    |    fast enough
                 threshold = the answer
```

### What the range looks like

We start with `lo = 1`, `hi = 11`, and as the picture uses 0-based positions in the speed list, it speaks of the range `[0, 11)`: eleven positions, 0 to 10, standing for speeds 1 to 11. The position and the speed differ by one, and the lesson displays both ways. In code with `lo = 1`, `hi = max(piles)`, we use speeds directly, with no off-by-one translation needed.

Is the answer guaranteed to be in this range? `hi = max(piles)` always fits (each pile takes 1 hour, so the total is the number of piles, which must be ≤ h for the problem to have a solution at all, a standard guarantee). So `hi` is always a valid answer, which is exactly what the template wants: `hi` is a known true.

### Reading the diagram

Under each speed, a small letter F or T is drawn: F, F, F, T, T, T, T, T, T, T, T. **The change from F to T is at the fourth cell, speed 4.** The algorithm will never evaluate all eleven cells, only a few. It trusts the shape. Say aloud why the shape is guaranteed before reading on.

### What an interviewer will push on

*"How do you know binary search is valid here?"* "Because feasibility is monotonic: a faster speed never takes more hours, since each pile's time ceil(p/s) is non-increasing in s, and a sum of non-increasing terms is non-increasing. So the answers read false then true, and there's a single boundary."

> **New words**
> - **Monotonic feasibility:** if a candidate works, every easier candidate works too.
> - **Threshold:** the point where feasibility changes from no to yes.

### Check yourself

**1. If speed 6 works, must speed 9 work?**
Yes. A faster eater never needs more hours.

**2. Is "is x prime?" suitable for binary search over x? Why not?**
No. Its answers do not form one block of falses and one block of trues, so a look at the middle says nothing about either side.

## 3
### First look: speed 6

The range is the full list of candidates. In the picture's terms it is `[0, 11)`, and the middle position is 5, which stands for **speed 6**.

### The state before

```
speeds:  1  2  3  4  5  6  7  8  9  10  11
         lo             mid               hi
lo = 1 (position 0),  hi = 11,  mid = (1 + 11) // 2 = 6
```

### The check

How many hours at speed 6?

```
pile  3:  ceil(3/6)  = 1
pile  6:  ceil(6/6)  = 1
pile  7:  ceil(7/6)  = 2
pile 11:  ceil(11/6) = 2
total                = 6 hours
```

6 ≤ 8: **it fits.**

### The move

A speed that fits is **a possible answer**, and so is anything slower that still fits. We want the *slowest* that works, so the answer is at 6 or to its left:

```
fits  →  hi = mid = 6
```

Exactly as in the bounds lesson: a true at `mid` means `hi = mid`. The speeds 7 to 11 are discarded, because they are *also* fast enough but *faster* than 6, and we want the slowest.

```
speeds:  1  2  3  4  5  6  7  8  9  10  11
         lo             hi  ───── dropped ─────
```

### A subtle point about "fits"

6 hours is less than the allowed 8. That means Meena has **two spare hours**, and it suggests that a slower speed might still work. That is exactly why we move left. The test is `<= h` and not `== h`. We never need the hours to match the limit exactly, only to stay within it.

### Each check is a full pass over the piles

It is worth being explicit about the cost of one look. In the array version of binary search, one look at `mid` was a single comparison: O(1). Here one look calls `hours_needed`, which loops over all n piles: **O(n)**. So the total is the number of looks (log M) times the cost per look (n). That is why the complexity is O(n log M) and not O(log M).

```
array search:      log n looks × O(1) per look  = O(log n)
search on answer:  log M looks × O(n) per look  = O(n log M)
```

### Table so far

```
 pass │ lo │ hi │ mid │ hours at mid │ fits (≤ 8)? │ action
──────┼────┼────┼─────┼──────────────┼─────────────┼───────────
  1   │ 1  │ 11 │  6  │      6       │    yes      │ hi = 6
```

### A common speed-up for the check

The check can stop early. If the running total of hours already exceeds `h`, there is no need to finish the loop:

```python
def fits(piles, s, h):
    total = 0
    for p in piles:
        total += (p + s - 1) // s
        if total > h:
            return False
    return True
```

This does not change the worst case, but it saves time on obviously-too-slow speeds, which is half the checks in a typical run.

### What the check looks like in code form

Here is the full routine with the check separated out, which is the style interviewers like, because it shows the two ideas, *search* and *test*, apart:

```python
def min_speed(piles, h):
    def fits(s):
        return sum((p + s - 1) // s for p in piles) <= h

    lo, hi = 1, max(piles)
    while lo < hi:
        mid = (lo + hi) // 2
        if fits(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo
```

The `fits` function is the **predicate** from the previous lesson, written as a closure over `piles` and `h`.

### Reading the diagram

The `lo` pointer is at the start of the speeds row, the `mid` pointer sits on the cell for speed 6, and that cell is tinted found. The caption says it fits within 6 hours. The cells to the right, speeds 7 to 11, are about to be dimmed. Before the next frame, predict the next `mid`: the range will be positions 0 to 5.

### What an interviewer will push on

*"What is the cost of one probe?"* "One feasibility check is a pass over the piles, O(n). With log of the largest pile probes, the total is O(n log M)."

*"Why `hours <= h` and not `==`?"* "A speed that finishes early is still valid, so feasibility is 'at most h hours'. Using equality would break the monotonic shape."

> **New words**
> - **Probe:** one evaluation of the feasibility check at a candidate answer.
> - **Predicate:** the yes/no function searched over.

### Check yourself

**1. After speed 6 fits, which candidates are discarded and why?**
Speeds 7 to 11. They also fit, but are faster than 6, and we want the slowest speed that works.

**2. How many hours does speed 7 need for these piles?**
1 + 1 + 1 + 2 = 5 hours.

## 4
### A speed that is too slow

The range is now positions `[0, 5)`, which are speeds 1 to 5, and the middle is position 2, which is **speed 3**.

### The state before

```
speeds:  1  2  3  4  5
         lo    mid   hi
lo = 1,  hi = 6 (the known-good speed),  mid = (1 + 6) // 2 = 3
```

### The check

```
pile  3:  ceil(3/3)  = 1
pile  6:  ceil(6/3)  = 2
pile  7:  ceil(7/3)  = 3
pile 11:  ceil(11/3) = 4
total                = 10 hours
```

10 > 8: **too slow.**

### The move

Speed 3 fails, and so does any speed slower than it (1 and 2), because slower is never better. The answer must be **faster than 3**:

```
doesn't fit  →  lo = mid + 1 = 4
```

```
speeds:  1  2  3 | 4  5  6
         ─ dropped ─  lo  hi
```

Three speeds, 1, 2 and 3, are gone with one probe. The remaining candidates are 4, 5 and 6, with 6 known to work.

### The mirror image

This is the false case of the template: `lo = mid + 1`. It is the exact counterpart of step 3. There, a true shrank the range from the right. Here a false shrinks it from the left. Each probe, whichever way it answers, removes about half of what remains. **That is the entire engine.**

### Why 10 hours matters

The check returned 10, and the limit is 8. Two hours over. Does that tell us how far to jump? It might seem that it does: a slower speed is 2 hours over, so the answer is probably "a bit faster". But binary search **deliberately ignores** that information, and just uses the yes/no answer. Using the amount of excess to guess the next probe would be a different algorithm (such as interpolation search), faster in friendly cases and fragile in bad ones. The robust approach, the one that interviewers expect, is to use only the sign.

### The invariant

> **Every candidate below `lo` is infeasible. Every candidate at or above `hi` is feasible.** The answer is in `[lo, hi]`.

After this step: speeds 1, 2, 3 are below `lo = 4` and infeasible (speed 3 has been checked, and 1 and 2 are slower still). Speeds 6 and up are at or above `hi = 6` and feasible. ✓

### Table so far

```
 pass │ lo │ hi │ mid │ hours at mid │ fits (≤ 8)? │ action
──────┼────┼────┼─────┼──────────────┼─────────────┼───────────
  1   │ 1  │ 11 │  6  │      6       │    yes      │ hi = 6
  2   │ 1  │  6 │  3  │     10       │    no       │ lo = 4
```

### What if the very slowest candidate already works?

Consider piles `[1, 1, 1]` with `h = 10`. Speed 1 takes 3 hours, which fits. The first probe at `mid = 1` (`lo = 1`, `hi = 1`) never even runs, because `lo < hi` is already false. The function returns 1 right away. The template handles that case with no special code.

### What if nothing works?

The problem guarantees `h ≥ len(piles)`, so speed `max(piles)` always works. If that guarantee were missing (say `h = 2` for 4 piles), `hi` would be a lie and the function would return a speed that doesn't work. **A search-on-answer function is only as honest as its initial `hi`.** In an interview, state the assumption: "I assume `hi` is feasible."

### Reading the diagram

The `lo` pointer is at the start of the speeds, the `mid` pointer sits at speed 3 and the `hi` pointer at the old boundary. **Cell 3 is tinted bad**: speed 3 takes 10 hours. The cells for speeds 6 and up are dimmed, since they were discarded in step 3. Predict the next middle: with `lo = 4` and `hi = 6`, where does it land?

### What an interviewer will push on

*"Why does your search ignore how far over the limit a speed is?"* "Binary search only needs the yes/no outcome. Using the size of the miss to guess a jump would be interpolation, which is faster on well-behaved data but can degrade to linear on skewed input. Halving is the guarantee."

> **New words**
> - **Infeasible:** a candidate that fails the check.
> - **Interpolation search:** guessing the next probe from the values, instead of always halving.

### Check yourself

**1. At speed 3 the hours are 10. Which candidates does that rule out?**
Speeds 1, 2 and 3, since slower speeds need at least as many hours.

**2. What assumption must hold for `hi = max(piles)` to be a safe starting point?**
That the limit `h` is at least the number of piles, so that one hour per pile suffices.

## 5
### Speed 5

The range is `[4, 6)` in speed terms: candidates 4 and 5, with 6 as the known-good boundary. The middle is `(4 + 6) // 2 = 5`: **speed 5.**

### The state before

```
speeds:      4    5    6
            lo   mid   hi
```

### The check

```
pile  3:  ceil(3/5)  = 1
pile  6:  ceil(6/5)  = 2
pile  7:  ceil(7/5)  = 2
pile 11:  ceil(11/5) = 3
total                = 8 hours
```

8 ≤ 8: **it fits**, exactly on the limit.

### The move

```
fits  →  hi = mid = 5
```

The answer is 5 or something slower that still fits. Only speed 4 remains below.

### Exactly on the limit counts

This is the case that tests whether you wrote `<=` or `<`. The time is exactly 8, and the allowance is *within* 8 hours. A strict `<` would call it infeasible and push the answer up to 6, **a wrong answer**. Boundary equality is a favourite place for interview bugs, so read the statement: "within h hours" means `≤ h`.

```
hours <  h   →  speed 6      ✗ wrong
hours <= h   →  speed 4      ✓ right
```

### Rounding makes some speeds look equal

Notice that speeds 4 and 5 both take 8 hours:

```
speed 4:  1 + 2 + 2 + 3 = 8
speed 5:  1 + 2 + 2 + 3 = 8
```

Because of the rounding up, a small change in speed does not always change the total time. The function from speed to hours is a **staircase**, not a smooth curve, with flat stretches. That does not hurt the search: it needs hours to be non-increasing, and flat is fine. It matters, though, for the answer: among the speeds that take 8 hours, we want the **smallest**, which is why on a true we move `hi` left instead of stopping.

```
speed:   1   2   3   4   5   6   7   8   9  10  11
hours:  27  15  10   8   8   6   5   5   5   5   4
              flat stretch ──┘
```

A search that stopped the moment hours equalled `h` would return 5 here, not 4. So we keep going.

### Table so far

```
 pass │ lo │ hi │ mid │ hours at mid │ fits (≤ 8)? │ action
──────┼────┼────┼─────┼──────────────┼─────────────┼───────────
  1   │ 1  │ 11 │  6  │      6       │    yes      │ hi = 6
  2   │ 1  │  6 │  3  │     10       │    no       │ lo = 4
  3   │ 4  │  6 │  5  │      8       │    yes      │ hi = 5
```

### A variation with the roles reversed

Many problems ask for the **largest** value that works, and not the smallest. Example: *"place 3 cows in stalls at positions [1, 2, 4, 8, 9] so that the minimum distance between any two is as large as possible."* Here a small gap is easy and a large gap is hard: the answers read **true, true, … true, false, false.**

The template flips: look for the **last true**:

```python
def last_true(lo, hi, ok):        # ok: True...True False...False
    while lo < hi:
        mid = (lo + hi + 1) // 2  # round UP, or the loop can stall
        if ok(mid):
            lo = mid              # mid works, try bigger
        else:
            hi = mid - 1
    return lo
```

Two details change: `mid` rounds **up**, and the moves are `lo = mid` and `hi = mid − 1`. Rounding up is essential. With `lo = 3, hi = 4`, rounding down gives `mid = 3`, and a true there sets `lo = 3` again, a loop that never ends.

### Reading the diagram

The `lo` pointer is at speed 4, the `mid` pointer on speed 5, and the `hi` pointer on speed 6. **Speed 5 is tinted found**, and the caption says it needs 8 hours, which fits. Everything from 6 upward is dimmed. Only two candidates remain: 4 and 5. Predict the final probe.

### What an interviewer will push on

*"What if the problem asks for the maximum value that works?"* "Then feasibility reads true then false, so I search for the last true: round `mid` up, set `lo = mid` on a true and `hi = mid − 1` on a false. Rounding down would loop forever when `lo` and `hi` are adjacent."

> **New words**
> - **Staircase function:** a function that changes in steps with flat stretches between them.
> - **Last true:** the final candidate that passes, searched when feasibility flips from yes to no.

### Check yourself

**1. Why is `hours < h` wrong for "finish within h hours"?**
It rejects a speed that takes exactly `h` hours, which is allowed, and so can return a speed that is too high.

**2. In the last-true template, why must `mid` round up?**
When `lo` and `hi` are adjacent and `mid` rounds down to `lo`, a true leaves `lo = mid` unchanged and the loop never ends.

## 6
### Speed 4

The range is `[4, 5)`: only candidate 4, with 5 known good. The middle is `(4 + 5) // 2 = 4`: **speed 4.**

### The state before

```
speeds:      4    5
            lo   hi
             mid
```

### The check

```
pile  3:  ceil(3/4)  = 1
pile  6:  ceil(6/4)  = 2
pile  7:  ceil(7/4)  = 2
pile 11:  ceil(11/4) = 3
total                = 8 hours
```

8 ≤ 8: **it fits.**

### The move

```
fits  →  hi = mid = 4
```

Now `lo = 4` and `hi = 4`. The range is empty (`lo < hi` is false), and the loop ends.

### Why we are sure 3 is not an answer

The invariant says every speed below `lo` is infeasible. We learned in step 4 that speed 3 takes 10 hours, so 3, 2 and 1 fail. Everything from `hi = 4` upward is feasible. **There is nothing between them**, so 4 is the smallest working speed. We never had to probe 1 or 2, because 3 failing already guaranteed it.

### Check the answer from both sides

It is good practice to confirm the boundary directly, once, by hand, to catch an off-by-one:

```
speed 4  → 8 hours   fits    ✓
speed 3  → 10 hours  fails   ✓
```

A working speed just before a failing one: that is exactly what "smallest feasible" means. In tests you can assert both:

```python
s = min_speed([3, 6, 7, 11], 8)
assert hours_needed([3, 6, 7, 11], s) <= 8
assert hours_needed([3, 6, 7, 11], s - 1) > 8
```

This pair of assertions is a good property check for any search-on-answer function: the answer works, and the next smaller does not.

### The full trace

```
 pass │ lo │ hi │ mid │ hours at mid │ fits (≤ 8)? │ action
──────┼────┼────┼─────┼──────────────┼─────────────┼───────────
  1   │ 1  │ 11 │  6  │      6       │    yes      │ hi = 6
  2   │ 1  │  6 │  3  │     10       │    no       │ lo = 4
  3   │ 4  │  6 │  5  │      8       │    yes      │ hi = 5
  4   │ 4  │  5 │  4  │      8       │    yes      │ hi = 4
 end  │ 4  │  4 │     │              │             │ return 4
```

Four probes for eleven candidates, since log₂(11) ≈ 3.5. The linear plan would have probed 1, 2, 3, 4: also four here, but only because the answer was early. If the answer had been 11, linear would take eleven probes while binary stays at four.

### Edge cases

```python
assert min_speed([3, 6, 7, 11], 8) == 4
assert min_speed([30, 11, 23, 4, 20], 5) == 30     # one hour per pile: need the max
assert min_speed([30, 11, 23, 4, 20], 6) == 23
assert min_speed([5], 5) == 1                       # one pile, plenty of time
assert min_speed([1000000000], 2) == 500000000      # large values: still ~30 probes
```

The fourth case shows `lo == hi` at the start of the second pass; the last shows why binary search matters, since linear would try half a billion speeds.

### Other problems with the same shape

Once you can see this skeleton, a whole family opens up:

| Problem | The answer being searched | The check |
|---|---|---|
| Koko eating bananas | Speed | Total hours at that speed ≤ h |
| Capacity to ship packages in D days | Ship capacity | Greedy packing needs ≤ D days |
| Split array, minimise the largest sum | The limit L | Greedy split needs ≤ k parts |
| Aggressive cows | The minimum gap | Greedy placement fits k cows (last true) |
| Minimum days to make m bouquets | Number of days | Count bouquets that bloomed ≤ m |
| Square root, integer part | A number x | x·x ≤ n (last true) |

In every row the check is a **greedy scan** of O(n), and the feasibility is monotonic. If you ever meet a problem with the words *"minimise the maximum"* or *"maximise the minimum"*, suspect this pattern straight away.

### How to recognise it

Four signs that a problem wants "binary search on the answer":

1. The answer is a **number** in a known range
2. You can **check a candidate** much more easily than you can compute the answer
3. Checking is **monotonic**: a bigger (or smaller) candidate is never worse
4. The wording says *minimum possible maximum*, *maximum possible minimum*, *smallest X such that…*, or *largest X such that…*

### Reading the diagram

The `lo` pointer and `mid` pointer are both on speed 4, the `hi` pointer is on speed 5, and speed 4 is tinted found. Everything else is dimmed. The caption says speed 4 needs 8 hours, which fits. After this, `hi` moves to 4 and the pointers meet. State what the answer is, and which speed's failure proves it is the smallest.

### What an interviewer will push on

*"How do you know the answer is the smallest?"* "Speed 3 was probed and fails, which rules out 1 to 3. Speed 4 passes. Because feasibility is monotonic, 4 is the boundary, so it is the smallest speed that works."

*"What problems have this same structure?"* "Anything that asks to minimise a maximum or maximise a minimum, such as shipping capacity, splitting an array, or placing cows, where I can check a candidate with a greedy scan and feasibility is monotonic."

> **New words**
> - **Greedy scan:** a single pass that makes the best local choice at each step, here to check a candidate.
> - **Minimise the maximum:** find the smallest possible value for the largest part, a typical hint for this technique.

### Check yourself

**1. Which two speeds prove that 4 is the exact boundary?**
Speed 4 needs 8 hours and fits, and speed 3 needs 10 hours and fails.

**2. In `min_speed([30, 11, 23, 4, 20], 5)`, why is the answer 30?**
Five piles in five hours means one hour per pile, so the speed must cover the largest pile, 30.

## 7
### The answer

The pointers have met at speed **4**. Meena must eat at least 4 bananas an hour to finish all four piles within 8 hours.

### The final state

```
lo = hi = 4
speed 4 → 8 hours, fits.   speed 3 → 10 hours, fails.
```

### Why the cost is O(n log M)

Put the two layers side by side.

```
outer layer:  binary search over speeds 1..M            →  log₂(M) probes
inner layer:  one probe = scan all n piles              →  n operations
total                                                    →  n · log₂(M)
```

For our tiny input, n = 4 and M = 11, so about 4 × 4 = 16 pile calculations, and the actual run used 4 probes × 4 piles = 16. For a real input of a million piles with values up to 10⁹:

```
n log M = 1,000,000 × 30 = 30 million operations     a moment on any laptop
linear over speeds:  1,000,000 × 1,000,000,000 = 10¹⁵    not in a lifetime
```

### The finished code

```python
def min_speed(piles, h):
    def fits(s):
        return sum((p + s - 1) // s for p in piles) <= h

    lo, hi = 1, max(piles)
    while lo < hi:
        mid = (lo + hi) // 2
        if fits(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo
```

Space is **O(1)**: no list of speeds is ever built. The "array" we searched existed only in our heads.

### How this connects to the first lesson

This is the **same function** as `lower_bound`. Put them next to each other:

```python
# lesson 1: first index where the array reaches the target
if a[mid] >= t:           hi = mid
else:                     lo = mid + 1

# this lesson: first speed that is fast enough
if fits(mid):             hi = mid
else:                     lo = mid + 1
```

The only thing that changed is **what `mid` is looked up against**. Binary search is not a trick for sorted arrays. It is a trick for any question of the form *"find where a monotone yes/no flips."* An array is just the most common place such a question appears.

### The generic template

If you remember one thing, remember this skeleton:

```python
def first_true(lo, hi, ok):
    """Smallest x in [lo, hi] with ok(x) True, given ok is False...True.
    hi must be feasible."""
    while lo < hi:
        mid = (lo + hi) // 2
        if ok(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo
```

Every problem then reduces to three decisions: **the range**, **the check**, and **the direction** (first true or last true).

### A checklist for these problems

```
1. What is the answer? (a number)           → define the range [lo, hi]
2. How do I test one candidate?             → write ok(x), usually a greedy scan
3. Is ok monotonic?                         → say why, in one sentence
4. Smallest feasible or largest feasible?   → choose the first-true or last-true form
5. Is hi really feasible?                   → check the guarantee
6. Cost = (probes) × (cost of ok)           → say it
```

If you can say those six lines, you have shown the interviewer the entire idea.

### Typical bugs

| Bug | Symptom |
|---|---|
| `hours < h` instead of `<=` | Answer one step too high |
| Range starts at 0 | Division by zero in the check |
| `hi` not actually feasible | Returns a speed that fails |
| Rounding `mid` down in a last-true search | Infinite loop |
| Floating-point division for the ceiling | Off-by-one from precision errors on large values |
| Non-monotonic check | A confident, wrong answer |

### The whole answer, in one minute

> "There's no formula for the speed, but I can check any speed in O(n) by summing the ceiling of each pile over the speed. A faster speed never needs more hours, so feasibility flips from false to true exactly once. That lets me binary search the speed between 1 and the largest pile. If the speed fits within h hours, the answer is at that speed or lower, so `hi = mid`. Otherwise it's higher, so `lo = mid + 1`. When the pointers meet, that's the smallest feasible speed. It costs O(n log M) time and O(1) space."

### Reading the diagram

The final frame shows the eleven speeds with only cell 4 tinted found and no pointers. The whole search is summed up in that one cell. Check your understanding by picking a different time limit: with `h = 6`, say which cell the picture would highlight, using the table of hours from step 2.

### What an interviewer will push on

*"Can you generalise?"* "Binary search works on any ordered set of candidates with a monotone test. For 'minimise the maximum' or 'maximise the minimum' problems, I search the value itself, with a greedy check, and the cost is the number of probes times the cost of one check."

> **New words**
> - **Candidate range:** the span of values the answer could take, searched without being stored.
> - **Greedy check:** a quick scan that decides whether a candidate is feasible.

### Check yourself

**1. For `h = 6`, what is the minimum speed on `[3, 6, 7, 11]`?**
6, since speed 6 takes 6 hours and speed 5 takes 8.

**2. Why is the space O(1) even though we search 11 candidates?**
The candidates are just the integers between `lo` and `hi`, never stored in memory.

**3. How does this lesson relate to `lower_bound` from the first lesson in this module?**
Both find the first true of a monotone yes/no function. Lower bound asks "is `a[i] ≥ t`?" over indexes, and this lesson asks "is the speed fast enough?" over speeds.
