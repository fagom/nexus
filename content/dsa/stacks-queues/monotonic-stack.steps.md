## 1
### How many days until it gets warmer?

A weather app in Chennai shows, for each day, the temperature in degrees. Over eight days it reads:

```
day    0    1    2    3    4    5    6    7
temp  73   74   75   71   69   72   76   73
```

The app wants to tell the user, under each day: **"warmer in N days."** For day 0 (73°), the next day, day 1, is 74°, which is warmer: wait 1 day. For day 2 (75°), the next warmer day is day 6, at 76°: that is 4 days away. For the last day, nothing is warmer, so the answer is 0.

The complete answer is:

```
temp    73   74   75   71   69   72   76   73
answer   1    1    4    2    1    1    0    0
```

This is *Daily Temperatures*, and its general form is **"next greater element"**: for every element, find the nearest one to its right that is bigger.

### The direct way

For each day, walk forward until you meet something warmer:

```python
def daily_naive(t):
    out = [0] * len(t)
    for i in range(len(t)):
        for j in range(i + 1, len(t)):
            if t[j] > t[i]:
                out[i] = j - i
                break
    return out
```

On a falling sequence, like `[90, 80, 70, 60, ...]`, no day ever finds a warmer one, so every inner loop runs to the end: **O(n²).** For a year of hourly data, that is 77 million steps, and for a stream it never ends.

### What is being wasted?

Look at the data and ask the question from the Big-O lesson: *what is computed more than once?*

```
temp  73   74   75   71   69   72   76   73
```

Day 3 (71°) and day 4 (69°) each scan right to find something warmer. They both end up looking at day 5 (72°). **Day 5 is the answer for both**, and the scan for day 4 repeated what day 3 was about to do.

More precisely, a lot of days are *waiting* for the same event: a warm day arriving. When it arrives, it resolves several days at once. We want a structure that **keeps the days that are still waiting**, and settles them all when the answer shows up.

### Who is still waiting?

Walk left to right, and keep the set of days whose answer isn't known yet:

```
after day 0:   waiting = [0]            73° hasn't seen warmer
after day 1:   74° > 73°.  day 0 is resolved. waiting = [1]
after day 2:   75° > 74°.  day 1 is resolved. waiting = [2]
after day 3:   71° < 75°.  waiting = [2, 3]
after day 4:   69° < 71°.  waiting = [2, 3, 4]
```

Notice the temperatures of the waiting days: **75, 71, 69. They go down.** That is not an accident, and the summary of this step says why.

### The waiting list is always in decreasing order

Think about why. Suppose day `a` is waiting and a later day `b` arrives, with `b` warmer than `a`. Then `b` is the answer for `a`, so `a` stops waiting. **So any day still waiting has no warmer day after it so far**, which means every day that came later is no warmer than it. The waiting days therefore have temperatures that do not increase as we go from the oldest to the newest.

```
oldest waiting  ──────────────────▶  newest waiting
   75°              71°              69°
   (never increases from left to right)
```

That is a **monotonic stack**: a stack in which the values are always in sorted order, here non-increasing from the bottom to the top.

### Why a stack works

Now look at which days get resolved when a new temperature arrives. Take 72° at day 5, with the waiting stack `[75, 71, 69]`:

- 69° is on top. 72 > 69: **resolved**
- Next, 71° is on top. 72 > 71: **resolved**
- Next, 75° is on top. 72 < 75: **stop**

**The days that are resolved are exactly the ones at the top**, since the stack is sorted and we stop at the first one that is not smaller. We never look deeper. That is why a stack is the right structure and not a list we search.

### The rule

```
for each day i, with temperature t[i]:
    while the stack is not empty and t[i] > temperature of the day on top:
        pop that day d.   its answer is i − d
    push i
```

We push the **index**, not the temperature, because the answer is a distance in days, and the index lets us look up the temperature too.

### The code

```python
def daily_temperatures(t):
    out = [0] * len(t)
    stack = []                      # indexes of days still waiting
    for i, temp in enumerate(t):
        while stack and t[stack[-1]] < temp:
            d = stack.pop()
            out[d] = i - d
        stack.append(i)
    return out

daily_temperatures([73, 74, 75, 71, 69, 72, 76, 73])
# [1, 1, 4, 2, 1, 1, 0, 0]
```

Days that never get popped keep their initial answer of 0, which is what the problem wants.

### The cost

There is a `while` inside a `for`. The question to ask, as in the sliding window lessons, is **how many times can the inner loop run in total?** Each day is pushed once and popped at most once. So over the whole run there are at most n pushes and n pops.

```
time    O(n)      each index pushed once, popped at most once
space   O(n)      the stack, worst case a falling sequence
```

Compare the two on a thousand days: about 500,000 comparisons for the direct way, against at most 2,000 stack operations.

