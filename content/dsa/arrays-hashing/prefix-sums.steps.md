## 1
### How much did I spend between Tuesday and Thursday?

Sreeja runs a flower stall outside a temple in Guruvayur and writes down their net takings each day. Some days are negative: they bought stock and it rained.

```
day        Mon   Tue   Wed   Thu   Fri
takings      3     4    -2     5     2     (in hundreds of ₹)
index        0     1     2     3     4
```

Their son asks: **how did we do from Tuesday to Thursday?** Sreeja adds: 4, minus 2, plus 5. **Seven hundred rupees.**

Then they ask about Monday to Wednesday. Then Wednesday to Friday. Then Tuesday to Friday. **Each time, Sreeja goes back to the daily figures and adds them up again**, including numbers they have already added several times over.

### The problem, stated

This is a **range sum query**: given an array, answer many questions of the form *what is the sum of the elements from index l to index r, inclusive?*

```
nums = [3, 4, -2, 5, 2]

sum(1..3) = 4 + (-2) + 5  =  7
sum(0..2) = 3 + 4 + (-2)  =  5
sum(2..4) = -2 + 5 + 2    =  5
```

### The obvious code

```python
def range_sum(nums, l, r):
    total = 0
    for i in range(l, r + 1):
        total += nums[i]
    return total
```

Or, in one line, `sum(nums[l:r+1])`, **which is the same loop wearing a coat.** It looks at every element in the range.

### What it costs

For one question, this is perfect. **The trouble is the word "many".**

```
array length  n = 100,000
questions     q = 100,000
average range     ~50,000 elements

100,000 questions × 50,000 additions each
= 5,000,000,000 additions                   far too slow
```

One query is O(n). **q queries are O(n · q).** Think of a dashboard where every visitor drags a date slider over three years of sales.

### Notice the repetition

The question from the Big-O lesson was: *what am I computing more than once?* Here the answer is very visible. Lay Sreeja's four questions out and shade what each one added:

```
              Mon  Tue  Wed  Thu  Fri
Tue → Thu      ·    █    █    █    ·
Mon → Wed      █    █    █    ·    ·
Wed → Fri      ·    ·    █    █    █
Tue → Fri      ·    █    █    █    █
                         
Wednesday was added four times
```

Wednesday's figure was added in every single question. **All that adding is the same work, redone.**

### What would a shopkeeper do?

There is a very old solution to this, and it is on the right-hand side of every bank passbook. **A running balance.**

Your passbook doesn't just list transactions. After each one it prints the total so far. And if you want to know how much you gained between the 5th and the 20th, **you don't add up fifteen days of transactions. You subtract the balance on the 5th from the balance on the 20th.**

```
          takings   balance so far
start        —            0
Mon          3            3
Tue          4            7
Wed         -2            5
Thu          5           10
Fri          2           12

Tue → Thu  =  balance after Thu − balance before Tue
           =         10         −         3
           =   7    ✓
```

One subtraction. **And it would still be one subtraction if the question spanned three years.** That is the whole technique, and the next step turns it into code.

### When this applies

Before going on, notice what made it possible. Three conditions:

| Condition | Why it matters |
|---|---|
| **The array doesn't change** between questions | If Tuesday's figure is corrected, every balance after it is wrong |
| **There are many questions** | Building the balances costs O(n). For one question it isn't worth it |
| **The operation can be undone** | We subtract to remove the part we don't want. That works for sums, and it doesn't work for *maximum*: knowing the max of Mon–Thu and of Mon alone tells you nothing about the max of Tue–Thu |

The third is a good one to have thought about, because *"could you do the same for range maximum?"* is a natural follow-up, and the answer is no, not this way.

### Reading the picture

The array 3, 4, −2, 5, 2 is drawn **with a window over indexes 1 to 3, and those three cells highlighted.** That is one question: the sum from 1 to 3. Add it up. Then count how many additions you did, and imagine the window stretched over a lakh of cells. Finally, try to answer it from the balance table above with one subtraction.

### What an interviewer will push on

*"You have an array and will receive many queries for the sum of a subarray. How do you handle it?"* "A naive loop is O(n) per query. If the array is static, I'd precompute running totals once in O(n), and then any range sum is the difference of two totals, in O(1)."

> **New words**
> - **Range query:** a question about the elements between two indexes of an array.
> - **Subarray:** a contiguous run of elements from an array.
> - **Running total:** the sum of all elements up to some point.

### Check yourself

**1. How much work do 1,000 naive range-sum queries do on an array of 10,000 elements, if each range covers half the array?**
About 5 million additions: 1,000 queries of 5,000 elements each.

**2. Why doesn't the passbook trick work for "what was the largest single day between Tuesday and Thursday"?**
It relies on removing the unwanted part by subtraction. A maximum can't be undone: knowing the maximum up to Thursday and up to Monday doesn't determine the maximum of the days between.

## 2
### Build the passbook

So we will do what the bank does: **walk the array once and write down the running total as we go.** That new array of totals is called the **prefix sum array**, because each entry is the sum of a prefix, a beginning part, of the original.

### Define it in one sentence

Everything about this technique goes smoothly if you fix the definition precisely, and goes wrong by one index if you don't. **Here it is:**

> **`pre[i]` is the sum of the first `i` elements.**

