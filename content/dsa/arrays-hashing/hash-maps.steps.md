## 1
### Two items for exactly ₹12

You are at a tea stall with a ₹12 coupon that must be spent **exactly, on two items.** The prices on the board are:

```
₹3   ₹8   ₹11   ₹5   ₹7
```

Which two? You could try every pair: 3 and 8, 3 and 11, 3 and 5 and so on. But watch what you do in your head after a moment. You look at the ₹7 and you don't try it against anything. **You think: "seven, so I need a five. Is there a five?"**

That small change, from *which pairs exist?* to *is the partner here?*, is the entire lesson.

### State the problem

This is **Two Sum**, probably the most asked interview question there is:

> Given an array `nums` and a number `target`, return the indexes of two elements that add up to `target`.

```
nums   = [3, 8, 11, 5, 7]
target = 12
answer = [3, 4]          because nums[3] + nums[4] = 5 + 7
```

### The first solution, and its cost

Trying every pair is a fine place to start, and in an interview you should say it out loud before improving it:

```python
def two_sum(nums, target):
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return [i, j]
```

Two nested loops over the same array, so **O(n²).** For five prices it is 10 checks. For a lakh of prices it is about 5 billion.

### Look at what the inner loop is for

Fix `i`. Say `nums[i]` is 7. The inner loop walks the array testing whether `7 + nums[j] == 12`. But there is **exactly one value that can make that true:**

```
7 + ? = 12     →     ? = 12 − 7 = 5
```

So the inner loop is not really doing arithmetic. **It is searching for a 5.** In general, at index i, the only number that helps is `target − nums[i]`, called the **complement.**

Now the question is: *can we find out whether a value is present without scanning?*

### A structure that answers instantly

Think of the pigeonholes for letters in an office. If letters were in one heap, finding Meena's would mean going through the heap. **If there is a hole labelled M, you go to the hole.**

A **hash map** does that for any value:

1. It owns an array of slots, called buckets
2. A **hash function** turns the key into a number
3. That number picks the bucket

```
key 5  ──hash──▶  bucket 5 of 8   ┌───┬───┬───┬───┬───┬────────┬───┬───┐
                                  │   │   │   │ 11│   │ 5 → 3  │   │   │
                                  └───┴───┴───┴───┴───┴────────┴───┴───┘
                                    0   1   2   3   4     5      6   7
```

To check whether 5 is present, **hash 5, go to that bucket and look.** You never touch the other keys, so it takes about the same time with ten keys or ten million: **O(1) on average.**

Two keys sometimes hash to the same bucket, which is called a **collision.** The map handles it, and resizes itself to keep collisions rare. That is why the guarantee says *on average.*

### Map or set?

Python gives you both, built the same way:

| | Stores | Answers | Write |
|---|---|---|---|
| `set` | Keys only | *Have I seen 5?* | `seen.add(5)` |
| `dict` | Key → value | *Have I seen 5, **and where?*** | `seen[5] = 3` |

Our problem asks for **indexes**, so knowing that a 5 exists isn't enough. We need to know it was at index 3. **So a dict, from value to index.**

```python
seen = {}
seen[5] = 3        # the value 5 is at index 3
5 in seen          # True   O(1)
seen[5]            # 3      O(1)
9 in seen          # False  O(1)
```

One warning that matters: `5 in some_dict` is O(1), and **`5 in some_list` is O(n).** They look identical on the page.

### The plan

Walk the array once, left to right. At each element:

```
1. work out the complement:   need = target − x
2. ask the map:               have I seen need?
3. if yes  →  done. return its index and mine
   if no   →  write down  x → my index,  and move on
```

The next five steps run this, by hand, on our five prices.

### Reading the picture

Two things are drawn: the array `3, 8, 11, 5, 7` and, below it, a map titled **seen: value → index, which is empty.** Before going on, predict what the map will contain just before the algorithm looks at the 7. If you can write that down, you already understand the solution.

### What an interviewer will push on

*"Why a hash map and not a list for `seen`?"* "Because I need membership checks in O(1). With a list, each check is a scan and I'd be back at O(n²)."

