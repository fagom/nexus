## 1
### Looking for your name

You have taken an entrance exam, and the results are taped to the college gate: a list of roll numbers, **in no particular order.** You want to know whether yours is there.

There is only one thing you can do. **Start at the top and read down.** If there are 8 numbers, you read at most 8. If there are 800, at most 800. If there are eight lakh, you are going to be there until Tuesday.

You already understand Big-O. The rest of this lesson is learning to say what you just noticed, precisely.

### Count the steps

Here is the same thing as code. It looks for a value in a list and reports where it is:

```python
def find(a, target):
    for i in range(len(a)):
        if a[i] == target:
            return i
    return -1

find([3, 8, 12, 17, 21, 29, 35, 42], 35)   # 6
```

Trace it by hand, looking for 35:

```
index   value   is it 35?
  0       3        no
  1       8        no
  2      12        no
  3      17        no
  4      21        no
  5      29        no
  6      35        yes   → stop. 7 comparisons
```

Seven comparisons for this target. If we had wanted 3, one comparison. If we had wanted 99, which isn't there, all eight.

### Which number do we quote?

So the same code took 1, 7 or 8 steps. To describe the code in one phrase, **we usually take the worst case**: the most steps it could need for an input of that size. It is the honest promise. *This will never take more than about n comparisons.*

Call the number of items `n`. In the worst case:

```
items (n)        comparisons
        8                  8
       16                 16
    1,000              1,000
1,000,000          1,000,000
```

**Double the items and the work doubles.** That relationship is called linear, and it is written **O(n)**, said aloud as *"order n"* or *"big O of n".*

### What the O is hiding

This is the part that is usually rushed, so let's be slow. Suppose you count more carefully. Each turn of that loop does a comparison, an index lookup and an increment, say 3 operations, plus 2 operations of setup. The exact count is `3n + 2`.

Big-O throws away two things from that:

- **The constant in front.** `3n` becomes `n`. Whether each turn costs 3 operations or 5 depends on the language and the machine
- **The smaller terms.** `+ 2` disappears. At n = 1,000,000, two extra operations are irrelevant

So `3n + 2`, `5n + 100` and `n / 2` are **all O(n).** They are the same *shape*: a straight line.

Why is it reasonable to throw so much away? Because of what we want the notation for. **We want to know what happens when the input gets big.** Compare:

```
              n = 10     n = 1,000     n = 1,000,000
100n           1,000       100,000       100,000,000
n²               100     1,000,000   1,000,000,000,000
```

At n = 10, `100n` is the worse of the two. By a million, `n²` is **ten thousand times worse**, despite that big constant. The shape beats the constant, eventually and by any margin you like.

### How to read it off code

Most of the time you don't count. You look at the loops and ask **how many times the innermost line can run:**

```python
total = 0
for x in a:          # runs n times
    total += x       # O(1) each
# O(n)

for x in a:          # n
    print(x)
for x in a:          # then another n
    print(x)
# n + n = 2n  →  still O(n)

first = a[0]         # no loop at all
# O(1): the same work for 8 items or 8 million
```

Two loops **one after the other** add. They don't multiply. That is a common slip.

And **O(1)**, *constant*, is the name for work that doesn't depend on n at all.

### The loops you can't see

One trap, particularly in Python. **Some single lines contain a loop:**

```python
if target in a:        # scans a list: O(n)
m = max(a)             # looks at everything: O(n)
s = a[1:]              # copies n-1 items: O(n)
a.insert(0, x)         # shifts everything: O(n)
```

`target in a` looks like one step and is the whole `find` function above. Putting it inside a loop over `a` gives you n scans of n items, which is the subject of the next step.

### Reading the picture

The picture shows eight boxes with a pointer `i` at index 6, on the value 35. **The six boxes before it are marked done, and 35 is marked found.** Count the marked boxes: that is the work this search did. Then ask what the picture would look like if the target were 99. Every box would be done and none found, which is what "worst case" means here.

### What an interviewer will push on

*"What's the time complexity of this?"* Answer with the variable defined and the reason: "O(n), where n is the length of the array, because in the worst case I look at each element once." If there are two inputs, give both: searching each of m queries in a list of n is O(m·n).

