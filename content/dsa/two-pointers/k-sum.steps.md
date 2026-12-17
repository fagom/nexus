## 1
### Settling up after Goa

Six friends come back from Goa and keep their accounts in one list. **Each number is what someone is owed (positive) or owes (negative):**

```
-1    0    1    2   -1   -4
```

Kavya, who likes things tidy, asks a question: **are there any three of these that cancel out exactly?** If so, those three can settle among themselves and leave the group chat.

In arithmetic: find three numbers that add up to zero. This is **3Sum**, one of the best known interview problems, and it is where the last lesson's technique grows up.

### State it carefully

> Given an array of integers, return **all unique triples** of values that sum to 0. Each triple uses three different positions.

```
input    [-1, 0, 1, 2, -1, -4]
output   [[-1, -1, 2], [-1, 0, 1]]
```

The word doing the damage is **unique.** There are two −1s in the list, so `-1 + 0 + 1` can be formed twice, once with each. It must be reported once. **Most of the difficulty in this problem is duplicates**, and most failed attempts fail there.

### The brute force

Three nested loops, with a set to remove repeats:

```python
def three_sum_naive(nums):
    out = set()
    n = len(nums)
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                t = (nums[i], nums[j], nums[k])
                if sum(t) == 0:
                    out.add(tuple(sorted(t)))
    return [list(t) for t in out]
```

Correct, and **O(n³).** For six numbers it is 20 triples. For 3,000 numbers, a typical limit, it is about **4.5 billion.** By the rule from the Big-O lesson, that won't finish.

With n around 3,000, what will? n² is nine million, comfortably fine. **So we are looking for O(n²).**

### Reduce it to something you know

Here is the move, and it is worth learning as a move. **Freeze one of the three.**

Suppose you decide that −4 is in the triple. What is left of the problem?

```
-4 + b + c = 0
     b + c = 4
```

**Find two numbers that sum to 4.** That is the problem from two lessons ago. So:

> For each element, fix it as the first member of the triple, and run a two-sum on the rest.

n choices for the first element, and an O(n) two-pointer scan for each: **O(n²).** Exactly the budget.

### Sort first

To use two pointers for the inner part, the array must be sorted. **So the very first line sorts it:**

```
before   [-1,  0,  1,  2, -1, -4]
after    [-4, -1, -1,  0,  1,  2]
```

Sorting costs O(n log n), which disappears next to the O(n²) that follows. **And it buys two separate things:**

1. **Two pointers work.** If a sum is too small, move the left pointer up. Too big, move the right one down
2. **Duplicates become neighbours.** The two −1s are now side by side, so "have I already tried this value?" becomes "is it the same as the one before me?", with no set needed

The second is as important as the first.

### The shape

Three indexes. `i` is the frozen one. `l` and `r` do the two-pointer walk on everything to the right of it:

```
[ -4   -1   -1    0    1    2 ]
   ▲    ▲                   ▲
   i    l                   r
 fixed  └── two pointers ───┘

looking for  a[l] + a[r]  =  -a[i]  =  4
```

Why only to the **right** of `i`? Because a triple has a smallest member, and we'll find the triple when `i` is on that member. **Looking left of `i` would only rediscover triples we have already found.**

### The code, in outline

```python
def three_sum(nums):
    nums.sort()
    out = []
    for i in range(len(nums) - 2):
        if i > 0 and nums[i] == nums[i - 1]:
            continue                    # same first value: skip
        l, r = i + 1, len(nums) - 1
        while l < r:
            s = nums[i] + nums[l] + nums[r]
            if s < 0:
                l += 1
            elif s > 0:
                r -= 1
            else:
                out.append([nums[i], nums[l], nums[r]])
                l += 1
                r -= 1
                while l < r and nums[l] == nums[l - 1]:
                    l += 1              # same second value: skip
    return out
```

Don't try to absorb all of it yet. **The next eight steps execute it on Kavya's list**, and each line will make sense at the moment it runs.

### Why not a hash map?

A fair question. You *can* fix `i` and do a hash-map two-sum on the rest, also O(n²). **The trouble is uniqueness**: you end up de-duplicating triples with a set of sorted tuples, using extra memory and more code. With sorting, duplicates are handled by two comparisons with a neighbour.

### Reading the picture

Just the array, **after sorting: −4, −1, −1, 0, 1, 2.** No pointers yet. Before going on, find both answers by eye. Then notice where the two −1s are sitting, and predict which of them will be used as the frozen element.

### What an interviewer will push on

*"Solve 3Sum."* "Brute force is O(n³). I'll sort, then for each index i fix nums[i] and run two pointers on the rest looking for a pair summing to −nums[i]. That's O(n²). Sorting also puts duplicates next to each other, so I skip a value of i if it equals the previous one, and after a match I skip repeated values of l."

> **New words**
> - **Triple:** a group of three values, here from three different positions in the array.
> - **Fix (an element):** hold one variable constant while solving the smaller problem that remains.

### Check yourself

**1. If the fixed element is 3 and the target is 0, what sum are the two pointers looking for?**
−3, since 3 + b + c = 0 means b + c = −3.

**2. Name the two things sorting provides in this algorithm.**
It makes the two-pointer scan valid, and it places equal values next to each other so duplicates can be skipped by comparing with a neighbour.

## 2
### Start with the biggest debt

The list is sorted, so the first number is the most negative: **someone owes ₹4.** (Rohan. It is always Rohan.)

We freeze the −4 and ask: **are there two people to the right who are owed ₹4 between them?**

### The set-up

```
[ -4   -1   -1    0    1    2 ]
   ▲    ▲                   ▲
   i    l                   r
   0    1                   5
```