### Reading the picture

Three things are drawn: **the eight temperatures, a stack titled *waiting (index)* that is empty, and a row of eight zeros titled *answer*.** Every zero will be replaced by a number or stay as 0. Before the next step, predict the answer row yourself from the temperatures, then check it by running the loop.

### What an interviewer will push on

*"For each day, how many days until a warmer one?"* "A monotonic stack of indexes of days that haven't found a warmer day. For each new temperature, I pop every day on top that is colder, setting its answer to the index difference, and then push today. The stack is non-increasing in temperature, each index is pushed and popped once, so it's O(n)."

> **New words**
> - **Monotonic stack:** a stack whose values are kept in sorted order by popping elements that would break the order.
> - **Next greater element:** for each element, the nearest larger element to its right.
> - **Resolved:** having its answer determined and no longer waiting.

### Check yourself

**1. In `[30, 40, 50, 60]`, what is the answer for each day?**
`[1, 1, 1, 0]`.

**2. Why does the stack hold indexes rather than temperatures?**
The answer is a number of days between two positions, and the index gives both the position and, through the array, the temperature.

## 2
### Day 0

The first temperature is 73°. The stack is empty. There is nothing to compare it with.

### The state before

```
i = 0,  temp = 73
stack:  [ ]
answer: [0, 0, 0, 0, 0, 0, 0, 0]
```

### The move

The `while` loop's condition is `stack and t[stack[-1]] < temp`. The first part, `stack`, is false because the stack is empty, so **the loop body doesn't run.** Nobody is resolved. Then we push:

```python
stack.append(0)
```

```
stack:  [ 0 ]            the day 0, at 73°
answer: [0, 0, 0, 0, 0, 0, 0, 0]
```

### Why push even though nothing happened

Day 0 doesn't yet know whether a warmer day will come. **It might: it's waiting.** Every day gets pushed, because every day's own answer is unknown at the moment it arrives. Whether it is resolved quickly (by tomorrow) or never (by the end of the data) is decided by the days to come.

So the rhythm is the same for every day:

1. **Resolve** any earlier days that today answers
2. **Push** today, because today itself is now waiting

### Reading the stack

What does `[0]` say? *"Day 0 is waiting for a warmer day."* Since the stack holds indexes, the temperatures are `t[0] = 73`. In the picture the stack shows `0`, and the array above shows 73 at that position. When you read a trace, convert the stack's indexes back to temperatures in your head: it is easy to confuse the two.

```
stack (indexes):       [0]
stack (temperatures):  [73]
```

### Why indexes, again

The problem needs an answer in terms of distance. If we pushed 73 and later popped it, we would know the value but not **which day it was**, and not how far away the answer is. Pushing the index gives us both: the day and, by looking it up, the temperature. A general rule for monotonic stack problems:

> **Push the index. The value is always one lookup away. The position is not.**

### Trace table

```
 i │ temp │ stack before │ pops │ stack after │ answer
───┼──────┼──────────────┼──────┼─────────────┼──────────────────────
 0 │  73  │ []           │ none │ [0]         │ 0 0 0 0 0 0 0 0
```

### The invariant

> **After processing day i, the stack holds the indexes of days ≤ i that have no warmer day after them yet, in increasing order of index and non-increasing order of temperature. Every other day ≤ i has its answer filled in.**

For i = 0: day 0 is the only day, and it is waiting. ✓

### A cousin: previous greater element

The mirror problem is *"for each element, find the nearest larger one to its **left**."* The same stack gives it, with a different action. **When you arrive, after popping the smaller ones, whatever is on top is the answer**:

```python
def previous_greater(a):
    out, stack = [-1] * len(a), []
    for i, x in enumerate(a):
        while stack and a[stack[-1]] <= x:
            stack.pop()
        if stack:
            out[i] = stack[-1]       # nearest larger to the left
        stack.append(i)
    return out

previous_greater([73, 74, 75, 71, 69, 72, 76, 73])
# [-1, -1, -1, 2, 3, 2, -1, 6]
```

Two sides of the same technique. When popping, we learn the **next** greater for what we pop. After popping, the top is the **previous** greater for what we push.

### Reading the picture

The pointer is on day 0, `73`, highlighted, **and the waiting stack shows `0`.** The answer row is unchanged: all zeros. Before the next step, consider day 1, which is 74°. Say which items on the stack it will pop, if any, and what the answer row will look like afterwards.

### What an interviewer will push on

*"Find the next greater element to the left, and to the right, for every element."* "One monotonic stack pass for each direction. Moving right, popping gives the next greater for the popped element. After popping, the element at the top is the previous greater for the current one."

> **New words**
> - **Previous greater element:** the nearest larger element to the left.

### Check yourself