*"Best case is O(1). Why not say that?"* Because it depends on getting lucky. The worst case is a guarantee, and it is what decides whether the code finishes on a bad input.

> **New words**
> - **n:** the size of the input, such as the length of an array.
> - **Big-O:** notation for how the amount of work grows as n grows, ignoring constant factors and smaller terms.
> - **O(1), constant:** work that stays the same however large n is.
> - **O(n), linear:** work that grows in proportion to n.

### Check yourself

**1. A function loops over an array once to find the minimum, then loops over it again to count how many times the minimum appears. What is its complexity?**
O(n). The loops are one after the other, so the work is about 2n, and the constant is dropped.

**2. What is the complexity of `for x in a: if x in a: ...` for a list `a`?**
O(n²). `x in a` scans the list, so there are n scans of up to n items.

## 2
### Everyone shakes hands

Eight people arrive at a meeting and, being polite, **each shakes hands with each of the others.** How many handshakes?

Count them without double counting. The first person shakes 7 hands. The second has already shaken the first's, so they have 6 new ones. Then 5, then 4:

```
7 + 6 + 5 + 4 + 3 + 2 + 1  =  28 handshakes
```

Now it is a wedding, with **800 guests**, and they are equally polite:

```
800 × 799 / 2  =  319,600 handshakes
```

The number of people went up 100 times. **The number of handshakes went up more than 10,000 times.** Lunch is cancelled. That is quadratic growth, and it is the most common way for working code to become unusable.

### The same thing in code

*Are there two numbers in this list that add up to 50?* The direct way is to try every pair:

```python
def has_pair(a, target):
    n = len(a)
    for i in range(n):
        for j in range(i + 1, n):
            if a[i] + a[j] == target:
                return True
    return False

has_pair([3, 8, 12, 17, 21, 29, 35, 42], 50)  # True
```

Trace the loops to see the handshakes:

```
i = 0   j goes 1 2 3 4 5 6 7     7 pairs
i = 1   j goes   2 3 4 5 6 7     6 pairs
i = 2   j goes     3 4 5 6 7     5 pairs
i = 3   j goes       4 5 6 7     4 pairs
i = 4   j goes         5 6 7     3 pairs
i = 5   j goes           6 7     2 pairs
i = 6   j goes             7     1 pair
                                ────────
                                28 pairs
```

`j` starts at `i + 1`, so each pair is checked once and nobody shakes their own hand.

### Why it is called n squared

In general the count is `n × (n − 1) / 2`. Multiply that out:

```
n(n − 1) / 2   =   n²/2  −  n/2
```

Apply the two rules from the previous step. **Drop the smaller term**, `n/2`. **Drop the constant**, the `1/2`. What is left is `n²`, so this is **O(n²).**

There is a picture that makes it obvious. All pairs of n items form a grid with n rows and n columns, and we are visiting half the grid:

```
       j→
     0 1 2 3 4 5 6 7
  0  · ■ ■ ■ ■ ■ ■ ■
i 1  · · ■ ■ ■ ■ ■ ■
↓ 2  · · · ■ ■ ■ ■ ■
  3  · · · · ■ ■ ■ ■
  4  · · · · · ■ ■ ■
  5  · · · · · · ■ ■
  6  · · · · · · · ■
  7  · · · · · · · ·
```

Half a square is still a square. **Double the side and the area goes up four times.**

### Feel the growth

This is the table worth internalising. Assume about 100 million simple comparisons a second, which is roughly a compiled language. Python is slower by a factor of 20 or more:

```
n           pairs              time, approx.
───────     ────────────────   ─────────────
100                    4,950   instant
1,000                499,500   instant
10,000            50 million   half a second
100,000            5 billion   50 seconds
1,000,000        500 billion   over an hour
1,000,000,000   5 × 10¹⁷       about 160 years
```

The last line is the *half a billion million* from the summary. **The same ten lines of code go from instant to longer than a lifetime, with no bug in them.** This is why you think about growth before you write.

It is also why these problems reach production. The code is tested with 200 rows, where it takes 3 milliseconds. A year later the table has 200,000 rows, **which is 1,000 times the data and a million times the work.**

### How to spot it

The callout on this step is the practical rule: **nested loops over the same data are the usual sign.** But the nesting is sometimes disguised. All three of these are O(n²):