Read it with actual numbers, on `nums = [3, 4, -2, 5, 2]`:

```
pre[0]  =  sum of the first 0 elements  =  (nothing)        =  0
pre[1]  =  sum of the first 1 elements  =  3                =  3
pre[2]  =  sum of the first 2 elements  =  3 + 4            =  7
pre[3]  =  sum of the first 3 elements  =  3 + 4 − 2        =  5
pre[4]  =  sum of the first 4 elements  =  3 + 4 − 2 + 5    = 10
pre[5]  =  sum of the first 5 elements  =  3 + 4 − 2 + 5 + 2 = 12
```

So:

```
nums          3    4   -2    5    2            5 elements
index         0    1    2    3    4

pre      0    3    7    5   10   12            6 entries
index    0    1    2    3    4    5
```

### The leading zero

**Five elements, six totals.** The extra one is the 0 at the front, *the sum of nothing*, and the callout on this step is about it: make the prefix array one longer, with a leading 0.

It is the opening balance in the passbook. It looks pointless and it removes a whole class of bugs, as you'll see in a moment.

One way to keep the indexing straight: **the prefix entries live in the gaps between the elements**, like fence posts between fence panels.

```
        3     4     -2     5     2
     │     │     │      │     │     │
     0     3     7      5     10    12
     ▲                              ▲
  before                          after
  everything                   everything
```

Five panels need six posts.

### Building it

Each total is the previous total plus one more element, so it takes a single pass:

```python
def build(nums):
    pre = [0]
    for x in nums:
        pre.append(pre[-1] + x)
    return pre

build([3, 4, -2, 5, 2])   # [0, 3, 7, 5, 10, 12]
```

**O(n) time, once.** Python also has it built in: `list(accumulate(nums, initial=0))`, from `itertools`.

### Answering a query

Now, the sum of `nums[l..r]`. Think in words first: **everything up to and including r, minus everything before l.**

```
everything up to and including index r   =  first r+1 elements  =  pre[r+1]
everything before index l                =  first l   elements  =  pre[l]

sum(l..r)  =  pre[r+1] − pre[l]
```

Check it on Sreeja's Tuesday to Thursday, which is l = 1, r = 3:

```
pre[3+1] − pre[1]  =  pre[4] − pre[1]  =  10 − 3  =  7   ✓
```

As a picture:

```
index        0    1    2    3    4
nums         3    4   -2    5    2
pre[4] = 10  ████████████████       first four
pre[1] =  3  ███                    first one
difference        ███████████   = 7   indexes 1..3
```

In code, the whole query is one line:

```python
def query(pre, l, r):
    return pre[r + 1] - pre[l]
```

**O(1).** It does not matter whether the range holds three elements or three crore.

### What the zero saved us

Now ask about a range that starts at the very beginning, `sum(0..2)`:

```
WITH the leading zero
  pre[3] − pre[0]  =  5 − 0  =  5   ✓    same formula

WITHOUT it  (pre = [3, 7, 5, 10, 12])
  pre[2] − pre[-1]  =  5 − 12  =  -7  ✗
  Python read the LAST element. no error, wrong answer
```

Without the zero you need `if l == 0` as a special case, and forgetting it gives a silently wrong answer in Python. **With the zero, the formula works for every valid l and r, including the whole array.** That is what *removes every edge case* means.

### The cost, before and after

```
n = 100,000 elements,  q = 100,000 queries

naive      q × n     =  5,000,000,000 additions
prefix     n + q     =        200,000 operations     25,000 × less

extra memory: one array of n + 1 numbers
```

It is the trade from the Big-O lesson again: **O(n) memory and O(n) preparation buy O(1) queries.**

### The same idea in two dimensions

Briefly, since it is a standard follow-up. **For sums over a rectangle in a grid, build prefix sums in both directions.** `P[i][j]` is the sum of the first i rows and first j columns, and any rectangle is four lookups:

```
rectangle  =  big  −  strip above  −  strip to the left  +  corner
```

The corner is added back because both strips removed it. It is used in image processing under the name *integral image.*

### Reading the picture

Two arrays are drawn: **`nums` with five cells, and below it `prefix` with six, starting at 0.** Two cells of the prefix are marked found: the 3 at index 1 and the 10 at index 4. **Those are the only two numbers needed for the query from the previous step.** Say which query, and do the subtraction. Then pick the two cells that would answer "Wednesday to Friday".

### What an interviewer will push on

*"Explain how prefix sums answer range queries."* "I precompute pre where pre[i] is the sum of the first i elements, with pre[0] = 0. Then the sum from l to r inclusive is pre[r+1] minus pre[l]. O(n) to build, O(1) per query, and the leading zero means ranges starting at index 0 need no special case."

> **New words**
> - **Prefix sum array:** an array whose i-th entry is the sum of the first i elements of another array.
> - **Preprocessing:** work done once, before queries arrive, to make each query cheaper.

### Check yourself

**1. Build the prefix array for `[5, 1, 4]`.**
`[0, 5, 6, 10]`.

**2. With `pre = [0, 2, 9, 9, 15]`, what is the sum of elements at indexes 1 to 3?**
`pre[4] − pre[1]` = 15 − 2 = 13.

## 3
### A different question

So far, someone tells us a range and we give them its sum. **Now turn it round:**

> **How many subarrays add up to 7?**