**1. Does day 0's push depend on anything in the stack?**
No. The stack is empty, so there is nothing to pop, and the day is pushed because its own answer is not yet known.

**2. In the previous-greater version, why is the answer read after the popping loop?**
Popping removes everything smaller than or equal to the current element, so what remains on top, if anything, is the nearest element that is larger.

## 3
### A warmer day

Day 1 is **74°.** The stack holds day 0, which was 73°. Now we pop.

### The state before

```
i = 1,  temp = 74
stack:  [ 0 ]      (73°)
answer: [0, 0, 0, 0, 0, 0, 0, 0]
```

### The move

The loop condition: stack is non-empty, and `t[0] = 73 < 74`. True.

```
pop 0            d = 0
out[0] = 1 − 0 = 1       day 0 waited 1 day
```

Check again: the stack is empty, so the loop stops. **Push day 1.**

```
stack:  [ 1 ]      (74°)
answer: [1, 0, 0, 0, 0, 0, 0, 0]
```

### Why the answer is i − d

Day 0's wait is the number of days between day 0 and the warmer day, which is day 1. `1 − 0 = 1`. It is a **distance in positions**, and that is why the stack held indexes. If the warmer day had been day 5, the answer for day 0 would be 5.

### What the pop means

This is the moment worth lingering on. **A pop is a resolution.** The stack held a day that had been waiting, and now a warmer day has arrived, so its wait is over and we write its answer. After the pop, **day 0 never touches the algorithm again.** It is not in the stack, it will not be compared with anything else, and its answer is final.

Compare with the direct approach, where day 0 would scan forward by itself. Here the **later days do the work of finding their earlier waiting days**, and they do it only when they arrive.

### Strict or not?

Look carefully at the comparison `t[stack[-1]] < temp`. It is strict: **equal temperatures do not resolve each other.** The problem says *warmer*, which means strictly higher. If day 0 and day 1 were both 73°, day 0 would stay on the stack, with 73° below 73°, which still obeys the non-increasing rule.

```
temps [73, 73, 75]

day 1:  73 < 73?  no.  day 0 stays.  stack [0, 1]
day 2:  75 > 73.  pops 1 (answer 1), then 0 (answer 2)
```

If the problem asked for *the next element that is greater **or equal**,* the comparison would be `<=`. Reading *strictly* versus *at least* is the first thing to do with a monotonic stack problem. A one-character difference changes the output.

### Trace table

```
 i │ temp │ stack before │ pops        │ stack after │ answer
───┼──────┼──────────────┼─────────────┼─────────────┼──────────────────────
 0 │  73  │ []           │ none        │ [0]         │ 0 0 0 0 0 0 0 0
 1 │  74  │ [0]          │ day 0 → 1   │ [1]         │ 1 0 0 0 0 0 0 0
```

### What if the stack were empty?

If the stack is empty after the pops, we still push. The stack being empty means that **no earlier day is waiting** at this moment, which is true here: day 0 just got resolved. The new day is the only one.

### Reading the picture

The pointer is on day 1, `74`, **and two cells are highlighted: day 1 as active and day 0 as found.** In the answer row, the first cell now shows 1, highlighted. The stack shows `1`: day 0 has left, day 1 has arrived. Predict the next frame. Day 2 is 75°. What does it pop and what is the answer row afterwards?

### What an interviewer will push on

*"What if equal temperatures count as warmer?"* "Then the comparison becomes less-than-or-equal, so equal values pop each other. I'd read the problem carefully for strict versus non-strict, because it changes the output."

> **New words**
> - **Strictly greater:** greater and not equal.

### Check yourself

**1. If `t = [70, 70]`, what are the answers under the strict rule?**
`[0, 0]`. Neither day has a strictly warmer day after it.

**2. After a pop empties the stack, is the current day still pushed?**
Yes. Every day is pushed, because its own answer is not yet known.

## 4
### Another step up

Day 2 is **75°.** The stack is `[1]`, holding day 1 at 74°.

### The move

```
75 > t[1] = 74 ?   yes.  pop 1.   out[1] = 2 − 1 = 1
stack empty.  push 2
```

```
stack:  [ 2 ]      (75°)
answer: [1, 1, 0, 0, 0, 0, 0, 0]
```

### Three steps, one pattern

The first three days are a rising run: 73, 74, 75. Each day resolved the one before it, and the stack never held more than one item. **On a strictly rising sequence the stack stays tiny**, and the answers are all 1:

```
temps   [60, 61, 62, 63, 64]
answer  [ 1,  1,  1,  1,  0]
stack    never holds more than one item
```

### The opposite extreme

Now picture a **falling** sequence:

```
temps   [64, 63, 62, 61, 60]
answer  [ 0,  0,  0,  0,  0]
stack   [0] → [0,1] → [0,1,2] → [0,1,2,3] → [0,1,2,3,4]
```