```python
# 1. obvious
for x in a:
    for y in a:
        ...

# 2. the inner loop is hidden in `in`
for x in a:
    if 50 - x in a:        # a scan of a list
        ...

# 3. the inner loop is hidden in a copy
s = []
for x in a:
    s = s + [x]            # builds a new list every time
```

The third is nasty because it looks like appending. `s + [x]` copies all of `s` to make a new list, so the copies cost 1 + 2 + 3 + … + n. That is the handshake sum again. `s.append(x)` does the same job in O(n) total.

### When nested doesn't mean quadratic

And the reverse trap, which interviewers like. **Two nested loops are not automatically O(n²).** Ask how many times the inner line runs *in total*:

```python
for x in a:                  # n times
    for k in range(3):       # 3 times, whatever n is
        check(x, k)
# 3n  →  O(n)
```

The inner loop has a fixed length, so this is linear. Later in the course, the sliding window will show a loop inside a loop where the inner one runs n times *in total across the whole program*, which is also O(n).

### Is O(n²) always bad?

No. **It is bad when n is large.** For a list of the 28 states of India, comparing every pair is 378 comparisons and nobody should spend ten minutes avoiding it. The skill is knowing which situation you are in, and step 4 gives you the method.

### Reading the picture

The picture shows the same eight values with **two pointers at once: `i` at index 1 and `j` at index 4.** That is one handshake, one cell of the grid above. Count the pairs still to come if `i` stays at 1: `j` visits 5, 6 and 7. Then imagine `i` walking all the way along, with `j` sweeping the rest each time. **Two pointers that each cross the array, one inside the other, is what O(n²) looks like.**

### What an interviewer will push on

*"Your solution is O(n²). Can you do better?"* This is one of the most common follow-ups there is. Ask what the inner loop is doing. If it is **searching** for something, a hash map can often do it in O(1), or sorting plus binary search in O(log n). If it is **recomputing** something, you can usually carry it forward from the previous iteration. For the pair problem above, a set of values already seen makes it O(n).

> **New words**
> - **O(n²), quadratic:** work that grows with the square of the input size. Ten times the input is a hundred times the work.
> - **Brute force:** solving a problem by trying every possibility directly.

### Check yourself

**1. A quadratic function takes 2 seconds on 10,000 items. Roughly how long on 100,000?**
About 200 seconds. Ten times the input is a hundred times the work.

**2. Is this O(n²)? `for user in users: for day in range(7): send(user, day)`**
No, it is O(n). The inner loop always runs 7 times, so the total is 7n.

## 3
### A number between 1 and 100

Your niece thinks of a number between 1 and 100, and you have to guess it. **After each guess they say higher or lower.**

You would not guess 1, then 2, then 3. You would say **50.** *Higher.* Then **75.** *Lower.* Then **62.** With each question, half of the remaining numbers are gone, whichever answer they give. **You will have it in seven guesses at most.**

Now they think of a number between 1 and a million. How many guesses?

**Twenty.** That is the surprising fact this step is about.

### Why so few

Watch how many possibilities remain after each question:

```
guess    numbers left
  0       1,000,000
  1         500,000
  2         250,000
  3         125,000
  4          62,500
  5          31,250
  ...
 10             977
  ...
 15              31
 18               4
 19               2
 20               1   ◀── found
```

A scan removes **one** possibility per step. Halving removes **half of them** per step. The number of steps needed is *how many times you can halve n before you reach 1*, and that quantity has a name: **the logarithm of n**, to base 2.

```
log₂(8)             =  3      8 → 4 → 2 → 1
log₂(1,024)         = 10
log₂(1 million)     ≈ 20
log₂(1 billion)     ≈ 30
```

If logarithms make you uneasy from school, this is all you need. **log₂(n) is the number of halvings.** An algorithm that halves the problem each step is **O(log n).**

### The same thing on an array

This is **binary search**, and it needs one thing to be true: **the array must be sorted.** Look for 35:

```
[  3   8  12  17  21  29  35  42 ]     is 35 here?
               ▲
              mid = 17.   35 is bigger → discard the left half

[  .   .   .   .  21  29  35  42 ]
                      ▲
                     mid = 29.   35 is bigger → discard again

[  .   .   .   .   .   .  35  42 ]
                          ▲
                         mid = 35.   found. 3 comparisons
```

