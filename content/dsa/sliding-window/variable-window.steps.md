## 1
### No repeated letters

A game show in Chennai gives contestants a strip of letter tiles, and **they must pick the longest unbroken stretch in which no letter appears twice.** The strip reads:

```
a   b   c   a   b   d   c
0   1   2   3   4   5   6
```

`abc` works. Add the next tile and you have `abca`, which has two a's. `bca` works. `cabd` works, and so does `abd`. What is the longest? Looking carefully, `cabd` (indexes 2 to 5) has four distinct letters, and nothing longer exists. **The answer is 4.**

This is *Longest Substring Without Repeating Characters*, probably the most asked sliding window problem. Unlike last lesson, **the length of the window is not given. It is the thing we are looking for.**

### The direct way

Try every start, and from each start extend until a repeat appears:

```python
def longest_naive(s):
    best = 0
    for start in range(len(s)):
        seen = set()
        for end in range(start, len(s)):
            if s[end] in seen:
                break
            seen.add(s[end])
        best = max(best, end - start + (s[end] not in seen))
    return best
```

For each start the inner loop may run to the end. That is **O(n²)**, and on a string of a lakh characters with few repeats, ten billion steps. It also throws away work: starting at index 1 re-reads letters that we just read from index 0.

### The picture to hold

Think of a caterpillar moving along the strip. **Its head moves right, eating the next tile. Its tail moves right, letting go of the oldest tile.** At every moment the stretch between tail and head is the window, and we insist that the window is *valid*: no repeated letters.

```
      tail                head
        ▼                  ▼
  a  [  b   c   a ]  b   d   c
```

Two indexes, `l` for the left edge (the tail) and `r` for the right edge (the head). **Both only ever move right.** That one fact is why this is fast.

### The two moves

Each step has two parts:

1. **Expand.** Move `r` one place to the right, taking the new tile into the window
2. **Shrink, if needed.** If the new tile made the window invalid, move `l` to the right until the window is valid again

```
expand:  window grows, might break the rule
shrink:  window gets smaller until the rule holds again
```

After both, the window is valid, and its length `r − l + 1` is a candidate for the best.

### Why it is correct to shrink only from the left

A good question to ask, because it is what the technique relies on. **Once the head has taken a repeated letter, the only way to fix the window is to let go of the earlier copy**, and the tail is the only place letters can be let go of. Letting go of an element in the middle would break the window into two pieces. So we shrink from the left, and the window stays a contiguous stretch.

And it is correct to **keep the head moving**, never going back, because of this argument: when the window `[l, r]` becomes invalid, any window that starts at or before `l` and ends at `r` or later contains the same repeat, so it is invalid too. **The old tail positions can never be useful again**, and we can leave them behind.

### What to remember about the window

To know that the new tile `s[r]` is a repeat, we need to know which letters are inside the window. This lesson's picture shows a map titled *char → last index*: for each letter, **the most recent index at which we saw it.**

```python
last = {}      # letter -> most recent index
```

With that map, the repeat test is a lookup. If `s[r]` is in the map **and its last index is inside the window** (at least `l`), then it is a repeat, and the window must start just after that earlier copy:

```
l = last[s[r]] + 1
```

That is a jump and not a slow shrink: instead of moving `l` one place at a time, we go straight past the old copy.

### The code

```python
def longest_unique(s):
    last = {}
    l = best = 0
    for r, ch in enumerate(s):
        if ch in last and last[ch] >= l:
            l = last[ch] + 1       # jump past the earlier copy
        last[ch] = r
        best = max(best, r - l + 1)
    return best

longest_unique("abcabdc")   # 4
```

The condition `last[ch] >= l` is easy to leave out and subtle, and step 5 comes back to it with an example where leaving it out gives a wrong answer.

### Complexity

```
r moves from 0 to n − 1          n steps
l only ever moves right          at most n steps in total
each step: one dict lookup       O(1) average

time    O(n)
space   O(min(n, alphabet size))     the map
```

Two indexes, but **each moves forward only**, so the total movement is at most 2n. It is the same argument as in the two-pointers lesson, and it is the reason a loop that looks nested is still linear.