`i` is 0. `l` starts just after it, at 1, and `r` starts at the far end, at 5. **This is the opening position of an ordinary two-pointer search**, over the slice from index 1 to index 5.

### The first sum

We can think of it either as *does `a[l] + a[r]` equal 4?* or as *does the whole triple equal 0?* **They are the same test**, and the code uses the second because it reads more directly:

```
nums[i] + nums[l] + nums[r]
   -4   +   -1    +    2      =  -3
```

**Minus three. Too small.** We need zero, so the sum has to go up by 3.

### Which pointer?

The array is sorted, so:

- Moving `r` left would give a smaller third value, **making the sum smaller still**
- Moving `l` right gives a larger or equal second value, **which can only raise the sum**

So `l` moves. **And there is the usual proof behind it**: the value at `l` is −1, it is already paired with 2, the largest value in the array, and the total is still negative. So that −1 cannot complete a triple with −4 and anybody. It can be discarded, *for this value of `i`.*

```python
s = -3
if s < 0:
    l += 1        # l: 1 → 2
```

### "For this value of i"

That last qualification is important and easy to miss. **The −1 at index 1 has not been ruled out in general.** It has been ruled out as a partner for the −4. In a few steps, when `i` moves on, it will be very much back in play, and in fact it is part of both answers.

This is why `l` and `r` are **reset for every new `i`.** Each value of `i` is a fresh two-pointer problem.

```python
for i in range(len(nums) - 2):
    l, r = i + 1, len(nums) - 1     # ◀── fresh, every time
    while l < r:
        ...
```

Putting that line outside the loop is a real bug: the second `i` would inherit pointers that have already crossed, and would find nothing.

### Why `range(len(nums) - 2)`?

A triple needs three positions. **If `i` were the second-to-last index, there would be only one element to its right**, and no room for both `l` and `r`. So the last useful value of `i` is `n − 3`, and `range(n − 2)` stops exactly there.

```
n = 6    range(4)  →  i = 0, 1, 2, 3

i = 3:  l = 4, r = 5    last possible triple
i = 4:  l = 5, r = 5    no room
```

With fewer than three numbers, the range is empty and the function returns `[]`. No special case needed.

### A shortcut for very negative values

You might look at this position and think: **the two largest values are 1 and 2, which make 3. We need 4. Isn't −4 hopeless before we begin?**

It is. And you can test for that:

```python
if nums[i] + nums[-2] + nums[-1] < 0:
    continue     # even the two largest can't rescue nums[i]
```

And the mirror of it, which is used more often:

```python
if nums[i] > 0:
    break        # smallest of the three is positive: no zero possible
```

These are **pruning**: skipping work that provably can't produce an answer. They speed things up on many inputs and **don't change the O(n²) worst case.** In an interview, write the plain version first, get it correct and mention pruning afterwards. We will run without them, so that you can see the full walk.

### Start a trace

```
 i  l  r │ values      │ sum │ decision        │ found
─────────┼─────────────┼─────┼─────────────────┼──────
 0  1  5 │ -4  -1   2  │ -3  │ too small, l++  │
```

### Reading the picture

Three markers now. **`i` is on the −4, in its own colour, because it is frozen. `l` is on the first −1 and `r` on the 2, both highlighted: those are the moving pair.** Below the array is a row titled *found*, which is empty. Add the three marked values yourself. Then predict where `l` will be in the next picture, and compute the next sum before you see it.

### What an interviewer will push on

*"Why do the inner pointers reset for each i?"* "Each fixed value defines a different target, so elements discarded for one target may be needed for the next. For every i I run a fresh two-pointer search over the elements to its right."

> **New words**
> - **Pruning:** skipping part of a search because it can be shown in advance that it contains no solution.

### Check yourself

**1. With `i` fixed on −5 and the sum coming out as −2, which pointer moves?**
`l`, to the right. The sum must increase, and moving `l` right is the move that increases it.

**2. Why does the outer loop run over `range(len(nums) - 2)`?**
A triple needs two more positions after `i`. The last index that leaves room for both `l` and `r` is `n − 3`.

## 3
### Still three short

`l` has moved one place to the right, **onto the second −1.** Which is the same value as the first one. You can see what is going to happen.

### The step

```
[ -4   -1   -1    0    1    2 ]
   ▲         ▲              ▲
   i         l              r
   0         2              5

sum = -4 + -1 + 2 = -3       too small  →  l += 1
```

Exactly the same sum. Exactly the same conclusion.

```
 i  l  r │ values      │ sum │ decision        │ found
─────────┼─────────────┼─────┼─────────────────┼──────
 0  1  5 │ -4  -1   2  │ -3  │ too small, l++  │
 0  2  5 │ -4  -1   2  │ -3  │ too small, l++  │
```

### Couldn't we have skipped it?

The obvious question. **We had just established that −1 doesn't work here. Why test another −1?**

You could skip it, and it would be correct:

```python
if s < 0:
    l += 1
    while l < r and nums[l] == nums[l - 1]:
        l += 1
```

**But it isn't necessary**, and it is worth being precise about why, because it clears up most of the confusion around duplicates in this problem. There are two quite different reasons you might skip a duplicate:

1. **For speed.** Testing the same value again on a miss wastes a step. It produces nothing wrong
2. **For correctness.** Repeating the same value after a **hit** would record the same triple twice. That produces a wrong answer

This step is the first kind. **The duplicate skipping that the code must have is all of the second kind.** Keep the two separate in your head and the code becomes much easier to write: ask, at each place, *could a repeat here put a duplicate triple into the output?*

### Where can duplicates get in?

Let's answer that question fully, now, before we hit one. A triple is (first, second, third). The output gets a repeated triple in exactly two ways:

**Way 1: the same value is used as the first element twice.**

```
[-4, -1, -1, 0, 1, 2]
      ▲   ▲
      i=1 i=2       both are -1.
                    both would find  [-1, 0, 1]
```

The defence is at the top of the outer loop:

```python
if i > 0 and nums[i] == nums[i - 1]:
    continue
```

**Way 2: with the same first element, the same second value is used twice.**

```
[-2,  0,  0,  2,  2]
  i   l           r     -2 + 0 + 2 = 0   record
  i       l   r         -2 + 0 + 2 = 0   record again!
```

The defence is right after recording a hit:

```python
while l < r and nums[l] == nums[l - 1]:
    l += 1
```

And there is no way 3. **If the first and second values are fixed, the third is determined**, since they must sum to zero. So de-duplicating the first two de-duplicates the triple. That is why there are exactly two skips in the code.

### Compare with the previous one, not the next

One detail in the outer skip that causes a classic bug. It compares `nums[i]` with `nums[i - 1]`, **the one before.** It is tempting to write it with the one after:

```python
if nums[i] == nums[i + 1]:    # ✗ wrong
    continue
```

Watch what that does to Kavya's list:

```
i = 1:  nums[1] == nums[2]?   -1 == -1   yes → skip
i = 2:  nums[2] == nums[3]?   -1 ==  0   no  → process
```

It skips the **first** −1 and processes the second. **But the triple `[-1, -1, 2]` needs both of them**: one as `i` and the other as `l`. When `i` is on the second −1, the first is behind it and out of reach. **That answer is lost.**

With the correct version, the first −1 is processed, with the second still available to its right, and only the second is skipped as a starting point.

> Read the two versions as sentences. **"Skip if I have already done this value"** is right. **"Skip if I will do this value later"** is wrong.

A test that catches it, worth keeping: `three_sum([-1, -1, 2])` must return `[[-1, -1, 2]]`.

### Reading the picture

`i` hasn't moved. **`l` is now on index 2, the second −1, and `r` is still on the 2.** The found row is still empty. The sum is the same as in the previous frame, and you know why. Predict the next three frames: `l` will keep walking right against this `r`. Compute each sum and see whether any of them reaches zero.

### What an interviewer will push on

*"How do you avoid duplicate triples?"* "Sorting makes equal values adjacent. I skip a value of i if it equals the previous one, and after recording a match I advance l past values equal to the one just used. The third value is determined by the first two, so those two checks are enough."

> **New words**
> - **Duplicate triple:** a triple containing the same three values as one already recorded, possibly from different positions.

### Check yourself

**1. Why is `if nums[i] == nums[i + 1]: continue` wrong?**
It skips the first of a run of equal values, which is the one that can still pair with the later copies. Triples such as `[-1, -1, 2]` are missed.

**2. Why is no duplicate check needed for the third element?**
Once the first two values are fixed, the third is forced to be the value that makes the sum zero, so different triples must differ in one of the first two.

## 4
### Two short

The left pointer steps off the −1s and onto **0.**

```
[ -4   -1   -1    0    1    2 ]
   ▲              ▲         ▲
   i              l         r
   0              3         5

sum = -4 + 0 + 2 = -2        too small  →  l += 1
```

Closer. Still negative. `l` moves again. The mechanics are settled, so this step spends its time on **the cost**, because *why is this O(n²)?* is a question you will be asked and the answer should be immediate.

### The trace

```
 i  l  r │ values      │ sum │ decision        │ found
─────────┼─────────────┼─────┼─────────────────┼──────
 0  1  5 │ -4  -1   2  │ -3  │ too small, l++  │
 0  2  5 │ -4  -1   2  │ -3  │ too small, l++  │
 0  3  5 │ -4   0   2  │ -2  │ too small, l++  │
```

### Count the work for one i

Fix `i`. The inner loop starts with `l` and `r` at the two ends of the remaining slice, **and every iteration moves at least one of them towards the other.** It stops when they meet.

So for a slice of m elements, the inner loop runs **at most m − 1 times.** For `i = 0` in a list of six, the slice has five elements and the loop can run at most four times.

### Add up over all i

The slice gets shorter as `i` moves right:

```
i = 0   slice of 5   ≤ 4 steps
i = 1   slice of 4   ≤ 3 steps
i = 2   slice of 3   ≤ 2 steps
i = 3   slice of 2   ≤ 1 step
                    ─────────
                     ≤ 10 steps
```

In general, (n − 2) + (n − 3) + … + 1, which is about **n²/2.** It is the handshake sum from the Big-O lesson. **So the total is O(n²).**

```
sorting           O(n log n)
outer loop        n values of i
  inner loop      O(n) each
                  ──────────
total             O(n log n + n²)  =  O(n²)
```

The sort is free by comparison: at n = 3,000, it is about 35,000 operations next to 4.5 million.

### What about the duplicate-skipping loops?

A sharp interviewer may point out that there is a `while` inside the `while`: **doesn't that make it O(n³)?** No, and you have met the argument already. **The skipping loop advances `l`**, the same pointer the inner loop is already counting. `l` can move right at most n times for a given `i`, whether it moves one step at a time or five. The bound doesn't change.

### Against the brute force

The difference in real numbers:

```
n         brute force, n³/6     sort + two pointers, n²/2
──────    ─────────────────     ─────────────────────────
6                        20                            10
100                 161,700                         5,000
3,000         4,500,000,000                     4,500,000
                  too slow                    a moment
```

At six numbers nobody would care. **At 3,000 it is the difference between an answer and no answer.**

### And space?

The algorithm uses three indexes. **So the extra space is O(1), not counting the output**, and not counting whatever the sort uses internally, which in Python can be O(n).