The scan in step 1 needed 7 comparisons for the same answer. In code:

```python
def search(a, target):
    lo, hi = 0, len(a) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if a[mid] == target:
            return mid
        if a[mid] < target:
            lo = mid + 1      # discard left half
        else:
            hi = mid - 1      # discard right half
    return -1
```

`lo` and `hi` mark the part that could still contain the answer. **Each turn of the loop moves one of them past `mid`**, so that part halves.

### Why sorted matters so much

Try it on an unsorted array and see what breaks. **You look at the middle, it is 17 and you want 35. Which half do you throw away?** You have no idea. 35 could be anywhere.

Sortedness is what lets one comparison tell you something about thousands of elements you never looked at. **That is the general idea: structure in the data buys you the right to skip work.**

### But sorting isn't free

So should you always sort first, then binary search? Do the arithmetic. **Sorting costs O(n log n)**, which for a million items is about 20 million operations.

```
ONE search in a million unsorted items
  scan                         1,000,000
  sort, then binary search    20,000,000 + 20     ← much worse

10,000 searches in the same items
  scan each time          10,000,000,000
  sort once, then search      20,000,000 + 200,000   ← 500× better
```

**Sorting is an investment.** It loses for one lookup and wins enormously for many. That reasoning, pay once to make a repeated operation cheap, comes back constantly: it is also why databases have indexes.

### The ladder so far

Put the shapes side by side and notice how far apart they are:

```
n            O(log n)    O(n)         O(n log n)       O(n²)
─────────    ────────    ──────────   ──────────   ──────────────
100              7             100          700           10,000
10,000          14          10,000      140,000      100 million
1,000,000       20       1,000,000   20 million       10¹²
```

`O(n log n)` is the one new entry. It is what you get by doing a logarithmic amount of work for each of n items, or, as in merge sort, a linear amount of work on each of log n levels. **In practice it behaves almost like linear.**

### How to spot logarithmic code

Look for the input, or the range being considered, **being divided by a constant each time around:**

```python
while n > 1:
    n = n // 2         # O(log n)

i = 1
while i < n:
    i *= 2             # O(log n): doubling up is halving down

for i in range(0, n, 2):
    ...                # O(n)! stepping by 2 is n/2 steps
```

The last one catches people. **Adding 2 each time is linear. Multiplying by 2 each time is logarithmic.**

And you don't need to say which base. Log base 2 and log base 10 differ by a constant factor, which Big-O drops.

### Reading the picture

The picture shows the array after one halving. **The first four values are dimmed: they have been ruled out without being examined individually.** `lo` is at 4, `hi` at 7 and `mid` at 5, on the value 29. Say which way the search goes next, given that the target is 35. Then say how many boxes will be dimmed after that move.

### What an interviewer will push on

*"Why is binary search O(log n)?"* "Each comparison halves the remaining search range, so after k steps there are n/2ᵏ candidates. It stops when that reaches 1, which is when k is log₂ n."

*"The array is unsorted. Would you sort it to binary search?"* "For a single lookup no, a scan is O(n) and sorting is O(n log n). If there are many lookups, yes, or I'd build a hash set for O(1) membership."

> **New words**
> - **Logarithm (base 2):** the number of times a value can be halved before reaching 1.
> - **O(log n), logarithmic:** work that grows with the number of halvings. A thousand times the input adds about ten steps.
> - **Binary search:** finding a value in sorted data by repeatedly checking the middle and discarding half.

### Check yourself

**1. Binary search takes at most 20 steps on a million items. Roughly how many on a billion?**
About 30. A billion is a thousand times a million, and a thousand is about 2¹⁰, so it adds ten halvings.

**2. Is `i = 1; while i < n: i += 3` logarithmic?**
No, it is O(n). It adds a constant each time, so it takes about n/3 steps. Logarithmic loops multiply or divide.

## 4
### Before you write anything

Two candidates get the same problem: *given a list of up to 200,000 transactions, find whether any two have amounts that sum to a given value.*