### Reading the picture

The strip of seven letters `a b c a b d c`, **with no window drawn yet, and below it an empty map titled *char → last index*.** Before the next step, predict the first three moves: the window will grow with nothing to shrink. At which tile does the first repeat arrive, and which index will `l` jump to?

### What an interviewer will push on

*"Find the longest substring without repeated characters."* "A variable window: move r right, and if s[r] has already appeared inside the window, move l to just after that earlier occurrence. I keep a map from character to last index, and the answer is the largest r − l + 1. Both pointers only move forward, so O(n) time."

> **New words**
> - **Variable-size window:** a window that grows and shrinks, with its length as the answer.
> - **Valid window:** one that satisfies the problem's condition, here "no repeated letters".
> - **Substring:** a contiguous part of a string.

### Check yourself

**1. In the string `pwwkew`, what is the longest substring without repeats?**
3, such as `wke`.

**2. Why can the left edge never move back to the left?**
Any window starting before the current left edge and reaching the current right edge would contain the same repeat, so it is invalid and never worth considering.

## 2
### The first tile

The head eats the first tile. **`a`.** The window is just that one tile.

### The state before

```
a   b   c   a   b   d   c
(no window yet)

l = 0     best = 0     last = { }
```

### Expand

`r = 0`, the letter is `a`.

```
is 'a' in last?   no.     no repeat
last['a'] = 0
window = [0, 0]           length r − l + 1 = 1
best = 1
```

```
[ a ]  b   c   a   b   d   c
  l,r
```

### What the window length is

The formula `r − l + 1` deserves a sentence. **The window `[l, r]` includes both ends**, so it has `r − l + 1` elements. A one-element window has `l = r` and length 1, not 0. Forgetting the `+ 1` makes every answer one too small.

```
[2, 5]   →   5 − 2 + 1 = 4 elements:  2, 3, 4, 5
```

### Why the map stores the last index and not a count

There are two common ways to track the window's contents, and it helps to see the difference now.

**A set of letters currently inside.** To shrink, you remove letters from the left one by one until the repeat is gone:

```python
def longest_set(s):
    seen, l, best = set(), 0, 0
    for r, ch in enumerate(s):
        while ch in seen:
            seen.remove(s[l])
            l += 1
        seen.add(ch)
        best = max(best, r - l + 1)
    return best
```

**A map of last index.** To shrink, you jump `l` directly.

| | **Set + shrink loop** | **Map of last index + jump** |
|---|---|---|
| Moves `l` | One step at a time | Directly to the right place |
| Needs a `while` | Yes | No |
| Extra check | None | `last[ch] >= l` |
| Time | O(n) | O(n) |
| Easier to get right | **Yes** | Slightly trickier |

Both are O(n). If you are nervous in an interview, the set version is the safer one to write, because its invariant is simpler: the set holds exactly the letters in the window. This lesson follows the map version because it is shorter and shows a useful idea, jumping.

### The invariant

Whichever you write, the loop is correct because of one sentence that is true after every iteration:

> **`s[l..r]` has no repeated letter, and `best` is the length of the longest such window seen so far.**

Check it now: `s[0..0]` is just `a`, no repeats. ✓ `best` is 1, and no longer window has been seen. ✓

### The trace table

```
 r │ ch │ repeat? │  l │ window │ len │ best │ last after
───┼────┼─────────┼────┼────────┼─────┼──────┼───────────
 0 │ a  │   no    │  0 │  [0,0] │  1  │  1   │ a:0
```

### What the first step teaches

A window algorithm always starts with a small window and grows. **The initial state is nothing: `l = 0`, `best = 0` and an empty map.** If the string is empty, the loop never runs and `best` is 0, which is correct. Testing the empty string first is a cheap way to check the setup.

### Reading the picture

One cell, the `a` at index 0, is highlighted and marked found: **the window is `[0, 0]`.** In the map, `a → 0` is the only entry. Both `l` and `r` are at 0, shown under the same cell. Next the head moves right, twice, taking `b` and `c`. Predict the map after both and the best length.

### What an interviewer will push on