*"Is hash lookup always O(1)?"* "On average. If many keys collide, a lookup can degrade towards O(n). With a decent hash function and resizing that is rare, so O(1) average is the figure to reason with."

> **New words**
> - **Hash function:** a function that turns a key into a number, used to choose where the key is stored.
> - **Hash map (dict):** a structure mapping keys to values, with O(1) average lookup and insertion.
> - **Complement:** the value needed to complete a target, here `target − x`.
> - **Collision:** two different keys landing in the same bucket.

### Check yourself

**1. Target is 20 and the current value is 14. What do you look up?**
6, the complement, which is 20 − 14.

**2. You need to know whether a username has already appeared in a stream, and nothing else. Set or dict?**
A set. Only presence matters, and there is no value to associate with the key.

## 2
### The first person through the door

Imagine you are standing at the door of a dance class where everyone must be paired so that **their two ages add up to 12.** It's a strange class. You have a notebook.

The first child arrives, and is 3. They need a partner aged 9. **You look in your notebook. It is blank.** Of course it is: nobody has come yet. So you write down *"a 3-year-old, first in"* and wave them inside.

That is the whole of this step. It is worth doing slowly once, because the next four are the same three movements.

### The state before

```
nums    [  3    8   11    5    7  ]      target 12
           ▲
           i = 0

seen    { }                              empty
```

### Movement 1: compute the complement

```
x    = nums[0]      = 3
need = target − x   = 12 − 3 = 9
```

*To finish a pair with this 3, I would need a 9.*

### Movement 2: ask

```
is 9 a key in seen?     seen = { }     →  no
```

There is no 9 behind us. **Note the precise claim.** We have not learned that there is no 9 in the array. We have learned that there is no 9 *among the elements before index 0*, which is none of them.

### Movement 3: remember

```
seen[3] = 0         "the value 3 is at index 0"
```

State after:

```
nums    [  3    8   11    5    7  ]
           ▲
seen    { 3: 0 }
```

### In code

These three movements are the entire loop body:

```python
def two_sum(nums, target):
    seen = {}                     # value -> index
    for i, x in enumerate(nums):
        need = target - x         # 1. complement
        if need in seen:          # 2. ask
            return [seen[need], i]
        seen[x] = i               # 3. remember
```

`enumerate` hands you the index and the value together. At this moment `i` is 0 and `x` is 3, the condition on line 2 is false and line 3 runs.

### Why ask before remembering?

This ordering is the one subtle thing in the solution, and interviewers probe it. **Swap the two and see what breaks.**

Take `nums = [6, 1, 9]` with target 12. The correct answer doesn't exist: no two elements sum to 12. Now run the wrong order:

```
i = 0, x = 6

WRONG ORDER
  remember:  seen = {6: 0}
  ask:       need = 6.  is 6 in seen?  YES
  return [0, 0]        ◀── paired the 6 with itself

RIGHT ORDER
  ask:       need = 6.  is 6 in seen?  no
  remember:  seen = {6: 0}
  ...continues correctly
```

If you store yourself first, **you can find yourself.** Asking first guarantees that whatever you find is at a strictly earlier index. It's the child who looks in the notebook before writing their own name in it.

### The invariant

There is a sentence that describes what is true every time the loop comes round, and being able to say it is worth more than memorising the code:

> **At the start of step i, `seen` contains exactly the elements before index i, each with its index.**

Check it now: at the start of step 0, `seen` should contain the elements before index 0, which is nothing. It's empty. ✓ At the start of step 1 it should contain just the 3. We've just made that true. ✓

A statement like this, which holds before every iteration, is called a **loop invariant.** If you can state it, you can reconstruct the code, and you can argue that the code is right.

### But don't we miss pairs by only looking back?

A very reasonable worry. The 3 might have a partner **later** in the array, and at this moment we only looked behind us and found nothing.

We don't miss it. **Every pair has a later member.** If the answer is indexes (0, 4), then when we reach index 4, the element at 0 will be in the map, and the pair is found *from the later end.*

```
pair (earlier, later)

at "earlier":  partner hasn't arrived. we write ourselves down
at "later":    partner is in the map.  FOUND
```