Nobody gives us the ranges. We have to find them. This is *Subarray Sum Equals K*, a very frequently asked problem, and it combines the two ideas of this module, prefix sums and hash maps, in a way that is worth understanding slowly.

### First, see what is being counted

On Sreeja's week, `[3, 4, -2, 5, 2]`, the subarrays that sum to 7 are:

```
[ 3   4] -2   5   2        3 + 4          = 7   ✓
  3 [ 4  -2   5]  2        4 − 2 + 5      = 7   ✓
  3   4  -2 [ 5   2]       5 + 2          = 7   ✓
```

Three of them. That's the answer our algorithm should produce, and we'll check it does.

### The brute force

Try every start and every end, keeping a running sum:

```python
def count_naive(nums, k):
    count = 0
    for l in range(len(nums)):
        total = 0
        for r in range(l, len(nums)):
            total += nums[r]
            if total == k:
                count += 1
    return count
```

It is correct and it is **O(n²)**: there are about n²/2 subarrays. At n = 1,00,000 that is five billion.

### Why not a sliding window?

Many people's first instinct is: grow a window while the sum is under 7, shrink it when it goes over. **That only works if all the numbers are positive**, because it relies on extending the window always increasing the sum.

We have a −2. Extending a window can *decrease* its sum, so "too big, shrink" is no longer valid reasoning. **Negative numbers are the signal to reach for prefix sums instead.** Saying this aloud in an interview is worth a lot.

### Rewrite the question

Here is the key move. From step 2, every subarray's sum is a difference of two prefix sums:

```
sum of a subarray  =  (prefix at its end)  −  (prefix at its start)
```

We want that to equal k:

```
prefix_end − prefix_start  =  k

rearranged:

prefix_start  =  prefix_end − k
```

Read the second line in words, because it is the entire solution:

> **If my running total is now `running`, then a subarray ending here sums to k for every earlier point where the running total was `running − k`.**

### Make it concrete

In passbook terms. **Your balance today is 10. You want to know: is there a stretch ending today in which I made exactly 7?**

There is one precisely if, at some earlier moment, **your balance was 3.** From 3 to 10 is a gain of 7.

```
balance:   0    3    7    5   10
                ▲              ▲
             was 3           now 10
                └── gained 7 ──┘
```

And if your balance had been 3 on *two* earlier occasions, there would be **two** such stretches, starting from each.

### So it's Two Sum

Look at the shape of that question. *At each position, has the value `running − k` appeared before?* **That is Two Sum's question, asked about running totals instead of elements.**

| | **Two Sum** | **Subarray sum = k** |
|---|---|---|
| Walk over | The elements | The elements, keeping `running` |
| Look up | `target − x` | **`running − k`** |
| Store | `x` | **`running`** |
| Map holds | value → index | **prefix → how many times seen** |

The map holds a **count**, in place of an index, because we are counting subarrays and the same running total can occur several times, each occurrence giving a separate subarray.

### The one line everybody forgets

Before the loop starts, what should the map contain? **Not nothing. It should contain `{0: 1}`.**

The running total before any elements is 0, and we have "seen" that once. It is the leading zero from step 2, again. Without it, **every subarray that starts at index 0 is missed**, because its matching earlier prefix is that opening 0:

```
[3, 4, ...],  k = 7

after the 4:  running = 7,  look for 7 − 7 = 0

map = {}        →  0 not found.  [3, 4] is MISSED   ✗
map = {0: 1}    →  0 found.      [3, 4] is counted  ✓
```

### The code

```python
def subarray_sum(nums, k):
    seen = {0: 1}          # the empty prefix
    running = count = 0
    for x in nums:
        running += x
        count += seen.get(running - k, 0)         # look
        seen[running] = seen.get(running, 0) + 1  # record
    return count
```

One pass. **O(n) time and O(n) space.** The next five steps run it, one element at a time, with k = 7.

### Look before you record

One ordering detail, for the same reason as in Two Sum. **The lookup comes before the current total is added to the map.** If k were 0 and we recorded first, `running − 0` would find the entry we had just written, and we would count an empty subarray at every position.

### Reading the picture

The array is drawn, and below it a map titled **prefix → times seen, with exactly one row: 0 → 1.** Nothing has been processed yet, so that row is not a result of anything: it is the opening balance. **Predict the first iteration before reading on.** After adding the 3, what is `running`, what do we look up and what will the map contain?

### What an interviewer will push on

*"Count the subarrays that sum to k. The array can contain negatives."* "Negatives rule out a sliding window. A subarray sums to k exactly when two prefix sums differ by k, so I keep a running total and a hash map from prefix sum to how many times it's occurred. At each step I add the count for running minus k. I seed the map with 0 → 1 for subarrays starting at index 0. O(n) time and space."

> **New words**
> - **Prefix sum (running total) at a point:** the sum of all elements up to and including that point.
> - **Seed:** an initial entry placed in a data structure before processing begins.

### Check yourself

**1. The running total is 15 and k is 6. What do you look up in the map?**
9. An earlier point where the total was 9 is the start of a subarray summing to 6.

**2. Why is the map seeded with `{0: 1}`?**
To account for the empty prefix. A subarray that starts at index 0 has 0 as the running total before it, so without the seed those subarrays would not be counted.

## 4
### Monday