The first starts typing immediately. Twelve minutes later they have clean nested loops. The interviewer asks, *how long will that take on 200,000?* **They work it out on the spot, go pale and start again with half the time gone.**

The second reads the problem and says this, before touching the keyboard:

> "n is up to 2 lakh. Checking all pairs would be about 2 × 10¹⁰ operations, which is far too slow. So I'm looking for O(n) or O(n log n). That suggests a hash set, or sorting with two pointers."

**That took fifteen seconds and it decided the solution.** This step is how to do that.

### The one number to remember

> **A computer does roughly 10⁸ simple operations per second.** A hundred million, or ten crore.

It is an approximation that is good enough to plan with. Compiled languages like C++ and Java can do somewhat more. **Python does more like 10⁶ to 10⁷**, so take a zero or two off.

Time limits in online judges and reasonable expectations in interviews are usually a second or two. So the question becomes: **for this n, which shapes come in under about 10⁸?**

### The sum, four times

Take a shape, put n into it and compare with 10⁸. That's the entire technique.

```
n = 5,000      is O(n²) okay?
   5,000² = 25,000,000 = 2.5 × 10⁷          ✓ under 10⁸

n = 200,000    is O(n²) okay?
   200,000² = 40,000,000,000 = 4 × 10¹⁰     ✗ 400 times over

n = 200,000    is O(n log n) okay?
   200,000 × 18 ≈ 3,600,000 = 3.6 × 10⁶     ✓ easily

n = 20         is O(2ⁿ) okay?
   2²⁰ ≈ 1,000,000 = 10⁶                    ✓ easily
```

To do these in your head, **count zeros.** 200,000 is 2 × 10⁵. Squaring it doubles the zeros: 4 × 10¹⁰.

### The table

Run that sum for each shape and you get a table that is worth memorising, because it turns the constraints line of a problem into a hint:

| If n is at most | You can afford | Operations | Which suggests |
|---:|---|---:|---|
| 12 | O(n!) | 5 × 10⁸ | Try every ordering |
| 20–25 | O(2ⁿ) | 10⁶–3 × 10⁷ | **Try every subset.** Backtracking |
| 500 | O(n³) | 10⁸ | Three nested loops, some DP |
| 5,000 | O(n²) | 2.5 × 10⁷ | All pairs, 2D DP |
| 10⁵–10⁶ | **O(n log n)** or O(n) | 10⁶–2 × 10⁷ | **Sorting, heaps, hashing, two pointers** |
| 10⁸ | O(n) | 10⁸ | A single tight pass |
| 10⁹ or more | **O(log n)** or O(1) | 30 | **Binary search on the answer, or a formula** |

### Read it backwards

The callout in the summary is the insight: **work backwards from the limits.** The problem setter chose n. They chose it so that the intended solution passes and the naive one doesn't. **So n is leaking information about the answer.**

- *"1 ≤ n ≤ 15"*. Nobody writes such a tiny limit by accident. **It is inviting you to try all subsets**
- *"1 ≤ n ≤ 1,000"*. An O(n²) solution is probably intended
- *"1 ≤ n ≤ 10⁵"*. They are specifically ruling out O(n²)
- *"1 ≤ n ≤ 10¹⁸"*. You can't even read that many items. **There is a logarithmic trick or a formula**

In a real interview the limit often isn't given. **Ask for it.** *"How large can the input be?"* is one of the best first questions available, and it shows exactly the right instinct.

### Exponential and factorial

Two shapes in the table haven't been explained yet, and they grow frighteningly.

**O(2ⁿ)** appears when you make a yes/no choice for each of n items: take it or leave it. **Each extra item doubles the work.**

```
n = 10       1,024
n = 20   1 million
n = 30   1 billion
n = 40   1 trillion
```

**O(n!)** appears when you try every ordering of n items. There are n choices for first place, n − 1 for second and so on:

```
n =  5         120
n = 10   3.6 million
n = 12   480 million
n = 15   1.3 trillion
```

This is why they are only usable for very small n.

### Say it out loud

The second callout is about the interview itself: **say the target complexity before coding.** A script that works:

```
1. "How big can n be?"
2. "The brute force is ___, which is O(___)."
3. "At n = ___ that's about ___ operations,
    which is / isn't fine."
4. "So I'm aiming for O(___). I'll try ___."
```