Two things worth saying aloud when you state this:

- **The output itself can be large.** There can be on the order of n² valid triples, so no algorithm can do better than that when it has to list them
- **`nums.sort()` mutates the caller's array.** If that isn't acceptable, `nums = sorted(nums)` makes a copy, at O(n) space

### Can we do better than O(n²)?

The natural closing question. **For practical purposes, no.** 3Sum is a famous problem in the theory of algorithms: no algorithm substantially faster than n² is known for it in general, and many other problems are believed to be hard on the basis that 3Sum is. You don't need the theory. It's enough to say:

> "O(n²) is the standard bound for 3Sum. I wouldn't expect to beat it meaningfully."

### A sibling: the closest triple

Before moving on, the most common variant. **"Return the sum of the three numbers closest to a target."** Same skeleton, no duplicate handling and a running best:

```python
def three_sum_closest(nums, target):
    nums.sort()
    best = sum(nums[:3])
    for i in range(len(nums) - 2):
        l, r = i + 1, len(nums) - 1
        while l < r:
            s = nums[i] + nums[l] + nums[r]
            if abs(s - target) < abs(best - target):
                best = s
            if s < target:
                l += 1
            elif s > target:
                r -= 1
            else:
                return s
    return best

three_sum_closest([-1, 2, 1, -4], 1)   # 2
```

Also O(n²).

### Reading the picture

`l` has reached index 3, on the 0, **with `i` still on −4 and `r` still on 2.** Count how far `l` can still travel before it meets `r`: that is the maximum number of steps left for this value of `i`. Then compute the next sum, with `l` on the 1.

### What an interviewer will push on

*"What's the time complexity, and why?"* "O(n²). Sorting is O(n log n). Then for each of n fixed elements, the two-pointer scan is O(n) because every iteration moves one of the pointers inward, including the duplicate skips. Extra space is O(1) beyond the output and the sort."

> **New words**
> - **Output-sensitive:** depending on the size of the answer. An algorithm that lists all solutions can't take less time than it takes to write them out.

### Check yourself

**1. Roughly how many inner-loop iterations does the algorithm do at most for n = 1,000?**
About 500,000: the sum of the slice lengths, which is close to n²/2.

**2. Does the `while` that skips duplicates make the algorithm O(n³)?**
No. It advances the same pointer as the inner loop, so the total movement per fixed `i` is still at most n.

## 5
### One short

One more step for `l`, **onto the 1.** This is the best it is going to get for Rohan.

```
[ -4   -1   -1    0    1    2 ]
   ▲                   ▲    ▲
   i                   l    r
   0                   4    5

sum = -4 + 1 + 2 = -1        too small  →  l += 1
```

**Minus one.** And these are the two largest values in the entire array. `l` moves to 5, where it meets `r`, and the inner loop ends.

### What we have proved

The inner loop for `i = 0` is over, with nothing found. That is a result: **no triple containing −4 sums to zero.** Rohan cannot settle up with any two people. He will remain in the group chat.

```
 i  l  r │ values      │ sum │ decision        │ found
─────────┼─────────────┼─────┼─────────────────┼──────
 0  1  5 │ -4  -1   2  │ -3  │ too small, l++  │
 0  2  5 │ -4  -1   2  │ -3  │ too small, l++  │
 0  3  5 │ -4   0   2  │ -2  │ too small, l++  │
 0  4  5 │ -4   1   2  │ -1  │ too small, l++  │
         │             │     │ l == r. done    │ none
```

Four additions settled all ten pairs that could have gone with the −4.

### The transition

Now the outer loop advances. It is worth seeing exactly what happens between one value of `i` and the next, since it is where the resets and the skip both live:

```
1. i becomes 1.          nums[1] = -1

2. duplicate check:      is i > 0?  yes.
                         nums[1] == nums[0]?   -1 == -4?  no.
                         → process it

3. fresh pointers:       l = i + 1 = 2
                         r = n - 1 = 5
```

```
[ -4   -1   -1    0    1    2 ]
   ░    ▲    ▲              ▲
        i    l              r
```

**`r` is back at the far end and `l` starts just after the new `i`.** And the −4 is now behind `i`, out of the picture for good.

### Why `i > 0` in the check

The duplicate check has two parts, `i > 0 and nums[i] == nums[i - 1]`, and the first part is not decoration. **At `i = 0`, `nums[i - 1]` would be `nums[-1]`, which in Python is the last element of the array.** No error is raised. Consider the input `[0, 0, 0]`:

```
without the i > 0 guard

i = 0:  nums[0] == nums[-1]?   0 == 0   yes → skip!
loop ends. returns []

the answer is [[0, 0, 0]]
```

The algorithm would skip its very first value because it happened to equal the last one. **`[0, 0, 0]` is the test for this bug**, and it is a good one to have ready.

### Early exit

Now that we are between values of `i`, this is the natural place for the pruning mentioned earlier. Since the array is sorted and `l` and `r` are both to the right of `i`, **`nums[i]` is the smallest of the three values.** So:

> **If `nums[i] > 0`, all three are positive and their sum can't be zero.** And every later `i` is even larger. We can stop entirely.

```python
for i in range(len(nums) - 2):
    if nums[i] > 0:
        break                 # ◀── nothing left to find
    if i > 0 and nums[i] == nums[i - 1]:
        continue
    ...
```

On Kavya's list, that would cut the run off at `i = 4`, which the loop doesn't reach anyway. On a list that is mostly positive, it saves nearly everything:

```
[-2, 1, 1, 3, 4, 5, 6, 7, 8, 9]   →  processes i = 0, 1
                                     breaks at i = 1
```

Note `break` here and `continue` for the duplicate. **A duplicate means skip this one. A positive first value means stop altogether.**