Let's open the passbook and live through the week. **We want to know how many stretches of days made exactly ₹700**, which is k = 7.

We carry three things from day to day: the **running** balance, a **count** of stretches found and a map called **seen**, which remembers every balance we have had and how many times.

### The state before

```
nums      [  3    4   -2    5    2  ]        k = 7
             ▲
             i = 0

running   0
count     0
seen      { 0: 1 }        we have had a balance of 0 once: at the start
```

### Four lines, in order

Each iteration is the same four moves. We'll name them once and then reuse them for the rest of the lesson.

**1. Add today's figure to the balance.**

```
running = 0 + 3 = 3
```

**2. Work out which earlier balance would make a ₹700 stretch.**

```
running − k  =  3 − 7  =  −4
```

*If my balance had at some point been −4, then from there to now I would have gained exactly 7.*

**3. Ask how many times we have had that balance.**

```
seen.get(-4, 0)  →  0

count = 0 + 0 = 0
```

Never. **So no stretch ending on Monday sums to 7.**

**4. Record today's balance.**

```
seen[3] = 0 + 1 = 1
```

### The state after

```
running   3
count     0
seen      { 0: 1,  3: 1 }
```

### Check it against reality

Is it true that no subarray ending at index 0 sums to 7? **There is only one subarray ending at index 0, and it is `[3]`.** Its sum is 3. Correct.

It is worth doing this check for the first couple of steps of any algorithm you are learning. It turns the lookup from a trick into something you believe.

### "Ending here"

That phrase, *ending at index 0*, is doing a lot of work, and it is the idea that makes the counting correct.

**Every subarray has exactly one last element.** So if, at each index, we count all the subarrays that end there, we will have counted every subarray exactly once: none missed and none twice.

```
all subarrays of a 5-element array, grouped by where they end

ends at 0:  [3]
ends at 1:  [4]  [3 4]
ends at 2:  [-2]  [4 -2]  [3 4 -2]
ends at 3:  [5]  [-2 5]  [4 -2 5]  [3 4 -2 5]
ends at 4:  [2]  [5 2]  [-2 5 2]  [4 -2 5 2]  [3 4 -2 5 2]

15 subarrays. each appears in exactly one row
```

The algorithm processes this triangle **one row per iteration.** At index 4 there are five subarrays to consider, and it will deal with all five using a single lookup.

*"Count the things that end at i, for each i"* is a way of thinking that returns again and again, in sliding windows and in dynamic programming.

### Why −4 is a fine thing to look for

Some people pause at looking up a negative balance, since we haven't seen anything negative. **A miss is a perfectly good answer.** And balances certainly can be negative: if Sreeja had started the week by buying ₹900 of jasmine, the balance would dip below zero, and later lookups could find those points.

`seen.get(key, 0)` returns 0 for a key that isn't present, which is exactly right: *we have had that balance zero times, so add zero to the count.* **Using `seen[key]` here would raise a `KeyError`.**

```python
seen = {0: 1}
seen.get(-4, 0)   # 0
seen[-4]          # KeyError: -4
```

(A `defaultdict(int)` or a `Counter` also returns 0 for missing keys, and either is fine.)

### Start a trace table

We will add one row to this per step. By the end it will be the complete run:

```
 i │  x │ running │ look for │ found │ count │ seen after
───┼────┼─────────┼──────────┼───────┼───────┼────────────
 0 │  3 │    3    │    -4    │   0   │   0   │ 0:1  3:1
```

### The invariant

And the sentence that stays true throughout:

> **After processing index i, `count` is the number of subarrays summing to k that end at or before i, and `seen` holds every running total so far, including the initial 0.**

After Monday: count is 0, and there are no such subarrays ending at or before index 0 ✓. `seen` holds 0 and 3, the two balances we have had ✓.

### Reading the picture

The pointer is on index 0, the 3, and **the map has two rows: the seed, 0 → 1, and a new highlighted row, 3 → 1.** Read the new row aloud: *we have had a balance of 3 once.* Keep that row in mind. It is going to produce a hit three steps from now, and you might be able to work out already which balance will need it.

### What an interviewer will push on

*"Why does this count every subarray exactly once?"* "Every subarray has a unique end index. At each index I count the subarrays ending there that sum to k, by counting the earlier prefixes equal to running minus k. So each qualifying subarray is counted at its end index and nowhere else."

> **New words**
> - **Ending at i:** of a subarray, having index i as its last element.
> - **`dict.get(key, default)`:** returns the value for a key, or the default if the key is absent.

### Check yourself

**1. How many subarrays end at index 3 of any array?**
Four: they can start at index 0, 1, 2 or 3.

**2. With `seen = {0: 1}`, k = 5 and a first element of 5, what is `count` after the first iteration?**
1. Running becomes 5, the lookup is 5 − 5 = 0 and 0 has been seen once, so `[5]` is counted.

## 5
### Tuesday

A good day. **They took in ₹400.** Same four moves, and this time the lookup comes back with something.

### The state before

```
nums      [  3    4   -2    5    2  ]        k = 7
                  ▲
                  i = 1

running   3
count     0
seen      { 0: 1,  3: 1 }
```

### The four moves