Nothing ever pops, and the stack grows to n. So the stack's size depends on the shape of the data: **a rising run keeps it small, a falling run makes it large.** Both are O(n) in the worst case, but they feel very different, and it is a good thing to be able to say.

### How this is "monotonic"

Consider what we have maintained so far. After day 2, the stack is `[2]`. After the next day, 71°, it will be `[2, 3]` (75° then 71°). The stack's temperatures, bottom to top, are 75, 71: **non-increasing**. The loop's job is to keep it that way:

```
before pushing day i:   pop everything colder than t[i]
                        → what remains is all ≥ t[i]
push i                  → the order is still non-increasing
```

The name *monotonic* just means "only goes one way". The pops are not a side effect. **They are how the stack keeps itself sorted.**

### Why it is correct to throw away the popped ones

An obvious doubt: **if we pop day 1 (74°) when 75° arrives, don't we lose it?** Later days might want to know about it.

They won't. Suppose a later day `j` is looking back. Day 2, at 75°, is both **newer and warmer** than day 1. Anything that day 1 could ever help with, day 2 can do better, because it is still around when day 1 would be and it is bigger. A day popped by a warmer, newer day is **dominated.**

This idea, discarding dominated candidates, is the heart of the technique and shows up again in the deque lesson. In words:

> **If a newer element is at least as good as an older one in every way that could matter, the older one is useless and can be dropped.**

### Trace table

```
 i │ temp │ stack before │ pops        │ stack after │ answer
───┼──────┼──────────────┼─────────────┼─────────────┼──────────────────────
 0 │  73  │ []           │ none        │ [0]         │ 0 0 0 0 0 0 0 0
 1 │  74  │ [0]          │ day 0 → 1   │ [1]         │ 1 0 0 0 0 0 0 0
 2 │  75  │ [1]          │ day 1 → 1   │ [2]         │ 1 1 0 0 0 0 0 0
```

### Reading the picture

Day 2, `75`, is active, **and day 1 is marked found. The answer row reads 1, 1, 0, 0, 0, 0, 0, 0.** The stack holds `2`. Now the temperature is about to fall. Predict the next three days, 71°, 69° and 72°, and say what the stack looks like after each.

### What an interviewer will push on

*"Why can you discard an element when you pop it?"* "It's dominated: the element that popped it is later and larger, so for any future element looking back, the new one is a better or equal candidate. Nothing the popped one could answer is lost."

> **New words**
> - **Dominated:** of a candidate, being no better than another in every way that matters, so safe to discard.

### Check yourself

**1. What does the stack look like after every day of the sequence `[5, 4, 3, 2, 1]`?**
It grows: `[0]`, `[0,1]`, `[0,1,2]`, `[0,1,2,3]`, `[0,1,2,3,4]`, and nothing is ever popped.

**2. Why is a popped element no longer needed?**
A newer, larger element has appeared, and it would be a better candidate than the popped one for any future element that looks back.

## 5
### A colder day

Day 3 is **71°.** The stack top is day 2 at 75°. This time no pops.

### The move

```
t[2] = 75 < 71 ?    no.   the loop stops immediately
push 3
```

```
stack:  [ 2, 3 ]      (75°, 71°)
answer: [1, 1, 0, 0, 0, 0, 0, 0]
```

### Nothing resolved

Two days are now waiting. Day 2 waits for something warmer than 75°. Day 3 waits for something warmer than 71°. **Day 3's wait is easier to end**, since 71 is a lower bar. And since day 3 is on top, it will be the first to be checked.

That ordering is what the stack gives us for free: **the days nearest the top are the ones with the lowest bar, so they will be resolved first.** The stack is sorted by exactly the property that decides who gets resolved next.

```
bottom                            top
75° (day 2)      71° (day 3)
 hardest to          easiest to
 resolve             resolve
```

### A cost note

A step that doesn't pop is the cheapest possible: one comparison and one push. **Most steps in a typical input are cheap**, and the expensive ones, where many items pop at once, are paid for by the pushes that came earlier. This is **amortised** cost, the same idea as the dynamic array's occasional resize.

A tally for all eight days of our example, as we'll complete it:

```
pushes: 8   (every day)
pops:   6   (days 0, 1, 4, 3, 5, 2 …)
```

The total of pops can never exceed the total of pushes. **So no matter how the pops are distributed, the sum is at most n.**

### The wrong version

A common wrong first attempt, worth seeing so you can recognise it. Many people write the resolving step as a loop over the stack, from the top down, checking every waiting day:

```python
for d in list(stack):            # ✗ scans the whole stack
    if t[d] < temp:
        out[d] = i - d
        stack.remove(d)          # ✗ O(n) removal
```