### The pattern underneath

It is worth naming the structure now that you have seen one full inner loop and one transition, because it is reusable:

```
sort
for each first element:
    skip it if I've done this value
    solve the problem that remains, on what's to the right
    (skip repeats after each answer)
```

*Fix one, solve the rest with a technique you already know.* The problem of size 3 became n problems of size 2. **You will use exactly this to do 4Sum in the last step**, and the same reduction, pick something and solve what remains, is the backbone of backtracking later in the course.

### Reading the picture

The last frame for `i = 0`. **`l` is at index 4, on the 1, immediately next to `r` on the 2: they cannot get closer without meeting.** The found row is still empty. Say why it is now safe to stop considering −4 altogether, in one sentence that mentions the largest two values.

### What an interviewer will push on

*"Test your code."* Have these ready: `[0, 0, 0]`, which catches a missing `i > 0` guard. `[-1, -1, 2]`, which catches a skip written against `i + 1`. `[-2, 0, 0, 2, 2]`, which catches a missing skip after a hit. Each one targets a specific line.

> **New words**
> - **Guard:** a condition that protects a following expression from being evaluated in a case where it would be invalid or wrong.

### Check yourself

**1. What does the algorithm do at the start of processing `i = 1` in `[-4, -1, -1, 0, 1, 2]`?**
It checks that −1 differs from the previous value, −4, and then sets fresh pointers: `l = 2` and `r = 5`.

**2. Why can the outer loop `break` as soon as `nums[i] > 0`?**
In a sorted array the fixed element is the smallest of the triple. If it is positive, all three are, and no later starting value is smaller.

## 6
### The first three friends

`i` is on the first −1. That is Meera, who owes ₹1. `l` is on the other −1, Arjun, who also owes ₹1. And `r` is on the 2: **Kavya, who is owed ₹2.**

```
[ -4   -1   -1    0    1    2 ]
   ░    ▲    ▲              ▲
        i    l              r
        1    2              5

sum = -1 + -1 + 2 = 0         ✓
```

**Zero, on the first try.** Meera and Arjun each send Kavya a rupee and all three leave the group.

### Record it

```python
out.append([nums[i], nums[l], nums[r]])
```

```
found:  [-1, -1, 2]
```

Note that this triple contains −1 twice, **and that is correct.** They are two different people, at two different positions. "Unique" meant that the same *triple of values* shouldn't be reported twice. It never meant that values within a triple must differ.

### Don't stop

In the pair-sum lesson, a hit meant `return`. **Here it doesn't**, because we want all triples, and there may be more with this same `i`. So the question is: **after a hit, what do the pointers do?**

Both of them move. Here is why that is safe, when moving both on a miss was a bug.

- Keep `i` and `l` as they are, and the third value is forced to be 2. **So no other `r` can give a new triple with this `l`.** This `l` is finished
- Keep `i` and `r` as they are, and the second value is forced to be −1. **So no other `l` can give a new triple with this `r`.** This `r` is finished

**A hit proves both ends finished at once.** One comparison, two proofs, two moves.

```python
l += 1
r -= 1
```

### Then skip the repeats

And then the second of the two essential duplicate skips:

```python
while l < r and nums[l] == nums[l - 1]:
    l += 1
```

After `l += 1`, `l − 1` is the value we just used. **If the new `l` holds the same value, it would produce the same triple again**, so keep going until it holds something different.

On this particular hit the loop does nothing:

```
l was 2 (-1).  l += 1 → 3.  nums[3] = 0.  0 == -1?  no. stay
```

But look at what it does on a list where it matters:

```
[-2,  0,  0,  0,  2,  2,  2]

i=0, l=1, r=6:  -2 + 0 + 2 = 0   record [-2, 0, 2]
                l → 2, r → 5

WITHOUT the skip
  l=2, r=5:  -2 + 0 + 2 = 0   record [-2, 0, 2]   again
  l=3, r=4:  -2 + 0 + 2 = 0   record [-2, 0, 2]   again

WITH the skip
  l=2: 0, same as before → 3
  l=3: 0, same as before → 4
  l=4: 2, different.  l=4, r=5:  -2 + 2 + 2 = 2.  too big, r--
  l == r. done.   one triple, as it should be
```

### Should r skip too?

You will see solutions that also skip repeated values at `r`:

```python
while l < r and nums[r] == nums[r + 1]:
    r -= 1
```

**It is harmless and not required.** From step 3: if the first two values are new, the triple is new. Once `l` has moved to a different value, the required third value is different too, and a stale `r` will simply produce a sum that is too big and be moved by the ordinary rule. Include it if you find it easier to reason about. Skip it if you want fewer lines.

### The conditions in the skip loop

Look once more at `while l < r and nums[l] == nums[l - 1]`. **`l < r` comes first, and it has to.** Without it, on an input like `[0, 0, 0, 0]`, `l` would run off the end of the array looking for a value that is different:

```
[0, 0, 0, 0]   after the hit, l = 2, r = 2
nums[2] == nums[1] → l = 3
nums[3] == nums[2] → l = 4
nums[4]            → IndexError
```

Python evaluates `and` left to right and stops as soon as one side is false, so putting the bounds check first protects the array access.

### The trace

```
 i  l  r │ values      │ sum │ decision          │ found
─────────┼─────────────┼─────┼───────────────────┼────────────
 0  ...  │             │     │ (four misses)     │ none
 1  2  5 │ -1  -1   2  │  0  │ hit. l++, r--     │ [-1, -1, 2]
```

### Reading the picture

This is the first frame with something in the found row. **`i` is on the first −1 in its own colour, and the second −1 and the 2 are marked found.** Below, the row reads `[-1, -1, 2]`. Now move both pointers yourself: where do `l` and `r` land, does the skip loop do anything and what is the next sum? You can get the second answer before turning the page.