So each pair gets exactly one chance to be discovered, at the moment its second element is read, and that is enough.

### Reading the picture

The pointer `i` is on index 0, the value 3, and the map has gained one row, highlighted: **3 → 0.** Read that row aloud as a sentence: *"I have seen a 3, and it was at index 0."* Then predict the lookup at the next step. What is `x`, what is `need` and will it be found?

### What an interviewer will push on

*"Why do you check before inserting?"* "So an element can't pair with itself. If I insert first and x is exactly half the target, the lookup finds x itself and I return the same index twice."

*"You only look at earlier elements. Why is that enough?"* "Any valid pair has a second element. When I reach it, the first is already in the map."

> **New words**
> - **Loop invariant:** a statement that is true at the start of every iteration of a loop.
> - **`enumerate`:** Python's built-in for looping over indexes and values together.

### Check yourself

**1. After processing index 0 of `[10, 2, 7]` with target 9, what is in `seen`?**
`{10: 0}`. The complement, −1, was not found, so 10 was recorded with its index.

**2. What would `two_sum([4, 9], 8)` wrongly return if the insert came before the check?**
`[0, 0]`. The 4 would be stored and then found as its own complement.

## 3
### The second person arrives

Back at the door with the notebook. It has one line in it: *a 3-year-old, first in.* **The second child walks up, and is 8.**

The same three movements. *8 needs a 4. Is there a 4 in my notebook? No. Write down the 8.*

This step is deliberately uneventful, and there are two things worth learning from an uneventful step: what a **miss** actually tells you, and how to trace code by hand, which is a skill you will be tested on.

### The state before

```
nums    [  3    8   11    5    7  ]      target 12
                ▲
                i = 1

seen    { 3: 0 }
```

The invariant holds: `seen` contains exactly the elements before index 1.

### The three movements

```
1. complement    need = 12 − 8 = 4
2. ask           4 in {3: 0} ?          →  no
3. remember      seen[8] = 1
```

State after:

```
nums    [  3    8   11    5    7  ]
                ▲
seen    { 3: 0,  8: 1 }
```

### What a miss tells you

It can feel as though nothing happened. **Something did: we have proved a fact.** Since 4 was not in the map, and the map holds everything before index 1:

> **No pair exists among the first two elements.**

Check it: the only pair so far is 3 + 8 = 11. Not 12. ✓

And this compounds. After each miss, we know there is no answer anywhere in the elements processed so far. The algorithm is continuously ruling out every pair it has passed, **without ever forming those pairs.** At the end of five elements it will have ruled out ten pairs using five lookups. That is where the speed comes from.

```
after index   elements seen   pairs ruled out   lookups made
     0              1                0               1
     1              2                1               2
     2              3                3               3
     3              4                6               4
```

The pairs column grows like n². **The lookups column grows like n.**

### How to trace by hand

In an interview, after writing code, you will usually be asked to *walk through it on an example.* Many people do this by waving at the screen and narrating what they hope happens. **There is a better way, and it takes thirty seconds: make a table with one column per variable.**

For this problem:

```
 i │  x │ need │ need in seen? │ seen after
───┼────┼──────┼───────────────┼──────────────
 0 │  3 │   9  │      no       │ {3:0}
 1 │  8 │   4  │      no       │ {3:0, 8:1}
```

Then fill in one row at a time, **doing only what the code says**, and not what you know the answer to be. That discipline is what finds bugs. If your code has `seen[i] = x` where it should have `seen[x] = i`, a table shows it on the second row:

```
 i │  x │ need │ seen after
───┼────┼──────┼────────────
 0 │  3 │   9  │ {0: 3}      ◀── keys are indexes. we will
 1 │  8 │   4  │ {0: 3, 1: 8}    never find a value in this
```

### Which way round is the map?

That bug deserves a moment, because it is the commonest one here. **A dict is fast in one direction only: from key to value.** So ask what you will be searching *by*, and make that the key.

- We will ask *"have I seen the value 4?"* So **the value is the key**
- We want back *"at which index?"* So **the index is the value**