It works on small input and is O(n²) in the worst case, because it checks days that are provably not resolved. By the sortedness argument, **once the top fails the test, everything deeper fails too**, so the scan can stop. That early stop is what the `while` loop does.

### Why the while loop stops at the first failure

Here's the argument in full. The stack, from top to bottom, has non-decreasing temperatures: 71, 75. If 71 is not less than the new temperature, then 75 isn't either: it's even larger. So the first failure means all the rest fail. **That is the payoff of keeping the stack sorted.**

### Trace table

```
 i │ temp │ stack before │ pops        │ stack after │ answer
───┼──────┼──────────────┼─────────────┼─────────────┼──────────────────────
 0 │  73  │ []           │ none        │ [0]         │ 0 0 0 0 0 0 0 0
 1 │  74  │ [0]          │ day 0 → 1   │ [1]         │ 1 0 0 0 0 0 0 0
 2 │  75  │ [1]          │ day 1 → 1   │ [2]         │ 1 1 0 0 0 0 0 0
 3 │  71  │ [2]          │ none        │ [2, 3]      │ 1 1 0 0 0 0 0 0
```

### Reading the picture

The pointer is on day 3, `71`, **and the stack now shows two items: 2 and 3.** No cells in the array are marked found, because nothing was resolved. The answer row hasn't changed. Predict the next day, 69°, and then the one after it, 72°. Which one pops, and how many?

### What an interviewer will push on

*"Why does the inner while loop stop at the first failing comparison?"* "The stack is sorted, so if the top isn't smaller than the new value, nothing deeper is. That early stop is what keeps the loop amortised O(1) per element."

> **New words**
> - **Early stop:** ending a scan as soon as a fact guarantees that the rest of it would fail too.

### Check yourself

**1. After day 3, which waiting day has the easiest bar to clear?**
Day 3, at 71°. It is on top of the stack and has the lowest temperature.

**2. Why can the total number of pops never exceed n?**
Each pop removes an item that was pushed earlier, and each index is pushed exactly once.

## 6
### Down again

Day 4 is **69°.** Colder than the top, 71°. No pop.

### The move

```
t[3] = 71 < 69 ?    no.  stop.   push 4
```

```
stack:  [ 2, 3, 4 ]      (75°, 71°, 69°)
answer: [1, 1, 0, 0, 0, 0, 0, 0]
```

### The stack is now at its tallest

Three days waiting, and temperatures falling: 75, 71, 69. The next day, 72°, will be the interesting one: **it is warmer than the top two and cooler than the third.** It will pop twice and then stop.

You can already predict what will happen, because the stack is sorted:

```
72° arrives

 top   69°   72 > 69   pop, answer 5 − 4 = 1
       71°   72 > 71   pop, answer 5 − 3 = 2
       75°   72 < 75   STOP
```

That the stack shows its structure so clearly is a reason to love it.

### Draw the stack as a staircase

Here is a different view that some people find helpful. Plot the waiting days as bars:

```
temp
 75 │ ██
 74 │ ██
 73 │ ██
 72 │ ██
 71 │ ██ ██
 70 │ ██ ██
 69 │ ██ ██ ██
    └─────────────
       d2 d3 d4
```

A **descending staircase**, going down from the left to the right. The new temperature 72° is a horizontal line across the picture. **Every step lower than the line is resolved**, and the tall one on the left is not. Monotonic stacks are staircases, and an arrival cuts the lower steps off.

### What it means for the cost

Imagine a long staircase of a thousand days waiting, and then a very hot day. **It pops all thousand at once**, in a single step, and each popped day is resolved in O(1). That one step cost 1,000 operations, which is a lot. But those 1,000 operations were each prepaid by a push that happened earlier at O(1). So the **average** per day is still constant.

```
a day with 1,000 pops, preceded by 1,000 cheap days
= 2,000 operations for 1,001 days  ≈ 2 per day
```

### The invariant, still true

After pushing day 4, the stack holds days 2, 3 and 4, whose temperatures 75, 71, 69 don't increase from bottom to top, and every earlier day, 0 and 1, has its answer. ✓

### Trace table

```
 i │ temp │ stack before │ pops        │ stack after │ answer
───┼──────┼──────────────┼─────────────┼─────────────┼──────────────────────
 3 │  71  │ [2]          │ none        │ [2, 3]      │ 1 1 0 0 0 0 0 0
 4 │  69  │ [2, 3]       │ none        │ [2, 3, 4]   │ 1 1 0 0 0 0 0 0
```

### Reading the picture

Day 4, `69`, is the active cell, **and the stack shows three items: 2, 3 and 4, with 4 on top.** No cell is marked found. The answer row is as before. Say the heights of the three bars in the staircase: the first is the tallest. Then put a horizontal line at 72 on it and say which two bars the line goes over.

### What an interviewer will push on