Four sentences, under half a minute. **If your plan is wrong, the interviewer can redirect you now**, instead of watching you implement it for fifteen minutes. And it shows that you are choosing, and not guessing.

### Limits of the method

It is an estimate, so keep two things in mind. **Constants are real**: an O(n log n) solution that allocates objects in Python can lose to a tight O(n log n) loop by 50 times. And **check every variable**: a problem with n = 1,000 strings of length 10,000 has 10⁷ characters, and an algorithm that compares every pair of strings character by character is 10¹⁰.

### Reading the picture

The picture is the table itself, in five rows: **a limit on the left and the complexity to aim for on the right.** Cover the right column with your hand and try to produce it from the left, using the 10⁸ rule. When you can do all five without looking, this step is learned.

### What an interviewer will push on

*"How did you know to look for an O(n log n) solution?"* "From the constraint. With n up to 10⁵, a quadratic solution is about 10¹⁰ operations, which is roughly a hundred times more than fits in a second. O(n log n) is under 2 million."

*"What if n were only 500?"* "Then I'd write the O(n²) version. It's 250,000 operations, it's simpler and simpler is less likely to have bugs."

> **New words**
> - **Constraint:** a stated limit on the size or values of the input.
> - **O(2ⁿ), exponential:** work that doubles with each additional item.
> - **O(n!), factorial:** work proportional to the number of orderings of n items.

### Check yourself

**1. A problem says n ≤ 2,000. Is an O(n²) solution reasonable?**
Yes. 2,000² is 4 million, well under 10⁸.

**2. A problem says n ≤ 18 and asks for the best subset of items. What does the limit suggest?**
Trying every subset. 2¹⁸ is about 260,000, which is trivial.

**3. You have an O(n³) idea and n is 10,000. Estimate it.**
10⁴ cubed is 10¹², about ten thousand times more than fits in a second. You need a different approach.

## 5
### The notebook

A receptionist at a clinic in Kozhikode is asked a hundred times a day: *has this patient been here before?*

The patient register has 40,000 names, in the order people first came. **For each question, they could read the register from the top.** Or they could spend one afternoon copying the names into an alphabetical notebook with thumb tabs, after which every question takes five seconds.

The notebook takes up a shelf. **They have traded space for time.** That trade is probably the single most useful move in all of algorithm design.

### Watch it happen

Take the pair problem from step 2. *Are there two numbers that add up to 50?* The quadratic solution tried all pairs. Look at what its inner loop was actually doing:

> For each number `x`, **search the rest of the array for `50 − x`.**

It is a search. And a search can be made instant by remembering things in a **hash set**, a structure that answers *have I seen this value?* in O(1), however many values it holds.

So walk the array once, and at each number ask whether its partner has already gone past:

```
target 50

i   x    need 50−x   seen before?      seen, after
0    3      47           no             {3}
1    8      42           no             {3, 8}
2   12      38           no             {3, 8, 12}
3   17      33           no             {3, 8, 12, 17}
4   21      29           no             {3, 8, 12, 17, 21}
5   29      21           YES ✓          → 21 + 29 = 50
```

One pass, six steps. In code:

```python
def has_pair(a, target):
    seen = set()
    for x in a:
        if target - x in seen:    # O(1)
            return True
        seen.add(x)               # O(1)
    return False
```

### Compare the two

```
                   time     extra memory
nested loops       O(n²)    O(1)    two indexes
hash set           O(n)     O(n)    up to n values

at n = 100,000
nested loops       5,000,000,000 comparisons   ~ a minute or more
hash set                 100,000 lookups       ~ a few ms
```

**We spent memory proportional to n and bought a speed-up proportional to n.** That is the summary of the step.

### Space complexity

Just as we described time, we can describe memory. **Space complexity is how the extra memory an algorithm needs grows with n.** The same notation:

```python
def total(a):
    s = 0
    for x in a:
        s += x
    return s
# time O(n), space O(1): one variable, whatever n is

def squares(a):
    return [x * x for x in a]
# time O(n), space O(n): builds a list of n items

def grid(n):
    return [[0] * n for _ in range(n)]
# time O(n²), space O(n²)
```