*"Do it with a set instead of a map."* "Then when the new character is already in the set, I remove characters from the left, one at a time, until it isn't. The set always holds exactly the letters in the window. It's the same O(n), because each character is added once and removed at most once."

> **New words**
> - **Inclusive range:** a range that includes both its endpoints, so `[l, r]` holds `r − l + 1` elements.

### Check yourself

**1. A window is `[3, 7]`. How many elements does it have?**
5, which is 7 − 3 + 1.

**2. Which of the two approaches, the set or the map of last index, is simpler to reason about, and which jumps `l` directly?**
The set approach is simpler, since it holds exactly the window's letters. The map of last index jumps `l` directly.

## 3
### Still unique

The head eats **`b`.**

### The state

```
l = 0     best = 1     last = { a: 0 }
r = 1,  ch = 'b'
```

```
is 'b' in last?  no
last['b'] = 1
window = [0, 1]      length 2
best = 2
```

```
[ a   b ]  c   a   b   d   c
  l   r
```

### Nothing is checked twice

Notice that **we did not re-read `a`.** The map already knew it was there. That is what the map is for: it lets each new letter be checked in O(1), without scanning the window.

The cost of a scanning check, for comparison:

```python
if ch in s[l:r]:       # scans the window every time
```

That makes each step O(window length), and the whole algorithm O(n · window), up to O(n²) again. **The map is what keeps it linear.**

### The trace

```
 r │ ch │ repeat? │  l │ window │ len │ best │ last after
───┼────┼─────────┼────┼────────┼─────┼──────┼────────────
 0 │ a  │   no    │  0 │  [0,0] │  1  │  1   │ a:0
 1 │ b  │   no    │  0 │  [0,1] │  2  │  2   │ a:0 b:1
```

### Where the window can't go

It's worth asking what the **maximum possible** answer is. A string drawn from the 26 lowercase letters can't have a window of unique letters longer than 26, because a 27th letter must repeat one. So for lowercase input:

- The map never holds more than 26 entries: **space is O(1)**
- The answer is at most 26, whatever n is

If the alphabet is all of Unicode, the bound is bigger. Saying *"space is O(min(n, alphabet size))"* is the precise form, and interviewers like it.

### A cheap early exit

This observation also gives a small optimisation. **If the window reaches the size of the alphabet, no longer window is possible**, so you can stop. It saves nothing in the worst case and is not needed. Leave it out unless asked, but know why it is true.

### Arrays and strings alike

Everything in this lesson works on any sequence, not only strings. The picture shows letters, but the same code would handle a list of user ids, product codes or the sequence of pages a visitor opened:

```python
def longest_unique(seq):
    last = {}
    l = best = 0
    for r, x in enumerate(seq):
        if x in last and last[x] >= l:
            l = last[x] + 1
        last[x] = r
        best = max(best, r - l + 1)
    return best

longest_unique([3, 1, 4, 1, 5, 9, 2, 6])   # 6: 4, 1, 5, 9, 2, 6
```

*"Longest run of distinct pages in a session"* is a real analytics question.

### Reading the picture

The window now covers indexes 0 and 1, **and the right cell, `b`, is marked found.** The map has two rows. The next tile is `c`. State what the picture will show after it: window length, best and the new map row.

### What an interviewer will push on

*"Why is the map lookup important to the complexity?"* "It lets me tell in O(1) whether the new element is already in the window. Scanning the window to check would make each step O(window size) and the whole algorithm quadratic."

> **New words**
> - **Alphabet size:** the number of distinct symbols that can appear in the input.

### Check yourself

**1. What is the largest possible answer for a string made only of lowercase English letters?**
26.

**2. What is the space complexity of the map approach on lowercase input, and why?**
O(1), since the map never holds more than 26 entries.

## 4
### Three in a row

The head eats **`c`.** Still no repeats. This step is short, and it is the last easy one before the first collision.

### The state and the move

```
l = 0     best = 2     last = { a: 0, b: 1 }
r = 2,  ch = 'c'

is 'c' in last?  no
last['c'] = 2
window = [0, 2]      length 3
best = 3
```

```
[ a   b   c ]  a   b   d   c
  l       r
```