*"What's the worst case for the stack's size?"* "A non-increasing sequence, where nothing is ever popped and the stack reaches n. That's why space is O(n). The time is still O(n), since pops are bounded by pushes."

> **New words**
> - **Staircase:** the shape of the monotonic stack's values: descending from bottom to top.

### Check yourself

**1. Which of days 2, 3 and 4 will a temperature of 72° resolve?**
Days 3 and 4: those with 71° and 69°. It is not above 75°, so day 2 stays.

**2. If a very hot day follows 1,000 waiting days, how many pops happen?**
All 1,000, in one step. They were each paid for by their earlier push, so the average cost per day stays constant.

## 7
### Two at once

Day 5 is **72°**, and it resolves two days in a single step.

### The state before

```
i = 5,  temp = 72
stack:  [ 2, 3, 4 ]       (75°, 71°, 69°)
answer: [1, 1, 0, 0, 0, 0, 0, 0]
```

### The loop

```
iteration 1:  top = 4  (69°)   69 < 72   pop 4.   out[4] = 5 − 4 = 1
iteration 2:  top = 3  (71°)   71 < 72   pop 3.   out[3] = 5 − 3 = 2
iteration 3:  top = 2  (75°)   75 < 72 ? NO.  stop
push 5
```

```
stack:  [ 2, 5 ]      (75°, 72°)
answer: [1, 1, 0, 2, 1, 0, 0, 0]
```

### Why the answers differ

Look at the two pops. **Day 4 (69°) waited one day. Day 3 (71°) waited two days**, though both were resolved by the very same arrival. The answer isn't how long the warmer day took to arrive. It is how far away that day is from the one asking:

```
day 3, 71°  ──────────▶ day 5, 72°    distance 2
day 4, 69°  ───▶        day 5, 72°    distance 1
```

One event, two different answers. This is why we store indexes and compute `i − d` at pop time.

### What the stack looks like now

```
bottom                 top
75° (day 2)      72° (day 5)
```

Still non-increasing: 75, 72. **The new day was pushed on top of what remained.** If we had not popped the smaller ones first, the order would have been broken: 75, 71, 69, 72. That is why the popping happens *before* the push, and not after.

### A bug: pushing before popping

```python
stack.append(i)                       # ✗ push first
while stack and t[stack[-1]] < temp:  # now the top is i itself
    ...
```

The top is the current day, so `t[stack[-1]] < temp` compares today with today: false. Nothing ever pops, and the stack becomes an unsorted list. Always **pop first, then push.**

### Trace table

```
 i │ temp │ stack before │ pops              │ stack after │ answer
───┼──────┼──────────────┼───────────────────┼─────────────┼──────────────────────
 3 │  71  │ [2]          │ none              │ [2, 3]      │ 1 1 0 0 0 0 0 0
 4 │  69  │ [2, 3]       │ none              │ [2, 3, 4]   │ 1 1 0 0 0 0 0 0
 5 │  72  │ [2, 3, 4]    │ day 4→1, day 3→2  │ [2, 5]      │ 1 1 0 2 1 0 0 0
```

### Previewing the generalisation

This lesson solved *next greater to the right.* The same stack answers a family of questions, with small variations:

| Question | Change |
|---|---|
| Next **smaller** element | Flip the comparison, pop while the top is **greater** |
| Next greater, **circular** array | Loop over the array twice (indexes mod n) |
| Previous greater | Read the top after popping |
| **Largest rectangle in a histogram** | Each bar finds its nearest shorter bar on each side |
| **Stock span** | Previous greater, with the answer a distance |
| **Sum of subarray minimums** | Nearest smaller on each side, to count subarrays |

The histogram problem is the most famous of these: for each bar, the widest rectangle in which it's the shortest runs from its nearest smaller bar on the left to the one on the right. **Both come from monotonic stacks.**

### A circular version

One variation you may well be asked: the array wraps around, so the next greater of the last element can be found at the start.

```python
def next_greater_circular(a):
    n = len(a)
    out, stack = [-1] * n, []
    for i in range(2 * n):             # go round twice
        x = a[i % n]
        while stack and a[stack[-1]] < x:
            out[stack.pop()] = x
        if i < n:
            stack.append(i)
    return out

next_greater_circular([1, 2, 1])   # [2, -1, 2]
```

The second lap only resolves; it doesn't push. The final 1 finds the 2 from the start.

### Reading the picture

Day 5, `72`, is active and **days 4 and 3 are marked found.** The answer row has gained two numbers: 2 at index 3 and 1 at index 4. The stack holds `2, 5`. Check the staircase: 75 then 72, falling. Then predict day 6, 76°: it is warmer than everything. How many pops?

### What an interviewer will push on