### What an interviewer will push on

*"After you find a match, why can you move both pointers?"* "With i fixed, each value of l has exactly one value of r that completes it, and vice versa. So once they've been matched, neither can be part of another new triple, and I advance both, then skip values equal to the l I just used."

> **New words**
> - **Short-circuit evaluation:** evaluating `and` or `or` from left to right and stopping as soon as the result is known.

### Check yourself

**1. After recording a hit, why is it safe to move both pointers?**
With the first element fixed, the second determines the third and the third determines the second, so neither value can form another distinct triple.

**2. What happens on `[0, 0, 0, 0]` if the skip loop is written without the `l < r` check?**
Every value equals the previous one, so `l` keeps increasing past the end of the array and the comparison raises an IndexError.

## 7
### And three more

Both pointers took a step inward after the hit. **`l` is on the 0 and `r` is on the 1.**

```
[ -4   -1   -1    0    1    2 ]
   ░    ▲         ▲    ▲
        i         l    r
        1         3    4

sum = -1 + 0 + 1 = 0          ✓
```

**Zero again.** Meera owes one, Tariq is square and Divya is owed one. A second triple, from the same frozen element.

### Record it and move

```
found:  [-1, -1, 2]
        [-1,  0, 1]

l += 1  →  4
r -= 1  →  3

l = 4, r = 3.   l > r.  the inner loop ends
```

### One i, two answers

This is why the loop didn't stop at the first hit. **With `i` fixed on −1, we needed pairs summing to +1, and there were two of them**: (−1, 2) and (0, 1). An implementation that `break`s after a match passes the simple tests and fails this one.

The general picture of a single inner loop is a walk that can collect several answers on the way:

```
slice to search:  [ -1   0   1   2 ]     looking for pairs summing to 1

step 1:  -1 + 2 = 1   hit   both move in
step 2:   0 + 1 = 1   hit   both move in
step 3:  pointers have crossed. done
```

### The complete algorithm so far

Every branch has now run at least once, so read the whole function again. **Each line should attach to a moment you have seen:**

```python
def three_sum(nums):
    nums.sort()                                  # step 1
    out = []
    for i in range(len(nums) - 2):
        if nums[i] > 0:
            break                                # step 5
        if i > 0 and nums[i] == nums[i - 1]:
            continue                             # step 3, 8
        l, r = i + 1, len(nums) - 1              # step 2
        while l < r:
            s = nums[i] + nums[l] + nums[r]
            if s < 0:
                l += 1                           # steps 2–5
            elif s > 0:
                r -= 1                           # step 9
            else:
                out.append([nums[i], nums[l], nums[r]])
                l += 1                           # steps 6, 7
                r -= 1
                while l < r and nums[l] == nums[l - 1]:
                    l += 1
    return out
```

### How to write this in an interview

It is about twenty lines with several places to slip, and there is an order of writing it that reduces the risk a lot:

1. **Write the outer loop and the fresh pointers.** Sort, `for i`, set `l` and `r`
2. **Write the three-way branch, with `pass` in the hit case.** Too small, too big, equal
3. **Fill in the hit**: append, move both
4. **Now add the two duplicate skips**, saying aloud what each prevents
5. **Add the early break** last, as an optimisation
6. **Trace `[-1, -1, 2]` and `[0, 0, 0]` by hand**

Writing the duplicate handling *after* the main logic is the important part. Trying to get everything right in one pass from top to bottom is how people end up with four conditions on one line and no idea which is wrong.

### Say what you are doing

And narrate. For this problem in particular, a few sentences at the right moments are worth a lot, because the interviewer can't tell from watching whether `nums[i] == nums[i - 1]` is understanding or memory:

```
while typing the sort:
  "sorting gets me two pointers and puts duplicates next to each other"

while typing the outer skip:
  "if I've already used this value as the smallest element,
   I'd find the same triples again"

while typing the inner skip:
  "same idea for the middle element. the third is then forced"
```

### Verify the answers

It takes three seconds and it is a good habit: **add up what you found.**

```
-1 + -1 + 2 = 0  ✓
-1 +  0 + 1 = 0  ✓
```

And check completeness on a small case with the brute force, if you are at a keyboard:

```python
import random
for _ in range(2000):
    a = [random.randint(-4, 4) for _ in range(random.randint(0, 9))]
    want = sorted(three_sum_naive(list(a)))
    assert sorted(three_sum(list(a))) == want, a
```

A narrow range of values, −4 to 4, is deliberate. **It produces masses of duplicates and masses of zero-sum triples**, which is exactly where this code can be wrong.

### Reading the picture

The found row now has two entries. **`i` hasn't moved, and `l` and `r` are marked found on the 0 and the 1.** After this frame the pointers cross. Say what `i` becomes next and what value it lands on, and then predict whether the algorithm does any work at all for that value.

### What an interviewer will push on

*"Why not break after finding a triple?"* "Because the same first element can be part of several triples. Here −1 gives both [−1, −1, 2] and [−1, 0, 1]. After a hit I move both pointers inward and keep scanning until they cross."

> **New words**
> - **Differential testing:** checking an optimised implementation against a slower, simpler one on many generated inputs.

### Check yourself

**1. How many triples does `three_sum([-2, -1, 0, 1, 2])` return?**
Two: `[-2, 0, 2]` and `[-1, 0, 1]`.

**2. Why is a small range of random values better for testing this function than a large one?**
A small range produces many duplicate values and many zero-sum triples, which exercises the duplicate handling. With large ranges, both are rare.

## 8
### The other −1