```
1. add         running = 3 + 4 = 7
2. look for    running − k = 7 − 7 = 0
3. ask         seen.get(0) = 1        ◀── found, once
               count = 0 + 1 = 1
4. record      seen[7] = 1
```

**Our first stretch.**

### Which stretch is it?

The algorithm only told us *how many*. It's worth recovering *which*, because it shows what the hit means.

We looked for an earlier balance of 0, and found one. **When was the balance 0? At the very start, before Monday.** So the stretch runs from there to now:

```
balance    0         3         7
           │         │         │
           │   Mon   │   Tue   │
           │   +3    │   +4    │
           ▲                   ▲
      balance was 0        balance is 7
           └──── gained 7 ─────┘

subarray [3, 4]     3 + 4 = 7  ✓
```

### This is the seed earning its keep

Look at which row of the map produced that hit: **`0: 1`, the row we put there by hand before the loop began.**

Take it out and run this step again. We look for 0, the map contains only `{3: 1}` and we find nothing. **The subarray `[3, 4]` is silently missed.** The final answer would come out as 2 instead of 3, with no error and no warning.

This is the most common bug in this problem, by a distance. It has a recognisable signature: **the answer is right on some tests and too low on others, and the failing ones have a matching subarray that starts at index 0.**

### Check the other subarray

At index 1, two subarrays end: `[4]` and `[3, 4]`. We counted one.

```
[4]      sums to 4   not 7   not counted  ✓
[3, 4]   sums to 7           counted      ✓
```

And notice that the single lookup dealt with both. **Each possible start corresponds to one earlier balance**: starting at index 1 corresponds to the balance 3, and starting at index 0 to the balance 0. Asking *"how many earlier balances equal 0?"* is asking *"how many starts give a sum of 7?"*, all at once.

```
subarray ending here   balance at its start   sum = 7 − that
────────────────────   ────────────────────   ───────────────
[4]                              3                  4
[3, 4]                           0                  7   ◀── we want the 0
```

### The trace so far

```
 i │  x │ running │ look for │ found │ count │ seen after
───┼────┼─────────┼──────────┼───────┼───────┼─────────────
 0 │  3 │    3    │    -4    │   0   │   0   │ 0:1  3:1
 1 │  4 │    7    │     0    │   1   │   1   │ 0:1  3:1  7:1
```

### What if we wanted the stretches themselves?

A natural follow-up: *"return the start and end of each subarray."* The structure barely changes. **Store the indexes at which each balance occurred, in place of how many times:**

```python
from collections import defaultdict

def find_all(nums, k):
    seen = defaultdict(list)
    seen[0].append(0)              # balance 0, before index 0
    running, out = 0, []
    for i, x in enumerate(nums):
        running += x
        for start in seen.get(running - k, []):
            out.append((start, i))
        seen[running].append(i + 1)
    return out

find_all([3, 4, -2, 5, 2], 7)
# [(0, 1), (1, 3), (3, 4)]
```

Each pair is a start and end index, inclusive. **There are our three stretches from step 3.** Note that this version can take O(n²) time, simply because there can be that many subarrays to output.

And if the question were **the longest** subarray summing to k, you would store only the **first** index at which each balance occurred, since the earliest start gives the longest stretch. Same skeleton, a third choice of what to remember:

| The question | Store against each balance |
|---|---|
| **How many** subarrays sum to k? | How many times it occurred |
| **Which** subarrays? | Every index where it occurred |
| **The longest** one? | The first index where it occurred |
| **Does one exist?** | Nothing. A set |

### Reading the picture

The pointer is on the 4, at index 1, and it is **marked found: a subarray summing to 7 ends here.** In the map, the row **0 → 1 is marked found: that is the row that matched.** Put one finger on that row and one on the current cell. The subarray is everything between the point where the first was true and the second. Then note the new row the step added, 7 → 1.

### What an interviewer will push on

*"Now return the length of the longest subarray that sums to k."* "Same prefix sum idea, but I store the first index at which each prefix appeared and never overwrite it. At each index, if running minus k is in the map, the candidate length is the current position minus that index. I seed it with prefix 0 at position 0."

> **New words**
> - **Hit:** a lookup that finds its key.

### Check yourself

**1. A solution returns 2 where the answer is 3, and the missed subarray is the first two elements. What is the likely bug?**
The map wasn't seeded with `{0: 1}`, so subarrays starting at index 0 are not counted.

**2. For "longest subarray summing to k", why must you keep the first index for each prefix sum and not the last?**
The length is the current position minus the start, so the earliest start gives the longest subarray.

## 6
### Wednesday

It rained all day and the jasmine wilted. **Net: minus ₹200.**

This is the step where the negative number arrives, and it is worth slowing down, because negatives are the reason this algorithm exists at all.

### The state before

```
nums      [  3    4   -2    5    2  ]        k = 7
                       ▲
                       i = 2

running   7
count     1
seen      { 0: 1,  3: 1,  7: 1 }
```

### The four moves

```
1. add         running = 7 + (−2) = 5         the balance went DOWN
2. look for    running − k = 5 − 7 = −2
3. ask         seen.get(−2, 0) = 0
               count stays 1
4. record      seen[5] = 1
```

### The state after

```
running   5
count     1
seen      { 0: 1,  3: 1,  7: 1,  5: 1 }
```