*"Largest rectangle in a histogram."* "For each bar I need the nearest strictly shorter bar on each side. A monotonic stack of increasing heights gives both in one pass: when a bar is popped, the new top is its left boundary and the arriving bar is its right boundary, so the width is known. O(n)."

> **New words**
> - **Circular array:** one in which the element after the last is the first.

### Check yourself

**1. Why do days 3 and 4 get different answers if they are resolved by the same day 5?**
The answer is the distance between each waiting day and the day that resolves it. Day 3 is two days away and day 4 is one.

**2. What goes wrong if you push the current day before popping?**
The top is the current day, so the comparison is with itself and nothing is popped, and the stack loses its sorted order.

## 8
### The hottest day

Day 6 is **76°**, the warmest of all, and it clears the stack.

### The state before

```
i = 6,  temp = 76
stack:  [ 2, 5 ]       (75°, 72°)
answer: [1, 1, 0, 2, 1, 0, 0, 0]
```

### The loop

```
top = 5  (72°)   72 < 76   pop 5.   out[5] = 6 − 5 = 1
top = 2  (75°)   75 < 76   pop 2.   out[2] = 6 − 2 = 4
stack is empty.  stop
push 6
```

```
stack:  [ 6 ]       (76°)
answer: [1, 1, 4, 2, 1, 1, 0, 0]
```

### Day 2's long wait

The answer for day 2 is **4.** Day 2 had been waiting since it arrived, at 75°. It sat at the bottom of the stack, through days 3, 4 and 5, which were all cooler. **It had been waiting patiently for four days**, and the stack had held it the whole time, at no cost, until the day that was warm enough came.

This is the beauty of the structure. **Day 2 was not looked at on days 3, 4 or 5.** The direct method would have scanned forward from day 2 across those days. The stack skipped them for free, because they were above it in the stack, and not even touched.

### Equal-warmth edge case

What would have happened on a day of exactly 75°? The strict comparison would not pop day 2, so it would remain, and the stack would hold two entries of 75 in a row. That is allowed: non-increasing, not strictly decreasing.

### The state

The stack holds only day 6. The stack was `[2, 5]` and it is now `[6]`. **It has emptied and refilled in one step.** That is the signature of a new maximum: it is warmer than everything in the stack, so it removes all of it.

```
a new maximum so far  →  pops everything  →  the stack is just that day
```

### A stack that tells you the record-breakers

A by-product is worth noticing. **The bottom of the stack is always the largest value seen that has no larger one after it yet**, which is the current overall maximum. After day 6, the bottom is day 6, at 76°, the largest temperature so far. So the stack's bottom is the running maximum, and the top is the most recent value.

### Trace table

```
 i │ temp │ stack before │ pops              │ stack after │ answer
───┼──────┼──────────────┼───────────────────┼─────────────┼──────────────────────
 5 │  72  │ [2, 3, 4]    │ day 4→1, day 3→2  │ [2, 5]      │ 1 1 0 2 1 0 0 0
 6 │  76  │ [2, 5]       │ day 5→1, day 2→4  │ [6]         │ 1 1 4 2 1 1 0 0
```

### Reading the picture

Day 6, `76`, is active, **and days 5 and 2 are marked found.** The answer row reads 1, 1, 4, 2, 1, 1, 0, 0. Only one day, day 7, remains. The last cell of the answer is still zero. Decide before the next step whether it can ever become non-zero.

### What an interviewer will push on

*"Which element is at the bottom of the stack?"* "The largest value seen so far that hasn't been beaten, which is the running maximum. It is never popped unless a larger value arrives."

> **New words**
> - **Record-breaker:** an element larger than everything before it.

### Check yourself

**1. How many days were waiting when day 6 arrived, and how many did it resolve?**
Two were waiting, days 2 and 5, and it resolved both.

**2. Why did day 2 get an answer of 4 even though it was at the bottom of the stack?**
It stayed there until the first day warmer than 75° arrived, which was day 6, four days later.

## 9
### The end of the data

The last day, day 7, is **73°.** Cooler than 76°. No pop.

### The move

```
t[6] = 76 < 73 ?   no.   push 7
stack:  [ 6, 7 ]       (76°, 73°)
answer: [1, 1, 4, 2, 1, 1, 0, 0]
```

The input is over. **The stack holds days 6 and 7, and they are never resolved**: no warmer day exists. Their answers stay at the initial 0, which is exactly what the problem asks for.

### The whole run