```python
seen[x] = i      # ✓  look up by value, get an index
seen[i] = x      # ✗  look up by index. we have a list for that
```

A rule that generalises to nearly every hash map problem: **the key is what you will ask about. The value is what you want to be told.**

### What about memory?

Notice that the map is growing by one entry per miss. In the worst case, with no pair until the end, **it holds n entries: O(n) extra space.** That is the price of the speed, and you should state it when you give the complexity.

```
                 time     extra space
nested loops     O(n²)    O(1)
hash map         O(n)     O(n)
```

### Reading the picture

The pointer has moved to index 1, on the 8, and the map now shows two rows, with **8 → 1 highlighted as the newest.** Cover the picture and write both rows from memory. Then do the next step on paper before reading it: the value is 11. Write `need`, whether it is found and the map afterwards.

### What an interviewer will push on

*"Walk me through your code on this input."* Draw a table with a column for each variable and fill one row per iteration, saying the values aloud. It's faster and more convincing than narrating, and it is how you catch your own off-by-one before they do.

> **New words**
> - **Trace (dry run):** executing code by hand on a small input, recording the value of each variable as it changes.
> - **Miss:** a lookup that does not find its key.

### Check yourself

**1. After a lookup at index 6 misses, what do you know about the first seven elements?**
That no two of them sum to the target. Every earlier pair was ruled out by earlier misses, and every pair involving index 6 was ruled out by this one.

**2. You want to find the first index at which each character of a string appeared. What is the key and what is the value?**
The character is the key, since that is what you look up, and the index is the value, since that is what you want back.

## 4
### A number that looks hopeless

The third child at the door is **11.** They need a partner aged 1. You check the notebook: a 3 and an 8. No 1. You write down the 11.

You might already feel that this one was never going to work. 11 is nearly the whole target by itself. **Should the algorithm be clever and skip it?** That question leads somewhere useful, so this step runs the movement and then takes up the question.

### The state before

```
nums    [  3    8   11    5    7  ]      target 12
                     ▲
                     i = 2

seen    { 3: 0,  8: 1 }
```

### The three movements

```
1. complement    need = 12 − 11 = 1
2. ask           1 in {3: 0, 8: 1} ?     →  no
3. remember      seen[11] = 2
```

And the trace table grows a row:

```
 i │  x │ need │ found? │ seen after
───┼────┼──────┼────────┼──────────────────
 0 │  3 │   9  │   no   │ {3:0}
 1 │  8 │   4  │   no   │ {3:0, 8:1}
 2 │ 11 │   1  │   no   │ {3:0, 8:1, 11:2}
```

### Should we have skipped it?

The tempting optimisation: *if `x` is nearly as big as the target, or bigger, it can't be part of a pair, so don't bother.*

With prices, which are positive, you could get away with skipping values larger than the target. **But nothing in the problem says the numbers are positive.** Try it with a negative:

```
nums = [15, -3],  target = 12

with the "clever" skip
  i = 0:  15 > 12, skip it.  seen = {}
  i = 1:  need = 15.  not in seen.  no answer found   ✗

without it
  i = 0:  need = -3.  not in seen.  seen = {15: 0}
  i = 1:  need = 15.  FOUND.  return [0, 1]           ✓
```

15 is bigger than the target and is half of the answer. **The hash map solution makes no assumption about sign, size or order, and that is one of its strengths.** It works unchanged with negatives, zeros and unsorted input.

The lesson in general: **before adding a shortcut, ask what it assumes, and check that the problem gave you that assumption.** And then ask whether it helps at all. Here it would save a constant amount of work on an algorithm that is already O(n).

### Questions to ask before coding

That exchange is a good argument for spending twenty seconds on the input before writing anything. For Two Sum, the questions worth asking an interviewer are:

```
"Can the numbers be negative?"       decides if shortcuts are safe
"Can there be duplicates?"           affects what the map holds
"Is there always an answer?"         decides what to return if not
"Exactly one answer, or many?"       return early, or collect
"Is the array sorted?"               if so, two pointers, O(1) space
"Indexes or values?"                 dict, or just a set
```

The last two can change the solution completely.

### When there is no answer