No stretch ending on Wednesday made exactly 700. Check: the three subarrays ending here are `[-2]` = −2, `[4, -2]` = 2 and `[3, 4, -2]` = 5. None is 7. ✓

### Look at what the balance is doing

Draw the running total as a line:

```
balance
  12 ┤                          ╭── 12
  10 ┤                    ╭── 10
     │                   ╱
   7 ┤        7 ──╮     ╱
     │       ╱     ╲   ╱
   5 ┤      ╱       5 ╯
   3 ┤   3 ╯
     │  ╱
   0 ┼ 0
     └──┬────┬────┬────┬────┬────▶
       start Mon  Tue  Wed  Thu  Fri
```

**It isn't monotonic.** It went up to 7 and came back down to 5. Once that can happen, several intuitions break, and it's worth listing them:

- *"The sum is already over k, so extending further is pointless."* **False.** A later negative can bring it back
- *"A longer subarray has a larger sum."* **False**
- *"I can shrink the window from the left to reduce the sum."* **False.** Removing a −2 increases it

Every one of those is an assumption the sliding window technique makes. Here is the failure, concretely:

```
nums = [10, -3],  k = 7

sliding window:  take 10. sum is 10, over 7.
                 "too big, shrink"  → drop the 10. window empty
                 take -3. sum is -3. done.  found 0   ✗

prefix sums:     running 10, look for 3, miss
                 running  7, look for 0, HIT.  found 1 ✓
```

The subarray `[10, -3]` sums to 7, and the window threw away its first element before it could find out. **The prefix sum method assumes nothing about signs**, because it never reasons about growing or shrinking. It only asks whether a particular balance has occurred.

### A balance can repeat

Negatives also create the situation that explains why the map stores **counts.** If the balance can go down, it can return to a value it has already had.

Suppose Wednesday had been minus ₹400 instead. The balance would have gone 0, 3, 7, **3.** A balance of 3, for the second time:

```
seen = { 0: 1,  3: 2,  7: 1 }
                 ▲
                 had it twice
```

Now suppose that later the balance reaches 10, and we look for `10 − 7 = 3`. **We find it twice, and that is two different subarrays**, one starting after each occurrence:

```
balance   0    3    7    3  ...  10
               ▲         ▲        ▲
               │         └────────┤  stretch 2: gained 7
               └──────────────────┘  stretch 1: gained 7
```

So the line is `count += seen.get(running - k, 0)`, **adding the number of occurrences, and not `count += 1`.** Code that adds 1 passes many tests and fails exactly on inputs where a prefix sum repeats.

A minimal test that catches it:

```python
assert subarray_sum([0, 0], 0) == 3
# [0], [0], [0, 0]
```

With all zeros, the balance is 0 every single time, so the counts climb quickly. It is a very good test case to suggest yourself.

### The trace so far

```
 i │  x │ running │ look for │ found │ count │ seen after
───┼────┼─────────┼──────────┼───────┼───────┼──────────────────
 0 │  3 │    3    │    -4    │   0   │   0   │ 0:1 3:1
 1 │  4 │    7    │     0    │   1   │   1   │ 0:1 3:1 7:1
 2 │ -2 │    5    │    -2    │   0   │   1   │ 0:1 3:1 7:1 5:1
```

### Choosing between the two techniques

Since this comes up constantly, a small decision table:

| The problem | The values | Reach for |
|---|---|---|
| Longest or shortest subarray with sum ≤ k | **All positive** | Sliding window, O(1) space |
| Subarrays with sum exactly k | All positive | Either works |
| Subarrays with sum exactly k | **May be negative** | **Prefix sums + hash map** |
| Sum of a given range, asked many times | Any | Prefix sum array |

The first question to ask an interviewer, when you see "subarray" and "sum", is therefore: **"Can the values be negative?"** The answer picks the algorithm.

### Reading the picture

The pointer is on the −2, at index 2, highlighted and not marked found: **no hit this time.** The map has grown to four rows, with 5 → 1 as the newest. Two days remain, a 5 and a 2. For each, work out the running total and the value to look up, **and point at the row of the map that will answer.** Both are hits.

### What an interviewer will push on

*"Why can't you use a sliding window here?"* "A sliding window assumes that extending the window increases the sum and shrinking it decreases the sum, which needs non-negative values. With negatives, something like [10, −3] with k = 7 breaks it: the window is already over after the first element and discards it, though the pair sums to 7."

> **New words**
> - **Monotonic:** only ever increasing, or only ever decreasing.

### Check yourself

**1. What does `subarray_sum([0, 0, 0], 0)` return?**
6. Every subarray of three zeros sums to 0, and there are 3 + 2 + 1 of them.

**2. A solution does `if running - k in seen: count += 1`. On what kind of input is it wrong?**
On input where the same prefix sum occurs more than once before a match. Each occurrence is a separate starting point, so the count for that prefix must be added.

## 7
### Thursday

The festival begins and Sreeja sells out of garlands by noon. **Plus ₹500.** And this lookup hits, in a way that would be very hard to spot by eye.

### The state before

```
nums      [  3    4   -2    5    2  ]        k = 7
                            ▲
                            i = 3

running   5
count     1
seen      { 0: 1,  3: 1,  7: 1,  5: 1 }
```

### The four moves