The inner loop for `i = 1` has finished, with two triples. The outer loop advances to **`i = 2`, and `nums[2]` is −1.**

The same value we have just spent three steps on.

```
[ -4   -1   -1    0    1    2 ]
   ░    ░    ▲
             i = 2

nums[2] == nums[1] ?    -1 == -1    yes  →  continue
```

**Skipped, without setting a single pointer.** This step is one line of code, and it is the line most often got wrong, so it is worth watching what would happen without it.

### Without the skip

Remove the line and let `i = 2` run:

```
i = 2, fresh pointers:  l = 3, r = 5

[ -4   -1   -1    0    1    2 ]
             ▲    ▲         ▲
             i    l         r

-1 + 0 + 2 =  1   too big, r--
-1 + 0 + 1 =  0   HIT.  record [-1, 0, 1]
```

**`[-1, 0, 1]` again.** We already have it. The output would be:

```
[[-1, -1, 2], [-1, 0, 1], [-1, 0, 1]]   ✗
```

That is what the line prevents.

### Why it loses nothing

It is one thing to see that the skip removes a duplicate. **The stronger claim is that it can never remove a real answer**, and the argument is short.

When `i` was on the first −1, it searched **everything to its right.** When `i` is on the second −1, it would search everything to *its* right, **which is a subset of what was already searched:**

```
first  -1, at index 1, searches   [ -1   0   1   2 ]
second -1, at index 2, searches   [      0   1   2 ]
                                        └── contained in the one above
```

Same fixed value, same target, smaller search space. **Every triple the second −1 could find, the first −1 has already found.** And the first one can find something the second can't: `[-1, -1, 2]`, which needs both.

That is also the clearest explanation of why we keep the **first** of a run and skip the later ones.

### In the code

```python
if i > 0 and nums[i] == nums[i - 1]:
    continue
```

Three pieces, each with a job you can now name:

| Piece | Job |
|---|---|
| `i > 0` | Don't compare the first element with `nums[-1]`, the last one |
| `nums[i] == nums[i - 1]` | "Have I already used this value as the first element?" |
| `continue` | Skip this `i` only. **Later values may still have answers** |

### A tempting alternative: just use a set

A fair objection to all this care: *why not record everything and de-duplicate at the end?*

```python
found = set()
...
found.add((nums[i], nums[l], nums[r]))
...
return [list(t) for t in found]
```

**It works, and in a pinch it is a reasonable answer.** Since the array is sorted, the tuples are already in a standard order, so the set catches repeats correctly. What it costs:

| | **Skip as you go** | **De-duplicate with a set** |
|---|---|---|
| Extra memory | O(1) | O(number of triples) |
| Work on `[0]*3000` | **One pass, one triple** | About 4.5 million hits, all the same triple |
| Lines to get right | Two conditions | One set |
| What an interviewer learns | That you understand the structure | That you know sets |

The second row is the real argument. **Inputs with many repeats make the set version do enormous amounts of pointless work.** If you are stuck on the skip conditions with ten minutes left, write the set version, say that you know it can be tightened and move on. A correct solution beats an elegant broken one.

### The trace, now nearly complete

```
 i  l  r │ values      │ sum │ decision          │ found
─────────┼─────────────┼─────┼───────────────────┼────────────
 0  ...  │ -4 ...      │     │ four misses       │ none
 1  2  5 │ -1  -1   2  │  0  │ hit. l++, r--     │ [-1, -1, 2]
 1  3  4 │ -1   0   1  │  0  │ hit. l++, r--     │ [-1, 0, 1]
 2  —  — │ -1          │  —  │ same as i-1: skip │
```

One value of `i` is left.

### Reading the picture

`i` is on index 2, **and the cell is dimmed: it is being skipped. There are no `l` or `r` markers at all**, because no search is run. The found row is unchanged, with two triples. Before the last step, set up `i = 3` yourself: what value is it, where do `l` and `r` go and is the first sum too big or too small?

### What an interviewer will push on

*"How do you know skipping the second −1 doesn't miss any triples?"* "The second occurrence has the same value and searches a strict subset of the range that the first occurrence already searched. So anything it could find has been found. The first occurrence can additionally find triples that use both copies, which is why I keep the first and skip the rest."

> **New words**
> - **Subset argument:** showing that one search is unnecessary because everything it could find lies within a search already performed.

### Check yourself

**1. In `[-2, -2, -2, 4]`, for which values of `i` does the algorithm run a search?**
Only `i = 0`. `i = 1` is skipped as a duplicate, and `range(len(nums) - 2)` stops before index 2. The search from `i = 0` finds `[-2, -2, 4]`.

**2. Why keep the first of a run of equal values and not the last?**
The first has the other copies to its right, so it can form triples that use two or three of them. The last can't.

## 9
### The one who is square

One value of `i` remains. **Index 3: Tariq, on 0**, who neither owes nor is owed.

```
[ -4   -1   -1    0    1    2 ]
   ░    ░    ░    ▲    ▲    ▲
                  i    l    r
                  3    4    5

sum = 0 + 1 + 2 = 3         too big  →  r -= 1
```

For the first time in this lesson, **the sum is too big, and it is `r` that moves.** It goes from 5 to 4, where it meets `l`. The inner loop ends. The outer loop has no values left.

### The complete run

```
 i  l  r │ values      │ sum │ decision          │ found
─────────┼─────────────┼─────┼───────────────────┼────────────
 0  1  5 │ -4  -1   2  │ -3  │ too small, l++    │
 0  2  5 │ -4  -1   2  │ -3  │ too small, l++    │
 0  3  5 │ -4   0   2  │ -2  │ too small, l++    │
 0  4  5 │ -4   1   2  │ -1  │ too small, l++    │
 1  2  5 │ -1  -1   2  │  0  │ hit. l++, r--     │ [-1, -1, 2]
 1  3  4 │ -1   0   1  │  0  │ hit. l++, r--     │ [-1, 0, 1]
 2  —  — │ -1          │  —  │ duplicate: skip   │
 3  4  5 │  0   1   2  │ +3  │ too big, r--      │
```