### The trace

```
 r │ ch │ repeat? │  l │ window │ len │ best │ last after
───┼────┼─────────┼────┼────────┼─────┼──────┼──────────────────
 0 │ a  │   no    │  0 │  [0,0] │  1  │  1   │ a:0
 1 │ b  │   no    │  0 │  [0,1] │  2  │  2   │ a:0 b:1
 2 │ c  │   no    │  0 │  [0,2] │  3  │  3   │ a:0 b:1 c:2
```

### Look ahead

The next tile is `a`, and **`a` is already in the window**, at index 0. Before running the step, it is a good exercise to ask what ought to happen:

- The window `abca` has two a's, so it is invalid
- To fix it, the left edge has to move past the first `a`, to index 1
- The new window is `bca`, valid, length 3

So the window **slides without growing.** The best doesn't change.

### The shape of the answer

Let's look at the whole string and write down the longest valid window ending at each position. This is the quantity the algorithm is computing, one number per step:

```
index          0   1   2   3   4   5   6
letter         a   b   c   a   b   d   c
longest ending 1   2   3   3   3   4   4
```

The best is the maximum of that row. It rises, plateaus and rises again. **Each plateau is a period when a repeat arrived at the moment the window was a fixed length**, and the tail moved to make room.

### Why "ending at r" is the right question

A useful reframing. The string has about n²/2 substrings. Instead of examining all of them, the algorithm asks, for each `r`: **what is the longest valid substring that ends at `r`?** There are only n such questions, and each is answered using the answer to the previous one: it is the previous window, possibly with its left edge moved forward.

This is the same thought as *"count subarrays ending at i"* from the prefix sums lesson, and you will see it again in dynamic programming. A problem about all substrings often becomes easy once you ask about those that end here.

### The picture of the algorithm

```
          l                         r
valid:    [ a   b   c ]
                        ┌──────────────┐
new tile: a ─── in window? yes, at 0 ───┘
                       → l jumps to 1
```

### Reading the picture

Three cells highlighted from index 0 to 2, **and the last one marked found.** The map now has three rows, `a`, `b`, `c`. The window is as long as it can possibly get while holding only these three letters. Write the next trace row before you read the next step: what is `r`, is it a repeat, what does `l` become and what is `best`?

### What an interviewer will push on

*"How does this reduce n² substrings to n steps?"* "For each right end I only need the longest valid window ending there. That is the previous window with its left edge moved forward if the new character repeats. So there are n questions, each answered in O(1) amortised."

> **New words**
> - **Amortised:** averaged over a whole run, when a step can occasionally cost more than the average.

### Check yourself

**1. In `abca`, which window do you get after processing the second `a`?**
`bca`, with the left edge moved to index 1.

**2. What does the "longest ending at each index" row for `aaa` look like?**
`1 1 1`. Every character repeats the one before it, so the window is always one long.

## 5
### The first repeat

The head eats **`a`**, and this time the letter is already inside the window, at index 0.

### The state

```
l = 0     best = 3     last = { a: 0, b: 1, c: 2 }
r = 3,  ch = 'a'
```

### The check

```
ch in last?          yes:  last['a'] = 0
last['a'] >= l ?     0 >= 0    yes  →  the earlier 'a' is INSIDE the window
```

Both parts of the condition hold, so the window is invalid. **Move the left edge to just past the earlier copy:**

```
l = last['a'] + 1 = 1
```

Then record the new position and measure:

```
last['a'] = 3
window = [1, 3]      length 3 − 1 + 1 = 3
best = max(3, 3) = 3
```

```
a  [ b   c   a ]  b   d   c
     l       r
```

The window is `bca`, three distinct letters.

### The condition people leave out

Now the promised example. **Why is `last[ch] >= l` there?** It looks redundant. Without it, `l = last[ch] + 1` would run whenever the letter has been seen before. Take the string **`abba`**:

```
r = 0  'a'  last = {a:0}                 l = 0   window 0..0   best 1
r = 1  'b'  last = {a:0, b:1}            l = 0   window 0..1   best 2
r = 2  'b'  repeat inside window         l = 2   window 2..2   best 2
r = 3  'a'  'a' was seen, at index 0

   WITHOUT the check:  l = last['a'] + 1 = 1   ✗ moves l BACKWARDS
                       window 1..3 = "bba", which has two b's
                       length 3, best = 3  WRONG

   WITH the check:     last['a'] = 0 >= l = 2 ?  no. the old 'a' is
                       outside the window.  leave l alone
                       window 2..3 = "ba", length 2.  best stays 2   ✓
```

The old `a` is in the map, but **it was left behind** when `l` jumped past it. The map remembers every letter ever seen. Only the ones at index `l` or later are still in the window. The `>= l` test asks exactly that. The correct answer for `abba` is 2, and the unguarded code says 3.

`abba` is the test to remember for this lesson.

### The simpler alternative

Another way to keep it simple is to make sure `l` can never go backwards:

```python
l = max(l, last[ch] + 1)
```

It does the same thing as the `if` and is harder to get wrong, since there is no condition to forget. **Many people prefer this form for that reason.**

```python
def longest_unique(s):
    last = {}
    l = best = 0
    for r, ch in enumerate(s):
        l = max(l, last.get(ch, -1) + 1)
        last[ch] = r
        best = max(best, r - l + 1)
    return best
```

`last.get(ch, -1) + 1` gives 0 for a letter never seen, so `l` doesn't move. For a letter seen long ago it gives a number less than `l`, and `max` ignores it.

### The trace

```
 r │ ch │ repeat in window? │  l │ window │ len │ best │ last after
───┼────┼───────────────────┼────┼────────┼─────┼──────┼──────────────────
 2 │ c  │        no         │  0 │  [0,2] │  3  │  3   │ a:0 b:1 c:2
 3 │ a  │   yes, at 0       │  1 │  [1,3] │  3  │  3   │ a:3 b:1 c:2
```

### What the algorithm did and did not do

It did **not** shrink the window one letter at a time, and it did **not** re-scan anything. One comparison, one assignment. The window kept its size and slid right by one place. **The best didn't change**, and that is fine: the best is a maximum over all moments, and a plateau is a normal part of that.

### Reading the picture

The window is now `[1, 3]`. **The new `a` at index 3 is marked bad: it is the element that caused the shrink.** The map shows `a → 3`, with the old index 0 overwritten and `b → 1`, `c → 2` unchanged. The old `a` at index 0 has been left outside. Explain why the map's `b → 1` entry still being there is correct.

### What an interviewer will push on

*"Why do you need `last[ch] >= l`?"* "The map keeps every character ever seen, including ones that are no longer inside the window. In `abba`, when the final a arrives the map says index 0, but l is already 2. Without the check I'd move l backwards. `l = max(l, last[ch] + 1)` is the same logic without a branch."

> **New words**
> - **Stale entry:** a map entry that refers to a position no longer inside the window.

### Check yourself

**1. What does the unguarded version return for `abba`?**
3, which is wrong. The correct answer is 2.

**2. What does `last.get(ch, -1) + 1` evaluate to for a character never seen before?**
0, so `max(l, 0)` leaves `l` unchanged.

## 6
### Another one

The head eats **`b`**, and `b` is already in the map at index 1.

### The state

```
l = 1     best = 3     last = { a: 3, b: 1, c: 2 }
r = 4,  ch = 'b'
```

### The move

```
ch in last, last['b'] = 1.     1 >= l (1) ?   yes. inside the window

l = 1 + 1 = 2
last['b'] = 4
window = [2, 4]      length 3
best = 3
```

```
a   b  [ c   a   b ]  d   c
         l       r
```

`cab`. Three distinct letters again.

### The trace

```
 r │ ch │ repeat in window? │  l │ window │ len │ best │ last after
───┼────┼───────────────────┼────┼────────┼─────┼──────┼──────────────────
 3 │ a  │   yes, at 0       │  1 │  [1,3] │  3  │  3   │ a:3 b:1 c:2
 4 │ b  │   yes, at 1       │  2 │  [2,4] │  3  │  3   │ a:3 b:4 c:2
```

### A rhythm