```
1. add         running = 5 + 5 = 10
2. look for    running − k = 10 − 7 = 3
3. ask         seen.get(3) = 1        ◀── found
               count = 1 + 1 = 2
4. record      seen[10] = 1
```

**Second stretch found.**

### Recover it

When did we have a balance of 3? **At the end of Monday.** That row was written back in step 4. So the stretch is everything *after* Monday, up to and including today:

```
balance    0     3     7     5    10
           │ Mon │ Tue │ Wed │ Thu │
           │ +3  │ +4  │ -2  │ +5  │
                 ▲                 ▲
             was 3             now 10
                 └─── gained 7 ────┘

subarray [4, -2, 5]     4 − 2 + 5 = 7  ✓
```

Look at that subarray. **It has a negative number in the middle of it, it doesn't start at the beginning and its partial sums go 4, then 2, then 7.** Nothing about it announces itself. The algorithm found it with one dictionary lookup, using a fact it wrote down three days earlier.

### The subtraction cancels the middle

If it still feels slightly magical that we never looked at Tuesday or Wednesday, write the two balances out in full:

```
balance now     =  3  +  4  − 2  + 5   =  10
balance then    =  3                   =   3
                   ─────────────────
difference      =        4  − 2  + 5   =   7
```

**Everything the two have in common cancels, and what is left is exactly the subarray between them.** However much up and down happened inside, it is already included in the two totals.

It is the odometer in a car. To know how far you drove between Kochi and Kozhikode, you read it at both ends and subtract. It doesn't matter how many wrong turns you took.

### The off-by-one, stated once

One point of precision, since it causes real bugs when people adapt this code to return indexes. **If the earlier balance is the total after index j, then the subarray starts at j + 1.**

```
balance 3 is the total AFTER index 0   (Monday)
so the subarray is indexes 1 .. 3      (Tue, Wed, Thu)
                           ▲
                           j + 1
```

The balance belongs to the *gap* after Monday. That's the fence-post picture from step 2: the matching prefix marks a post, and the subarray is the panels that follow it.

### The trace so far

```
 i │  x │ running │ look for │ found │ count │ seen after
───┼────┼─────────┼──────────┼───────┼───────┼───────────────────────
 0 │  3 │    3    │    -4    │   0   │   0   │ 0:1 3:1
 1 │  4 │    7    │     0    │   1   │   1   │ 0:1 3:1 7:1
 2 │ -2 │    5    │    -2    │   0   │   1   │ 0:1 3:1 7:1 5:1
 3 │  5 │   10    │     3    │   1   │   2   │ 0:1 3:1 7:1 5:1 10:1
```

### Variations that are the same problem

At this point you have the whole technique, so it is a good place to see how far it reaches. Each of these is this algorithm with one thing changed:

**Subarrays whose sum is divisible by k.** Two prefixes differ by a multiple of k exactly when they leave **the same remainder.** So store `running % k`:

```python
def divisible(nums, k):
    seen = {0: 1}
    running = count = 0
    for x in nums:
        running = (running + x) % k
        count += seen.get(running, 0)
        seen[running] = seen.get(running, 0) + 1
    return count
```

**Longest subarray with equal numbers of 0s and 1s.** Treat each 0 as −1. Now *equal numbers* means *sums to zero*, which is two positions with **the same prefix.** Store the first index of each:

```python
def longest_balanced(bits):
    first = {0: -1}
    running = best = 0
    for i, b in enumerate(bits):
        running += 1 if b else -1
        if running in first:
            best = max(best, i - first[running])
        else:
            first[running] = i
    return best
```

**Subarrays with exactly k odd numbers.** Replace each value with 1 if it is odd and 0 if not, and count subarrays summing to k. **No new code at all.**

Recognising the disguise is most of the work. The common thread:

> **A question about a contiguous stretch, which can be answered by comparing something at its two ends.**

### Reading the picture

The pointer is on the 5, at index 3, marked found, **and in the map the row 3 → 1 is marked found.** That row was created in the very first iteration. Trace it: from the current total, 10, subtract 7 to get 3. Find the 3 in the map. Then, in the array, point at where the balance was 3 and sweep your finger to the current cell. **You have just drawn the subarray.**

### What an interviewer will push on

*"Count subarrays whose sum is divisible by k."* "Two prefix sums differ by a multiple of k exactly when they're congruent mod k, so I run the same algorithm with the map keyed by running mod k and look up the current remainder. Seed remainder 0 with a count of 1. In languages where % can be negative, I'd normalise it first."

> **New words**
> - **Congruent mod k:** leaving the same remainder when divided by k.

### Check yourself

**1. The running total is 20 now and was 13 after index 4. What subarray sums to 7?**
The one from index 5 up to the current index. It starts just after the position where the total was 13.

**2. How does treating 0 as −1 help find a subarray with equally many 0s and 1s?**
Such a subarray then sums to 0, which means the running total is the same at both of its ends, and that can be detected with a hash map of earlier totals.

## 8
### Friday

Last day. **Plus ₹200.** One more pass through the four moves and Sreeja can close the passbook.

### The state before

```
nums      [  3    4   -2    5    2  ]        k = 7
                                 ▲
                                 i = 4

running   10
count     2
seen      { 0: 1,  3: 1,  7: 1,  5: 1,  10: 1 }
```

### The four moves