**Seven sums, two triples.** The brute force would have checked all twenty triples. Kavya posts the result in the group chat and is thanked by nobody.

### From 3 to 4

Now the last part of the lesson's title: **k-sum.** The interviewer says:

> "Good. Now find all unique groups of **four** that sum to a target."

You already know how. **Fix one element, and what remains is 3Sum** on the elements to its right, with the target adjusted. Or fix two, and what remains is a pair search:

```python
def four_sum(nums, target):
    nums.sort()
    n, out = len(nums), []
    for a in range(n - 3):
        if a > 0 and nums[a] == nums[a - 1]:
            continue
        for b in range(a + 1, n - 2):
            if b > a + 1 and nums[b] == nums[b - 1]:
                continue
            l, r = b + 1, n - 1
            while l < r:
                s = nums[a] + nums[b] + nums[l] + nums[r]
                if s < target:
                    l += 1
                elif s > target:
                    r -= 1
                else:
                    out.append([nums[a], nums[b], nums[l], nums[r]])
                    l += 1
                    r -= 1
                    while l < r and nums[l] == nums[l - 1]:
                        l += 1
    return out
```

It is 3Sum with one more loop around it. **One detail changed**: the second skip says `b > a + 1`, because the first value that `b` takes must always be allowed, even if it equals `nums[a]`. It is the same idea as `i > 0`, shifted to where `b` starts.

### From 4 to k

And once you see that, you can write it for any k. **The base case is two pointers. Every level above it fixes one element and recurses:**

```python
def k_sum(nums, k, target):
    nums.sort()

    def solve(start, k, target):
        out = []
        if k == 2:
            l, r = start, len(nums) - 1
            while l < r:
                s = nums[l] + nums[r]
                if s < target:
                    l += 1
                elif s > target:
                    r -= 1
                else:
                    out.append([nums[l], nums[r]])
                    l += 1
                    r -= 1
                    while l < r and nums[l] == nums[l - 1]:
                        l += 1
            return out

        for i in range(start, len(nums) - k + 1):
            if i > start and nums[i] == nums[i - 1]:
                continue
            for rest in solve(i + 1, k - 1, target - nums[i]):
                out.append([nums[i]] + rest)
        return out

    return solve(0, k, target)

k_sum([-1, 0, 1, 2, -1, -4], 3, 0)
# [[-1, -1, 2], [-1, 0, 1]]
```

It has the three parts from the recursion lesson. **Contract**: `solve(start, k, target)` returns all unique groups of k values from `start` onwards that sum to `target`. **Smaller**: fix one value and ask for k − 1. **Base case**: k = 2.

### The cost, by k

Each level of fixing adds a loop over n, and the base case is O(n):

| Problem | Loops that fix | Base case | Total |
|---|---:|---|---:|
| 2Sum, sorted | 0 | Two pointers, O(n) | O(n) |
| **3Sum** | 1 | O(n) | **O(n²)** |
| 4Sum | 2 | O(n) | O(n³) |
| k-Sum | k − 2 | O(n) | **O(nᵏ⁻¹)** |

So two pointers always saves exactly one power of n compared with brute force.

### A note for other languages

One thing worth a sentence if you interview in Java or C++. **Four values near a billion don't fit in a 32-bit integer**, so the sum overflows and comparisons go wrong silently. Use a 64-bit type for the sum. Python's integers don't overflow.

### The whole answer, in one minute

> "I sort the array, then fix each element in turn as the smallest of the triple and run two pointers on the elements to its right, looking for a pair that sums to its negative. If the sum is too small I move left up, too big I move right down. To keep triples unique I skip a fixed value equal to the previous one, and after a hit I move both pointers and skip repeated left values. It's O(n²) time and O(1) extra space beyond the output. The same reduction gives k-Sum: fix one element and solve k − 1, down to two pointers."

### Reading the picture

The last frame. **`i` is on the 0, with `l` on the 1 and `r` on the 2, and the found row holds both triples.** The sum is +3, the only positive miss in the whole run. Say which pointer moves and why. Then notice that the early-exit check, *stop if `nums[i] > 0`*, would not have fired here: explain why not, and what the next value of `i` would have had to be for it to fire.

### What an interviewer will push on

*"Generalise it to k-Sum."* "Recursively. For k greater than 2, fix each distinct value in turn and solve (k − 1)-Sum on the elements after it with the target reduced by that value. The base case is 2Sum with two pointers on the sorted array. That's O(n^(k−1)) time."

> **New words**
> - **Reduction:** solving a problem by transforming it into one or more instances of a problem you already know how to solve.
> - **Integer overflow:** a result too large for its numeric type, which in many languages wraps around to a wrong value.

### Check yourself

**1. What is the time complexity of 5Sum with this method?**
O(n⁴): three levels of fixing an element, then an O(n) two-pointer scan.

**2. In 4Sum, why is the second duplicate check `b > a + 1` and not `b > 0`?**
The first value `b` takes, at `a + 1`, must always be tried, even if it equals `nums[a]`. Comparing with `nums[a]` would wrongly skip groups that use the same value twice.

**3. An interviewer gives you ten minutes and you can't get the duplicate skips right. What is a reasonable fallback?**
Collect the triples in a set and convert to a list at the end. It costs extra memory and time on inputs with many repeats, but it is correct, and you can say how you would tighten it.