By now you can see a rhythm: **expand, collide, jump, repeat.** The window is the same length for three steps running, and keeps shuffling to the right. It isn't getting better yet, because the repeats are arriving every third letter. The next letter, `d`, is new, and the window will grow.

### Two different complexity arguments

This is a good place to say why the algorithm is O(n) in two different ways, since an interviewer may want either.

**By counting pointer moves.** `r` moves n times. `l` only moves right, so it moves at most n times in total. Anything that is bounded by "total distance each pointer can travel" is O(n).

**By counting work per element.** Each element enters the window once, when `r` reaches it. Each element leaves the window at most once, when `l` passes it. So each is handled at most twice.

```
r moves:   |→→→→→→→→→→→→→→→→→→→→→→|   n
l moves:   |→→→→→→→→→→→→→→|           ≤ n
                                      ≤ 2n
```

Both say the same thing. The second is the one to reach for when the window loop is written with an inner `while` that shrinks.

### Why it is not O(n²) when the code has a loop in a loop

Here is the set version again, which has a `while` inside a `for`:

```python
for r, ch in enumerate(s):
    while ch in seen:
        seen.remove(s[l])
        l += 1
```

A reader sees nested loops and says O(n²). **The inner loop doesn't restart from zero each time.** It moves `l`, which is shared and never goes back. The total number of times that `while` body can execute over the entire run is at most n, because `l` can't exceed n. This is the single most important argument in the whole sliding window family, so be ready to give it in one sentence:

> "The inner loop advances the left pointer, which only moves forward, so across the whole run it executes at most n times."

### Test inputs that matter

```python
assert longest_unique("") == 0
assert longest_unique("a") == 1
assert longest_unique("aaaa") == 1        # all repeats
assert longest_unique("abcdef") == 6      # no repeats, whole string
assert longest_unique("abba") == 2        # the stale entry bug
assert longest_unique("pwwkew") == 3
assert longest_unique("tmmzuxt") == 5     # another stale-entry case
```

`tmmzuxt` is a good one: the final `t` appeared at index 0, long before the window's left edge at index 2. Without the guard the answer would be wrong again.

### Reading the picture

The window is `[2, 4]`, **with the right cell marked bad: the `b` at index 4 collided with the one at index 1.** The map now reads `a → 3`, `b → 4`, `c → 2`. Look at how those three indexes relate to the window: all three are inside `[2, 4]`, which is exactly what we want, and the map has no stale entries right now. The next letter `d` is not in the map. Predict what the window does.

### What an interviewer will push on

*"There's a while loop inside a for loop. Why isn't this quadratic?"* "The left pointer never moves backwards, so across the whole run the inner loop body executes at most n times in total. Each element enters the window once and leaves at most once, so it's O(n)."

> **New words**
> - **Shared pointer:** an index advanced by more than one part of the loop, whose total movement is bounded.

### Check yourself

**1. What is the answer for `tmmzuxt`?**
5, from the window `mzuxt`.

**2. Why is a loop that advances `l` inside the `for r` loop still linear overall?**
`l` only increases and never exceeds n, so the total number of times it can advance across the whole run is at most n.

## 7
### A new letter, and a new best

The head eats **`d`.** Nothing in the map. The window grows for the first time since step 4.

### The state

```
l = 2     best = 3     last = { a: 3, b: 4, c: 2 }
r = 5,  ch = 'd'
```

### The move

```
'd' in last?  no
last['d'] = 5
window = [2, 5]      length 5 − 2 + 1 = 4
best = max(3, 4) = 4
```

```
a   b  [ c   a   b   d ]  c
         l           r
```

`cabd`. Four distinct letters. **A new best, and the answer for the whole string so far.**

### The trace

```
 r │ ch │ repeat in window? │  l │ window │ len │ best │ last after
───┼────┼───────────────────┼────┼────────┼─────┼──────┼───────────────────
 4 │ b  │   yes, at 1       │  2 │  [2,4] │  3  │  3   │ a:3 b:4 c:2
 5 │ d  │        no         │  2 │  [2,5] │  4  │  4   │ a:3 b:4 c:2 d:5
```

### Why the answer was in the middle