```
1. add         running = 10 + 2 = 12
2. look for    running − k = 12 − 7 = 5
3. ask         seen.get(5) = 1        ◀── found
               count = 2 + 1 = 3
4. record      seen[12] = 1
```

When was the balance 5? **At the end of Wednesday, after the rain.** So the stretch is Thursday and Friday: `[5, 2]`, which sums to 7. ✓

It is rather pleasing that the worst day of the week left behind the exact balance that the last stretch needed.

### The complete run

```
 i │  x │ running │ look for │ found │ count │ subarray found
───┼────┼─────────┼──────────┼───────┼───────┼────────────────
 0 │  3 │    3    │    -4    │   0   │   0   │ —
 1 │  4 │    7    │     0    │   1   │   1   │ [3, 4]
 2 │ -2 │    5    │    -2    │   0   │   1   │ —
 3 │  5 │   10    │     3    │   1   │   2   │ [4, -2, 5]
 4 │  2 │   12    │     5    │   1   │   3   │ [5, 2]
```

**Three.** Exactly the three we listed by hand in step 3.

### The code, one last time

```python
def subarray_sum(nums, k):
    seen = {0: 1}
    running = count = 0
    for x in nums:
        running += x
        count += seen.get(running - k, 0)
        seen[running] = seen.get(running, 0) + 1
    return count
```

Read it now and each line should have a sentence attached:

- `seen = {0: 1}`: *before anything happened, the balance was 0*
- `running += x`: *today's balance*
- `count += seen.get(running - k, 0)`: *every earlier day with a balance k lower starts a stretch that ends today*
- `seen[running] = ...`: *remember today's balance for later days*

If you can say those four sentences, **you don't need to memorise the code.**

### The complexity

```
time    one pass, one lookup and one insert per element    O(n)
space   the map holds up to n + 1 different totals         O(n)

n = 100,000
brute force     5,000,000,000 steps
this              100,000 steps
```

### Can the space be improved?

A standard closing question. **In general, no**: any earlier balance might be needed by a later lookup, so they all have to be kept. If the values are known to be all positive, a sliding window solves it in O(1) space, which is exactly the trade from step 6.

### Break it on purpose

Before calling it finished, run the inputs most likely to expose a mistake. Each one targets a specific bug:

```python
assert subarray_sum([7], 7) == 1         # needs the {0: 1} seed
assert subarray_sum([1, -1, 1], 1) == 3  # needs counts, not a set
assert subarray_sum([0, 0], 0) == 3      # needs look-before-record
assert subarray_sum([], 7) == 0          # empty input
assert subarray_sum([-5, -2], -7) == 1   # negative k
```

Suggesting two or three of these yourself, and saying *why each one*, is one of the strongest things you can do at the end of a coding interview.

### The module on one page

You have now done all three lessons in this module, and they are one idea applied three times:

| Lesson | Walk the data once, remembering… | …so that you can answer |
|---|---|---|
| **Hash maps** | Values seen, with their index | *Is my partner behind me?* |
| **Counting and grouping** | Keys seen, with a count or a list | *How many like this? Which belong together?* |
| **Prefix sums** | Running totals seen, with a count | *How many stretches ending here sum to k?* |

And a way to choose, when a new problem arrives:

```
is it about pairs of elements?               → hash map of values
is it about items that "count as the same"?  → canonical key + hash map
is it about a contiguous stretch?
    given ranges, many queries               → prefix sum array
    find stretches with sum k                → prefix sums + hash map
    values all positive, longest/shortest    → sliding window (later)
```

### The whole answer, in one minute

> "A subarray's sum is the difference between the prefix sums at its two ends. So a subarray ending at the current index sums to k exactly when some earlier prefix sum equals the current one minus k. I walk the array once with a running total and a hash map from prefix sum to how many times it's occurred. At each element I add the count for running minus k, then record running. I seed the map with 0 → 1 for subarrays that start at index 0. It's O(n) time and O(n) space, and it works with negative numbers, where a sliding window wouldn't."

### Reading the picture

The last frame. **The pointer is on the 2, at index 4, marked found, and the row 5 → 1 is marked found.** The map has six rows: the seed and one balance for each day. Read them top to bottom and check that they are 0, 3, 7, 5, 10, 12, the same sequence as the prefix array from step 2. **That is the closing observation: the map is the prefix sum array, built as we go, and arranged so that it can be searched.**

### What an interviewer will push on

*"Walk me through Subarray Sum Equals K."* Give the one-minute answer above, then trace it on a five-element input with a table of running, lookup and count. Have the three edge tests ready: a single element equal to k, a repeated prefix sum and zeros with k = 0.

> **New words**
> - **Online algorithm:** one that processes input as it arrives and has the correct answer for everything seen so far at every point.

### Check yourself

**1. Trace `subarray_sum([2, -2, 2], 2)`. What is returned?**
3. The running totals are 2, 0, 2 and the matching subarrays are `[2]`, `[2]` and `[2, -2, 2]`.

**2. Why is the space O(n) even though the answer is a single integer?**
The map must keep every prefix sum seen so far, since any of them might match a lookup at a later index, and there can be n + 1 different ones.

**3. You are told all values are positive and asked for the longest subarray with sum at most k. Would you use this technique?**
No. With positive values a sliding window does it in O(n) time and O(1) space, since extending the window always increases the sum and shrinking it always decreases it.