The third question has a line of code attached. **If the loop finishes without returning, what does the function do?** In Python it silently returns `None`, which may or may not be what the caller expects. Make it deliberate:

```python
def two_sum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        need = target - x
        if need in seen:
            return [seen[need], i]
        seen[x] = i
    return []          # no pair adds up to target
```

### Edge cases in ten seconds

With the code written, run the smallest inputs in your head. It costs almost nothing:

```
nums = []             loop never runs       → []        ✓
nums = [12]           need 0, miss, store   → []        ✓ can't pair alone
nums = [6, 6]         i=1: need 6, found    → [0, 1]    ✓ two different 6s
nums = [0, 12]        i=1: need 0, found    → [0, 1]    ✓ zero is fine
```

The third is a nice one. **Two equal values are allowed to pair, because they are two different elements.** One value can't pair with itself. The check-then-insert order from step 2 gets both right, with no special case.

### Reading the picture

Index 2 is active, on the 11, and the map has three rows with **11 → 2 highlighted.** The array has two values left, 5 and 7. **Predict both remaining steps before you continue.** One of them is a miss and one is a hit: which, and why that order?

### What an interviewer will push on

*"Does your solution work with negative numbers?"* "Yes. It only relies on x + y = target being equivalent to y = target − x, which holds for any integers. I deliberately don't skip large values, since a large positive can pair with a negative."

*"What if the array were sorted?"* "Then I could use two pointers from both ends: O(n) time and O(1) extra space, no hash map needed. If I had to sort it first, that would cost O(n log n) and I'd lose the original indexes unless I kept them."

> **New words**
> - **Edge case:** an input at the boundary of what is allowed, such as an empty array or repeated values.

### Check yourself

**1. What does the algorithm return for `nums = [-4, 9, 16]`, target 12?**
`[0, 2]`. At index 2 the complement is −4, which was recorded at index 0.

**2. Why is skipping every `x > target` an unsafe optimisation?**
It assumes all values are non-negative. With negatives, a value larger than the target can be half of a valid pair, as with 15 and −3 for a target of 12.

## 5
### Nearly there

The fourth child is **5**, and needs a 7. You run your finger down the notebook: 3, 8, 11. **No 7.** You write down the 5.

Here is the slightly maddening thing: **the 7 is standing right behind them.** They are the very next child in the queue. Their partner is one place away, and the algorithm says "not found" and moves on.

This is the most instructive miss of the four.

### The state before

```
nums    [  3    8   11    5    7  ]      target 12
                          ▲
                          i = 3

seen    { 3: 0,  8: 1,  11: 2 }
```

### The three movements

```
1. complement    need = 12 − 5 = 7
2. ask           7 in {3: 0, 8: 1, 11: 2} ?     →  no
3. remember      seen[5] = 3
```

### Why it is right to miss

The 7 exists. It is at index 4. **But we haven't read index 4 yet, so it isn't in the map.** And the invariant only ever promised that the map holds what is *behind* us.

Nothing is lost by this. Line 3 has just written `5 → 3` into the notebook, **and that is precisely the preparation needed for the 7 to find it in a moment.** The pair will be discovered from its other end.

```
now:    at the 5.  "is there a 7 behind me?"  no.   leave a note: 5 is at 3
next:   at the 7.  "is there a 5 behind me?"  YES.  read the note
```

### The two-pass version, for contrast

Someone meeting this for the first time often writes it in two passes: first put everything in the map, then look for complements. **It works, and it is worth seeing why one pass is nicer.**

```python
def two_sum_two_pass(nums, target):
    where = {x: i for i, x in enumerate(nums)}   # pass 1
    for i, x in enumerate(nums):                 # pass 2
        j = where.get(target - x)
        if j is not None and j != i:    # ◀── extra check
            return [i, j]
    return []
```

Since everything is in the map from the start, **the 5 would find the 7 immediately.** But look at what it needs: `j != i`, because with everything pre-loaded an element can find itself. It is still O(n), with two walks and one more way to have a bug.

| | **One pass** | **Two passes** |
|---|---|---|
| Time | O(n) | O(n) |
| Walks over the array | 1 | 2 |
| Self-pairing | **Impossible by construction** | Needs an explicit check |
| Works on a stream | **Yes** | No. It needs all the data first |