Notice where the best window sits: indexes 2 to 5, **neither at the start nor at the end of the string.** That's a reminder that the algorithm has to compare lengths at every step, since the best could be anywhere. A common slip is to return `r − l + 1` at the end of the loop, which would give the final window's length and not the best.

```python
return r - l + 1      # ✗  the LAST window
return best           # ✓  the largest seen
```

On this string the last window is also length 4, which hides the bug. **`abcdeaa` exposes it:** the best is 5, and the last window is `a`, length 1.

### The same pattern for other conditions

Now that the machinery is clear, here is how the loop adapts. The structure never changes:

```python
l = 0
for r in range(len(a)):
    # 1. add a[r] to the window's summary
    # 2. while the window is invalid: remove a[l], l += 1
    # 3. now valid: update the answer using r - l + 1
```

Only the summary and the meaning of "invalid" are different:

| Problem | Summary | Invalid when |
|---|---|---|
| Longest without repeats | Letters in the window | A letter appears twice |
| Longest with at most k distinct | Count per letter | More than k different letters |
| Longest subarray of 1s after flipping at most k zeros | Count of zeros | Zeros > k |
| Shortest subarray with sum ≥ s (positives) | Running sum | **Sum is ≥ s** (shrink while still valid) |
| Longest repeating character replacement | Count of letters, most common | Window length − most common > k |

The fourth is a useful contrast. For **longest**, you shrink while the window is invalid. For **shortest**, you shrink while the window is **still valid**, to squeeze it as small as possible, and record the answer before each shrink.

### A worked example: at most two kinds of fruit

A fruit seller at Koyambedu has a row of baskets, each holding one kind of fruit, and **a cart that can carry only two kinds.** What is the longest run of consecutive baskets that fits?

```
fruits  [1, 2, 1, 2, 3, 2, 2]     → 5   (2, 1, 2 ... wait, 1,2,1,2 is 4; 2,3,2,2 is 4)
```

Let's do it correctly:

```python
def total_fruit(f):
    count = {}
    l = best = 0
    for r, x in enumerate(f):
        count[x] = count.get(x, 0) + 1
        while len(count) > 2:            # invalid: three kinds
            count[f[l]] -= 1
            if count[f[l]] == 0:
                del count[f[l]]
            l += 1
        best = max(best, r - l + 1)
    return best

total_fruit([1, 2, 1, 2, 3, 2, 2])   # 4
```

The longest valid run is `2, 3, 2, 2` or `1, 2, 1, 2`, both of length 4. The important line is the `del`: **a count of zero must remove the key**, or `len(count)` still counts a kind that has left the window. This is the next lesson's territory, where windows keep counts.

### Reading the picture

The window has grown to `[2, 5]`, **and its right edge, `d`, is marked found.** The map has four rows, all of them inside the window. The string has one letter left, `c`, at index 6. Predict the last move: is `c` in the map, and where, and is that earlier copy inside the window?

### What an interviewer will push on

*"Longest subarray with at most k distinct values."* "Same window, but the summary is a count map. After adding a[r], while the number of distinct keys exceeds k I decrement the count of a[l], delete the key when it hits zero and advance l. The answer is the largest r − l + 1. O(n) time."

> **New words**
> - **Summary map:** a dictionary kept alongside the window, recording what it currently contains.

### Check yourself

**1. What does `abcdeaa` return, and what would "return the final window length" give?**
5. The final window is `a` alone, so it would give 1.

**2. For "shortest subarray with sum at least s", when do you shrink?**
While the window is still valid, that is, while its sum is at least s, recording the length before each shrink.

## 8
### The last tile

The head reaches **`c`**, at index 6. The last move of the run.

### The state

```
l = 2     best = 4     last = { a: 3, b: 4, c: 2, d: 5 }
r = 6,  ch = 'c'
```

### The move

```
'c' in last, at 2.      2 >= l (2) ?   yes. inside

l = 2 + 1 = 3
last['c'] = 6
window = [3, 6]      length 6 − 3 + 1 = 4
best = max(4, 4) = 4
```

```
a   b   c  [ a   b   d   c ]
              l           r
```