```
 i │ temp │ stack before │ pops               │ stack after │ answer
───┼──────┼──────────────┼────────────────────┼─────────────┼──────────────────────
 0 │  73  │ []           │ none               │ [0]         │ 0 0 0 0 0 0 0 0
 1 │  74  │ [0]          │ day 0 → 1          │ [1]         │ 1 0 0 0 0 0 0 0
 2 │  75  │ [1]          │ day 1 → 1          │ [2]         │ 1 1 0 0 0 0 0 0
 3 │  71  │ [2]          │ none               │ [2, 3]      │ 1 1 0 0 0 0 0 0
 4 │  69  │ [2, 3]       │ none               │ [2, 3, 4]   │ 1 1 0 0 0 0 0 0
 5 │  72  │ [2, 3, 4]    │ day 4→1, day 3→2   │ [2, 5]      │ 1 1 0 2 1 0 0 0
 6 │  76  │ [2, 5]       │ day 5→1, day 2→4   │ [6]         │ 1 1 4 2 1 1 0 0
 7 │  73  │ [6]          │ none               │ [6, 7]      │ 1 1 4 2 1 1 0 0
```

### The leftovers are answers too

What is left in the stack is meaningful: **days that will never see a warmer day.** For the temperature problem, that means answer 0, which the initial zeros already give. For a *next greater element* problem returning values, you would fill leftovers with −1:

```python
out = [-1] * n      # default for "none"
```

A common mistake is to initialise to `None` or to forget that the answer for the leftover days isn't computed anywhere in the loop, because they were never popped. The default does that work.

### Counting the work

```
pushes: 8   (one per day)
pops:   6   (days 0, 1, 4, 3, 5, 2)
left:   2   (days 6, 7)           8 − 6 = 2 ✓
```

Each of the 8 days was pushed once, and 6 were popped once. No day was handled more than twice. **That is the O(n) argument made visible.**

### The finished code

```python
def daily_temperatures(t):
    out = [0] * len(t)
    stack = []
    for i, temp in enumerate(t):
        while stack and t[stack[-1]] < temp:
            d = stack.pop()
            out[d] = i - d
        stack.append(i)
    return out
```

Read it with its sentences:

- `stack`: *days still waiting for something warmer, coolest on top*
- `while ... t[stack[-1]] < temp`: *today is warmer than the top, so the top's wait is over*
- `out[d] = i - d`: *how far back that day was*
- `stack.append(i)`: *today now waits*

### Test inputs

```python
assert daily_temperatures([]) == []
assert daily_temperatures([50]) == [0]
assert daily_temperatures([30, 40, 50, 60]) == [1, 1, 1, 0]
assert daily_temperatures([60, 50, 40, 30]) == [0, 0, 0, 0]
assert daily_temperatures([70, 70, 70]) == [0, 0, 0]       # strict
assert daily_temperatures([30, 60, 90]) == [1, 1, 0]
assert daily_temperatures([73, 74, 75, 71, 69, 72, 76, 73]) \
       == [1, 1, 4, 2, 1, 1, 0, 0]
```

The fifth checks the strict comparison. The second and fourth check that nothing is wrongly resolved.

### The pattern on a card

```
MONOTONIC STACK

when    "for each element, find the nearest bigger (or smaller)
         element to the left or right"
        histogram areas, stock spans, subarray minimums

how     stack of INDEXES of unresolved items, kept sorted
        for each new item:
            pop while the new item resolves the top
                (record the answer at pop time)
            push the new item

why     a popped item is dominated: newer and better.
        the first failing comparison means the rest fail too.

cost    O(n) time (each index pushed and popped once)
        O(n) space
```

### The whole answer, in one minute

> "I keep a stack of the indexes of days that are still waiting for a warmer day. Their temperatures never increase from bottom to top. For each new day, while it's warmer than the day on top, I pop that day and record the gap in indexes as its answer, then push today. Because the stack is sorted, the first day that isn't colder means none deeper is either, so I stop. Each index is pushed and popped at most once, so it's O(n) time and O(n) space. Days left on the stack get zero."

### Reading the picture

The final frame. **Day 7, 73°, is active, and the stack shows 6 and 7, the two days with no warmer successor.** The answer row is complete: 1, 1, 4, 2, 1, 1, 0, 0. Look at it against the temperature row and check two entries yourself: one with a long wait and one with a zero. Then say what would change if the last temperature were 80° instead of 73°.

### What an interviewer will push on

*"Generalise this."* "The stack pattern solves next or previous greater or smaller elements. The choice of comparison decides greater or smaller, and the direction of the scan decides next or previous. Histogram rectangles and subarray minimums use two such results per element."

> **New words**
> - **Default value:** the result given to elements that are never resolved, such as 0 or −1.

### Check yourself

**1. If the last temperature were 80°, what would the answer row be?**
`[1, 1, 4, 2, 1, 1, 1, 0]`. Day 7 would resolve day 6, since 80 > 76.

**2. What does an element left on the stack at the end mean?**
No later element ever resolved it, so it has no next greater element, and its default answer (0 or −1) stands.

**3. Why is this O(n) although there is a while loop inside the for loop?**
Each index is pushed once and popped at most once, so the total number of loop-body executions across the whole run is at most n.