The last row is a real difference. **The one-pass version works when elements arrive one at a time**, say payments coming in live, where you want to flag the moment two of them sum to a suspicious amount.

### Duplicates and the map

While the map is nearly full, one more question that interviewers like. **What if a value appears twice?** A dict holds one value per key, so the second write replaces the first:

```
nums = [5, 5, 9],  target 14

i=0  seen = {5: 0}
i=1  need 9, miss.   seen[5] = 1     ◀── index 0 is overwritten
i=2  need 5, found.  return [1, 2]
```

Is that a bug? **For Two Sum, no**: any valid pair is acceptable, and 5 + 9 = 14 using index 1 is valid. But if the problem asked for the pair with the **earliest** first index, you'd keep the first occurrence instead:

```python
if x not in seen:
    seen[x] = i
```

And if it asked **how many** pairs there are, the value you'd want to store is a **count.** Same loop, different thing remembered:

```python
def count_pairs(nums, target):
    seen, total = {}, 0
    for x in nums:
        total += seen.get(target - x, 0)    # partners behind me
        seen[x] = seen.get(x, 0) + 1
    return total

count_pairs([5, 5, 9], 14)   # 2
```

Choosing what to store is most of the design in a hash map problem: **an index, a count, the first position, the last position or nothing at all.**

### Reading the picture

Four rows are now in the map, and **5 → 3 is highlighted as the newest.** The pointer is at index 3. Put your finger on the 7 at the end of the array, which the pointer has not reached. **Say what it will look up, and point at the row that will answer it.** That row was written during this step.

### What an interviewer will push on

*"Can you do it in one pass?"* "Yes. Check for the complement before inserting the current element. Any pair is found when its second element is read, and the ordering also rules out pairing an element with itself."

*"Now count the number of pairs instead of returning one."* "Store counts instead of indexes. At each element, add the number of times its complement has been seen, then increment the count for the element."

> **New words**
> - **One-pass algorithm:** an algorithm that reads each input element once, in order.
> - **Stream:** input that arrives over time and isn't all available at the start.

### Check yourself

**1. In `[2, 10, 6, 4]` with target 10, at which index is the pair discovered?**
At index 3. The pair is 6 and 4, and it is found when the second of them, the 4, looks up 6.

**2. You need to count pairs that sum to k. What do you store in the map?**
How many times each value has been seen so far. At each element you add the count of its complement to the total.

## 6
### "Seven. I need a five."

The last child walks up to the door. **They are 7.** They need a 5. You run your finger down the notebook, and there it is, the line you wrote a moment ago: *a 5-year-old, fourth in.*

You call into the room. Match made.

### The state before

```
nums    [  3    8   11    5    7  ]      target 12
                               ▲
                               i = 4

seen    { 3: 0,  8: 1,  11: 2,  5: 3 }
```

### The movements, with a different ending

```
1. complement    need = 12 − 7 = 5
2. ask           5 in seen ?          →  YES.  seen[5] = 3
3. return        [seen[5], i]  =  [3, 4]
```

This time there is no third movement of remembering. **The function returns from inside the loop.** Check the answer, always: `nums[3] + nums[4]` is `5 + 7`, which is 12. ✓

### The whole run

```
 i │  x │ need │ found? │ seen after
───┼────┼──────┼────────┼────────────────────────
 0 │  3 │   9  │   no   │ {3:0}
 1 │  8 │   4  │   no   │ {3:0, 8:1}
 2 │ 11 │   1  │   no   │ {3:0, 8:1, 11:2}
 3 │  5 │   7  │   no   │ {3:0, 8:1, 11:2, 5:3}
 4 │  7 │   5  │  YES   │ return [3, 4]
```

Five lookups. The nested loops would have formed all **ten** pairs before reaching this one, since it happens to be the last. At a lakh of elements the comparison is **1,00,000 lookups against 5,000,000,000 pair checks.**

### The finished code