The window `abdc` is four distinct letters, the same length as the best. **The answer is 4.**

### The whole run

```
 r │ ch │ repeat in window? │  l │ window │ len │ best
───┼────┼───────────────────┼────┼────────┼─────┼──────
 0 │ a  │        no         │  0 │  [0,0] │  1  │  1
 1 │ b  │        no         │  0 │  [0,1] │  2  │  2
 2 │ c  │        no         │  0 │  [0,2] │  3  │  3
 3 │ a  │   yes, at 0       │  1 │  [1,3] │  3  │  3
 4 │ b  │   yes, at 1       │  2 │  [2,4] │  3  │  3
 5 │ d  │        no         │  2 │  [2,5] │  4  │  4
 6 │ c  │   yes, at 2       │  3 │  [3,6] │  4  │  4
```

Seven steps for seven letters. **Each letter was looked at once.**

### The cost, by comparison

```
n = 10,00,000 characters, mostly unique letters

direct way   about n × (window length) ≈ up to 5 × 10¹¹ operations
sliding      about 2,000,000 operations
```

### The finished code

```python
def longest_unique(s):
    last = {}
    l = best = 0
    for r, ch in enumerate(s):
        l = max(l, last.get(ch, -1) + 1)
        last[ch] = r
        best = max(best, r - l + 1)
    return best
```

Five lines of loop. Each has a sentence you can say:

- `l = max(l, last.get(ch, -1) + 1)`: *move the left edge past any earlier copy that is still inside*
- `last[ch] = r`: *remember where this letter is now*
- `best = max(best, r - l + 1)`: *the window is valid, so measure it*

### Recognising it

When reading a problem, these phrases point to a variable window:

- **"Longest" or "shortest"** substring or subarray **with a condition**
- A condition that can be **checked incrementally**: distinct count, sum, a count of something
- Elements that **can only be added or removed at the ends**
- Positive values, when the condition is about a sum, so that growing the window always raises the sum

That last point is a real restriction, and it is why prefix sums handled the negative-numbers case in the previous module. **Shrinking the window only makes sense if shrinking moves the summary the right way.** With negatives in a sum problem, it doesn't.

### The module on one page

Compare the two kinds of window you now know:

| | **Fixed** | **Variable** |
|---|---|---|
| Size | Given as k | **The answer** |
| Left edge | `r − k`, always | **Moves when the window breaks** |
| Loop shape | One loop | `for r`, with `while` or a jump for `l` |
| Typical question | "Best of every k in a row" | "Longest or shortest that satisfies…" |
| Complexity | O(n) | **O(n)** |

### The whole answer, in one minute

> "I keep a window `[l, r]` that always has no repeated characters. I move r right one character at a time. If the new character already appears inside the window, I move l to just past its earlier occurrence. For that I keep a map from character to last index, and use `l = max(l, last + 1)` so l never moves backwards on stale entries. After each step the window is valid, so I update the best length. Both pointers only move forward, so it's O(n) time, and the map is bounded by the alphabet size."

### Reading the picture

The final frame. **The window is `[3, 6]` and the last `c` is marked bad: it caused the final shift.** The map holds `a → 3`, `b → 4`, `c → 6`, `d → 5`, all inside the window. Check the arithmetic on the picture: right edge 6, left edge 3, length 4. Then find the other window of length 4 in the string, the one that gave the best earlier, and mark it with your finger.

### What an interviewer will push on

*"Walk through it on `abcabdc`."* Use the trace table above: r, the character, whether it repeats inside the window, l, the window and the best. Then give the complexity and mention `abba` as the test for stale map entries.

> **New words**
> - **Condition (of a window):** the property the window must have to count as valid.

### Check yourself

**1. What does the algorithm return for `dvdf`?**
3, from the window `vdf`.

**2. When does a sliding window not work for a sum condition?**
When the values can be negative: extending the window can lower the sum, so shrinking no longer moves the sum in a predictable direction. Prefix sums with a hash map handle that case.

**3. What is the difference in when you shrink between "longest" and "shortest" window problems?**
For longest, shrink while the window is invalid. For shortest, shrink while the window is still valid, recording the length each time.