By convention we count **extra** memory, beyond the input itself. The array was going to be there anyway.

### Memory you don't see

The second half of the step's text is the one that catches people: **recursion costs space.**

This function appears to store nothing at all:

```python
def count_down(n):
    if n == 0:
        return
    count_down(n - 1)
```

No list, no set. But `count_down(5)` can't finish until `count_down(4)` has, which is waiting for `count_down(3)`. **Every unfinished call is kept in memory, in a stack frame:**

```
count_down(5)     waiting
count_down(4)     waiting
count_down(3)     waiting
count_down(2)     waiting
count_down(1)     waiting
count_down(0)     running      ← six frames at once
```

At its deepest there are n frames, so **the space complexity is O(n).** And Python gives up at about 1,000 frames by default. The same job as a `while` loop is O(1) space. The recursion lesson comes back to this.

### How much is O(n), really?

It is worth attaching real numbers, because "O(n) memory" sounds free and sometimes isn't:

```
a Python set of integers: very roughly 50–100 bytes per value

n = 100,000           ~ 10 MB     nothing
n = 10 million        ~ 1 GB      think about it
n = 1 billion         ~ 100 GB    doesn't fit on your laptop
```

So for a billion values, the hash set answer is wrong, and you would sort on disk, split the data or accept an approximate answer. **Trading memory for time assumes you have the memory.** Saying so, unprompted, is a good sign in an interview.

### The trade runs both ways

The same idea appears in many costumes. It is worth seeing them as one:

| Spend memory on | To avoid | You will meet it in |
|---|---|---|
| A hash set of values seen | Searching again | Arrays and hashing |
| A running total at each index | Re-adding a range | **Prefix sums** |
| Answers to sub-problems | Recomputing them | **Dynamic programming** |
| A sorted copy | Scanning | Binary search |
| A cache in front of a database | Repeating a query | System design |

And sometimes you go the other way, **spending time to save memory**: compressing a file, or recomputing a value instead of storing it because it is cheap to compute and large to keep.

### How to find the trade

When you have a slow solution, one question finds it surprisingly often:

> **What am I computing or searching for more than once?**

Then: *what could I remember so that I don't have to?* For the pair problem, the answer was *which values I have seen.* For a range-sum problem it will be *the total so far.* For Fibonacci it will be *the answers I already worked out.*

### The whole lesson on one card

```
1. Count how the work grows with n.
   one pass O(n) · all pairs O(n²) · halving O(log n)

2. Drop constants and smaller terms.

3. Read the limit. Aim for about 10⁸ operations.

4. If it's too slow, ask what's being repeated,
   and spend memory to remember it.

5. State both: time AND space.
```

### Reading the picture

Two things are drawn: the array, with `i` at index 4 on the value 21, and beside it **a map called `seen`, holding 3, 8, 12 and 17 with the index where each appeared.** That is exactly what has gone past so far. Do the next step yourself: if the target is 38, what does the algorithm look up at `i = 4`, and does it find it? Then point at which of the two pictures is the *space* in space complexity.

### What an interviewer will push on

*"Can you do it faster?"* Look for repeated work and offer the trade explicitly: "I can get from O(n²) to O(n) time by keeping a hash set of values seen, at the cost of O(n) extra space."

*"Can you do it in O(1) space?"* "If I'm allowed to sort in place, yes for the extra structure: sort in O(n log n) and use two pointers from both ends. That gives up some time, and it mutates the input, so I'd check that's acceptable."

> **New words**
> - **Space complexity:** how the extra memory an algorithm uses grows with the input size.
> - **Hash set:** a collection that can add a value and check whether a value is present in O(1) on average.
> - **Stack frame:** the memory holding one function call's local variables while the call is unfinished.

### Check yourself

**1. What are the time and space complexity of checking a list for duplicates with a hash set?**
O(n) time and O(n) space. One pass, with up to n values stored.

**2. A recursive function calls itself once on `n - 1` and allocates nothing. What is its space complexity?**
O(n), for the n stack frames that exist at the deepest point.

**3. You need to find duplicates among 5 billion ids and have 8 GB of RAM. Is a hash set the answer?**
No. It would need hundreds of gigabytes. Sort externally on disk or partition the ids by hash and process one partition at a time.