```python
def two_sum(nums, target):
    seen = {}                          # value -> index
    for i, x in enumerate(nums):
        need = target - x
        if need in seen:
            return [seen[need], i]
        seen[x] = i
    return []
```

Seven lines. **Time O(n)**: one pass, with O(1) average work per element. **Space O(n)**: the map can hold every element.

### Now lift it off this problem

The problem was never really about addition. Strip the numbers away and the shape is:

> **Walk through the data once. At each element, ask a question about what came before. Then add this element to what came before.**

```python
seen = {}
for item in data:
    # 1. use what I know about the past
    # 2. add this item to the past
```

That template solves a remarkable number of problems. Only two things change: **what you ask, and what you store.**

| Problem | Key | Value | The question |
|---|---|---|---|
| Two Sum | Value | Index | Have I seen `target − x`? |
| Contains duplicate | Value | Nothing: a set | Have I seen `x`? |
| First repeated character | Character | Nothing | Have I seen `c`? |
| Count pairs summing to k | Value | **Count** | How many times have I seen `k − x`? |
| Duplicate within k positions | Value | **Last index** | Was `x` seen less than k steps ago? |
| Subarrays summing to k | **Running total** | Count | How often has `total − k` occurred? |

Two of them, in full, to see how little changes:

```python
def contains_duplicate(nums):
    seen = set()
    for x in nums:
        if x in seen:
            return True
        seen.add(x)
    return False

def nearby_duplicate(nums, k):
    last = {}
    for i, x in enumerate(nums):
        if x in last and i - last[x] <= k:
            return True
        last[x] = i
    return False
```

The last row of the table is the prefix sums lesson, two lessons from now. When you get there, you will recognise it as this.

### How to recognise it

Signs in a problem statement that a hash map or set is worth trying first:

- *"find two elements such that…"*
- *"has this appeared before?"*, *"duplicate"*, *"unique"*
- *"how many times"*, *"most frequent"*
- You have written a nested loop **and the inner loop is a search**

That last one is the most reliable.

### When it is the wrong tool

It is worth knowing the boundary. **A hash map answers *is this exact key present?* and nothing else quickly.**

- *"Find the closest value to x"* needs order. Sort and binary search
- *"Find all values between 10 and 20"* needs order
- *"Do it in O(1) extra space"* rules the map out. If the array is sorted, use two pointers
- *"Find the smallest so far"* needs a variable or a heap

### The whole answer, in one minute

> "The brute force checks every pair, which is O(n²). But for each element x there's only one value that completes it, target minus x, so the inner loop is really a search. I'll replace it with a hash map from value to index. I walk the array once: at each element I check whether its complement is already in the map, and if so I return both indexes, otherwise I record the element. Checking before inserting stops an element pairing with itself. That's O(n) time and O(n) space."

### Reading the picture

The last frame. **The pointer is on the 7, two cells of the array are marked found, at indexes 3 and 4, and in the map the row 5 → 3 is marked found.** Trace the connection with your finger: from the 7 to the calculation 12 − 7, from the 5 to that row in the map and from the row to index 3 in the array. That is the whole algorithm in one picture.

### What an interviewer will push on

*"Solve Two Sum."* State the brute force and its cost, spot that the inner loop is a search, replace it with a hash map, give time and space and trace it on a small input. Mention check-before-insert.

*"Now do it with O(1) extra space."* "If the array is sorted, or I may sort it and only need the values, I can use two pointers from both ends, moving the left one up when the sum is too small and the right one down when it's too big."

> **New words**
> - **Early return:** leaving a function as soon as the answer is known, without finishing the loop.

### Check yourself

**1. Trace the algorithm on `[1, 6, 4, 9]` with target 10. What is returned, and what is in the map at that moment?**
`[1, 2]`. When the 4 is read, the map is `{1: 0, 6: 1}` and its complement 6 is found at index 1.

**2. How would you adapt it to return whether any value appears twice?**
Drop the complement and the indexes: keep a set and, for each element, return True if it is already in the set, otherwise add it.

**3. Why is a hash map a poor fit for "find the value closest to 50"?**
A hash map finds exact keys. It keeps no ordering, so finding a near value would mean scanning every key. Sorted data with binary search suits that question.
