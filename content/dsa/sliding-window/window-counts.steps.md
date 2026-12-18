## 1
### The smallest piece that has everything

A chocolatier in Bengaluru is packing a gift tray, and the customer has a strange requirement. The tray is a long row of chocolates, each marked with a letter for its flavour:

```
A  D  O  B  E  C  O  D  E  B  A  N  C
0  1  2  3  4  5  6  7  8  9  10 11 12
```

The customer wants **the shortest unbroken stretch that contains at least one of each of the flavours A, B and C.** They'll buy a short piece, because they'll pay by the chocolate.

Scanning by eye: `ADOBEC` (indexes 0 to 5) has A, B and C, with six chocolates. Further along, `CODEBA` has all three with six. And at the very end, **`BANC`** (indexes 9 to 12) has B, A, N, C: all three flavours in four chocolates. **The shortest is `BANC`.**

This is *Minimum Window Substring*, one of the hardest sliding window problems asked in interviews, and one of the most rewarding to understand. The extra difficulty is that **the condition isn't about one letter. It is about a collection of requirements that must all be satisfied together.**

### What changed from last lesson

The previous lesson found the *longest* window with a property (no repeats). Two things are new:

1. We want the **shortest** window that is valid. So we shrink while the window is **still valid**, not while it is broken
2. "Valid" means **the window contains everything we need**, with the right counts. Checking that naively means counting the window every time, which is the cost we have to avoid

### The direct way

Try every start and every end, and test each window for containing A, B and C:

```python
def min_window_naive(s, need):
    best = None
    for l in range(len(s)):
        for r in range(l, len(s)):
            w = s[l:r + 1]
            if all(w.count(ch) >= need[ch] for ch in need):
                if best is None or len(w) < len(best):
                    best = w
    return best
```

There are n²/2 windows, and each check costs O(n) more. That is **O(n³)**, and it would not finish on a long string.

### The shape of the solution

It is the same caterpillar as before, with two phases that alternate:

```
EXPAND   move r right until the window has everything     (it becomes valid)
SHRINK   move l right while it STILL has everything       (squeeze it)
         record the shortest before it breaks
```

```
A D O B E C O D E B A N C
[ ← expand ───────→ ]            valid at r = 5: ADOBEC
  [ ← shrink → ]                 drop A: invalid. so ADOBEC was the best here
        [ ← expand ───→ ]        valid again
```

When the window stops being valid, we go back to expanding. **`r` and `l` only move right**, so it's O(n) again.

### Keeping track without recounting

The cost-saving idea is the title of the step: **keep how many of each letter are still needed, plus a single `missing` counter, so that validity is O(1) to check.**

Start with a **need** map, the demand for each flavour, which here is one each:

```
still needed:   A: 1   B: 1   C: 1          missing = 3
```

`missing` is the **total number of requirements not yet met.** It starts at 3 and the window is valid exactly when `missing == 0`. Checking that is one comparison, however many different letters are required.

### How the counters move

When a letter enters the window:

- If the window still **needs** that letter (its still-needed count is above 0), one requirement is satisfied: **`missing` goes down by 1**
- In either case, decrease the letter's still-needed count by 1. It can go negative, and a negative means *a surplus*: the window has more of it than required

When a letter leaves, the reverse:

- Increase its still-needed count by 1
- If it is now above 0, a requirement has just been broken: **`missing` goes up by 1**

The surplus idea is the heart of it. A window with two A's when one is needed has `A: -1`. Removing one A leaves `A: 0`, **still valid**, which is why it's correct to keep shrinking.

### The code

```python
from collections import Counter

def min_window(s, t):
    need = Counter(t)               # still needed, per letter
    missing = len(t)                # total requirements unmet
    best_l, best_len = 0, float("inf")
    l = 0
    for r, ch in enumerate(s):
        if need[ch] > 0:
            missing -= 1            # a real requirement satisfied
        need[ch] -= 1               # may go negative: a surplus
        if missing == 0:            # window is valid
            while need[s[l]] < 0:   # shrink surplus letters off the left
                need[s[l]] += 1
                l += 1
            if r - l + 1 < best_len:
                best_l, best_len = l, r - l + 1
            need[s[l]] += 1         # drop one needed letter to break it
            missing += 1
            l += 1
    return "" if best_len == float("inf") else s[best_l:best_l + best_len]

min_window("ADOBECODEBANC", "ABC")    # 'BANC'
```

That is a lot of code. Don't try to absorb it now: the next six steps run it and every line will connect to a moment.

### Why a Counter and a missing count?

Compare it with the obvious alternative, which is to keep a count of what the window holds and compare to the requirements at every step:

```python
if all(window[c] >= need[c] for c in need):    # O(number of distinct letters)
```

For three letters that is no problem. For a requirement string with a thousand distinct values it multiplies the work by a thousand. **The single `missing` integer replaces that loop with one comparison**, by updating it only at the moment a requirement flips between met and unmet.

### Reading the picture

Thirteen letters, `A D O B E C O D E B A N C`, **and a map titled *still needed*: A 1, B 1, C 1.** No window has been placed yet. Before the next step: which three tiles will the first window need to reach, and at which index will the window first be valid? Work it out by eye, and then check it against the algorithm.

### What an interviewer will push on

*"Find the smallest window in s that contains all the characters of t."* "A variable window. I keep a need-counter for t and a single `missing` count of unmet requirements. I expand r, decrementing the need and `missing` when a still-needed letter enters. When `missing` is zero the window is valid, so I shrink from the left while it stays valid, recording the best, and then break it to continue. Both pointers only move right, so it's O(n + m)."

> **New words**
> - **Requirement counter:** a map of how many of each element the window still needs.
> - **Surplus:** having more of an element in the window than is required, shown as a negative count.
> - **`missing`:** a single integer counting unmet requirements, so validity is an O(1) test.

### Check yourself

**1. If `t` is `AABC`, what are the initial `need` and `missing`?**
`need` is A: 2, B: 1, C: 1, and `missing` is 4.

**2. A letter enters the window and `need[letter]` is already 0 or negative. Does `missing` change?**
No. The window already had enough of that letter, so the new one is surplus and `need[letter]` goes (further) negative.

## 2
### The first A

The head moves onto the first chocolate. **`A`.** One of the three requirements is met.

### The state before

```
need = { A: 1, B: 1, C: 1 }     missing = 3
l = 0
r = 0,  ch = 'A'
```

### The move

```
need['A'] = 1 > 0 ?   yes.  a real requirement is satisfied
    missing = 3 − 1 = 2
need['A'] = 1 − 1 = 0
```

```
[ A ]  D  O  B  E  C  O  D  E  B  A  N  C
  l,r

need = { A: 0, B: 1, C: 1 }     missing = 2
```

`missing` is 2, not 0, so the window is not valid and we keep expanding. **Two letters are still missing.**

### What the numbers mean

Read the `need` map as a shopping list with ticks. A zero means *satisfied*. A positive number means *still to buy*. After this step the list says: A done, B still wanted once and C still wanted once. And `missing` is the number of things still to buy: 2.

### The next three tiles

The window will now take `D`, `O`, then `B`. Walk those quickly, because they show the other branch of the code:

```
r = 1  'D'   need['D'] = 0 (not in t).   not > 0, so missing unchanged
             need['D'] = -1
r = 2  'O'   same. need['O'] = -1
r = 3  'B'   need['B'] = 1 > 0.  missing = 1.  need['B'] = 0
```

Look at the first two. **Letters that aren't in `t` get negative counts**, in a Counter that returns 0 for missing keys. They are surplus from the start, because we never needed them. And since they're never > 0, they never touch `missing`.

```
need = { A: 0, B: 0, C: 1, D: -1, O: -1 }     missing = 1
```

Those negative entries for `D` and `O` are harmless and sometimes confusing the first time. Read them as *the window has one more of this than it needs.*

### Why a Counter, not a plain dict

A subtle point on the code. **`need[ch]` is read for letters that aren't in `t` at all**, like `D`. A plain dict would raise `KeyError`. A `Counter` returns 0 for a missing key, which is the right answer to *how many do I still need?*, and it then lets us store the negative value.

```python
need = {"A": 1, "B": 1, "C": 1}
need["D"]            # KeyError

need = Counter("ABC")
need["D"]            # 0
```

### Duplicates in `t`

A case the algorithm handles with no extra work, and interviewers like it. **What if `t` is `AAB`?**

```
need = { A: 2, B: 1 }      missing = 3
```

`missing` counts total letters needed, with repeats, so it starts at `len(t)` = 3. The first A makes `need['A']` 1 and `missing` 2. A second A makes `need['A']` 0 and `missing` 1. **A third A would find `need['A']` at 0, so it doesn't reduce `missing`**: the surplus rule again. One mechanism covers it all.

### The trace so far

```
 r │ ch │ need[ch] before │ missing │ l │ window     │ valid?
───┼────┼─────────────────┼─────────┼───┼────────────┼───────
 0 │ A  │        1        │    2    │ 0 │ A          │  no
 1 │ D  │        0        │    2    │ 0 │ AD         │  no
 2 │ O  │        0        │    2    │ 0 │ ADO        │  no
 3 │ B  │        1        │    1    │ 0 │ ADOB       │  no
```

### Reading the picture

One cell, `A` at index 0, is highlighted as the window. **The map has changed: A 0, B 1, C 1.** Notice that the zero doesn't mean "the window has no A". It means "the window needs no more A". Say the difference aloud, because the two readings give opposite conclusions when a count is negative. Then predict when `missing` first reaches 0.

### What an interviewer will push on

*"What does a negative value in the need map mean?"* "A surplus: the window currently holds more of that letter than the target requires, so removing one doesn't make the window invalid. Letters not in t start at zero and go negative as soon as they enter."

> **New words**
> - **Satisfied requirement:** one whose needed count has dropped to zero.

### Check yourself

**1. A window needs `B: 1`, and a `B` enters. What happens to `need['B']` and `missing`?**
`need['B']` becomes 0 and `missing` goes down by 1.

**2. A letter not in `t` enters. What happens to `missing`?**
Nothing. Its need was 0, so it is not a requirement, and its entry goes negative.

## 3
### One short

The head has passed `D`, `O` and now taken **`B`**, at index 3. The window `ADOB` has A and B. **One letter is missing: C.**

### The state

```
need = { A: 0, B: 0, C: 1, D: -1, O: -1 }
missing = 1
l = 0,  r = 3
```

```
[ A   D   O   B ]  E  C  O  D  E  B  A  N  C
  l           r
```

### What to do when the window is invalid

`missing` is 1, so the window is not valid and **we do nothing but keep expanding.** There is no shrinking until the window is valid, because shrinking can only make a window with something missing even worse.

The rule worth stating clearly:

> **Expand while invalid. Shrink while valid.**

The two phases never overlap. At any moment the window is either hunting for the missing letters, and the left edge sits still, or it is a valid window being squeezed, and the right edge sits still.

### Why the left edge sits still

A quick proof that it is correct to leave `l` alone here. The window `[l, r]` is missing a C. **Any window starting later than `l` and ending at `r` is a subset of this one, so it is missing the C too.** There's no point moving `l` right until the window is valid.

```
[ A D O B ]    missing C
  [ D O B ]    subset: missing C too
    [ O B ]    missing C too
```

### The next tile is `E`

```
r = 4,  ch = 'E'
need['E'] = 0.  not > 0.  missing unchanged
need['E'] = -1
window = ADOBE      still missing C
```

Another surplus letter. Then the next tile is the one we want.

### What if the target letter never comes?

A boundary case: `s = "ADOBE"`, `t = "ABC"`. **The head reaches the end and `missing` is still 1.** The loop finishes without ever recording a window. So the function must have a sensible default:

```python
return "" if best_len == float("inf") else s[best_l:best_l + best_len]
```

The sentinel `best_len = inf` starts out larger than any real window, so that the first valid window beats it, and **if it never changes, there was no valid window.** Without the sentinel check you'd return a slice of nonsense.

### How many windows does this skip?

Count what we are not examining. There are about n²/2 windows in a string of 13 letters, 91 in all. The algorithm's expand phase has so far looked at 5 of them, one for each `r`. **Every other window, such as `DOBEC` or `BECO`, will be dealt with as a consequence of the left edge moving**, in the shrink phase.

### The state, as a picture

```
need:        A: 0    B: 0    C: 1
             ✓       ✓       ✗ 1 short

missing = 1       window ADOBE       keep expanding
```

### Reading the picture

The window is `[0, 3]` in the previous frame, with the `B` just taken, **and the map reading A 0, B 0, C 1.** Two of the three rows are zero. In this picture, count how many cells the window will have to extend by to reach the C, and say what the length is at that moment.

### What an interviewer will push on

*"Why not shrink from the left while the window is still missing something?"* "Any window starting later and ending at the same r is a subset of the current one, so it would be missing the same thing. The left edge only moves once the window is valid."

> **New words**
> - **Sentinel:** an initial value, such as infinity, chosen so that any real result replaces it and an unchanged value signals "nothing found".

### Check yourself

**1. If `s` never contains one of the needed letters, what does the function return?**
The empty string. `best_len` is still the sentinel infinity.

**2. Why does the left pointer stay still while the window is invalid?**
Any window starting later and ending at the same right edge is a subset of the current one, so it would be missing the same letter.

## 4
### The window is valid

The head takes **`C`**, at index 5. At last, all three requirements are met.

### The state before

```
need = { A: 0, B: 0, C: 1, D: -1, O: -1, E: -1 }
missing = 1
l = 0,  r = 5,  ch = 'C'
```

### Expand

```
need['C'] = 1 > 0 ?  yes.   missing = 0
need['C'] = 0
```

```
[ A   D   O   B   E   C ]  O  D  E  B  A  N  C
  l                   r
```

`missing` is 0: the window `ADOBEC` is **valid.** It has an A, a B and a C. Length 6. This is our first candidate, so `best` becomes `ADOBEC`.

### Squeeze it

Now the second phase. A valid window is a candidate, but it might not be the *smallest* valid one. **Look at the left edge.** The first letter is `A`, which is needed, so we can't drop it. But suppose the window were `DOADBEC`: the leading `D` and `O` are surplus (their counts are negative), and can be removed for free.

The code does this with the inner loop:

```python
while need[s[l]] < 0:      # the leftmost letter is surplus: it can go
    need[s[l]] += 1
    l += 1
```

Here, `s[0] = 'A'` and `need['A'] = 0`, which is not negative. **The inner loop does nothing**: the left edge is already as tight as it can be. `ADOBEC` is the smallest window ending at `r = 5`.

### Record it

```python
if r - l + 1 < best_len:
    best_l, best_len = l, r - l + 1
```

```
r − l + 1 = 5 − 0 + 1 = 6      6 < ∞    so best = ADOBEC
```

### Break it, to keep looking

We have the best window ending at index 5. To find windows ending later, we need the window to be **invalid** again, so that the expand phase takes over. So we deliberately drop the leftmost letter, which is a needed one:

```python
need[s[l]] += 1       # need['A'] = 1
missing += 1          # missing = 1
l += 1                # l = 1
```

```
 A  [ D   O   B   E   C ]  O  D  E  B  A  N  C
      l               r

need = { A: 1, B: 0, C: 0, ... }     missing = 1
```

The window `DOBEC` has no A. **We now go hunting for another A, with the head moving right.**

### Why this is not wasteful

It might feel like we have thrown away a good window. We haven't: the best is recorded. And **no valid window that starts at index 0 and ends later than 5 could possibly be better**, because they would all contain `ADOBEC` and be longer. So dropping index 0 loses nothing.

### The trace

```
 r │ ch │ missing │ l │ window  │ valid? │ best
───┼────┼─────────┼───┼─────────┼────────┼──────────
 3 │ B  │    1    │ 0 │ ADOB    │  no    │ —
 4 │ E  │    1    │ 0 │ ADOBE   │  no    │ —
 5 │ C  │    0    │ 0 │ ADOBEC  │  YES   │ ADOBEC (6)
        after dropping A:  missing = 1,  l = 1
```

### Reading the picture

The window `[0, 5]` is highlighted, **with both ends marked found: the A at index 0 and the C at index 5.** The map reads A 0, B 0, C 0: every requirement met. This is the shape of a valid window, and also the moment when the code's behaviour switches from expanding to squeezing. Read the left end: is there any surplus letter that could be trimmed off for free?

### What an interviewer will push on

*"What do you do once the window is valid?"* "I shrink from the left, first removing surplus letters whose counts are negative, which doesn't invalidate the window. Then I record its length if it's the best so far, and drop one needed letter so the window is invalid again and the right edge can continue."

> **New words**
> - **Valid window:** a window in which every requirement is satisfied, so `missing` is 0.
> - **Squeeze:** shrinking a valid window from the left as far as it remains valid.

### Check yourself

**1. In a valid window `DDAXBC`, with requirements A, B and C, how far can the left edge move before the window becomes invalid?**
Past the two `D`s and the `X`: the left edge can move to the `A`, since the letters before it are surplus.

**2. Why is it safe to drop the leftmost needed letter after recording a window?**
Any longer valid window that starts at the same index would contain the recorded one and be longer, so nothing better is lost.

## 5
### The second match

The head runs forward looking for another A. It passes `O`, `D`, `E`, `B` and finally reaches **`A`**, at index 10. Now the window is valid again.

### What happened on the way

From the moment the left edge dropped to index 1, with `need` at A: 1, B: 0, C: 0 and `missing` = 1, the head took these tiles:

```
r = 6   'O'    surplus. need['O'] goes more negative
r = 7   'D'    surplus
r = 8   'E'    surplus
r = 9   'B'    need['B'] = 0, not > 0.  surplus. B: -1
r = 10  'A'    need['A'] = 1 > 0.  missing = 0.   VALID
```

Note r = 9: **a second B arrived while no B was needed**, and it became surplus. That surplus will matter when we shrink.

```
 A   D   O   B   E  [ C   O   D   E   B   A ]  N   C
```

Wait: the window isn't that. The left edge is at 1, so it is:

```
 A  [ D   O   B   E   C   O   D   E   B   A ]  N  C
      l                                   r
```

`DOBECODEBA`: length 10, valid.

### Squeeze

Now the inner loop trims surplus off the left. Look at what is at the left and what the counts say:

```
l = 1  'D'   need['D'] = -3  < 0   surplus. drop it.   l = 2
l = 2  'O'   need['O'] = -2  < 0   surplus. drop it.   l = 3
l = 3  'B'   need['B'] = -1  < 0   surplus (a second B is later). drop it.  l = 4
l = 4  'E'   need['E'] = -2  < 0   surplus. drop it.   l = 5
l = 5  'C'   need['C'] =  0         NOT negative. stop
```

```
 A   D   O   B   E  [ C   O   D   E   B   A ]  N  C
                      l                   r
```

The window is `CODEBA`, length 6, from index 5 to 10. **It's tight**: the C at the left and the A at the right are each the only copy of their letter.

### Why that B was safe to drop

At `l = 3`, the letter is a B, and `B` is needed. Why is dropping it fine? Because **`need['B']` was −1.** The window held two B's: this one, at index 3, and another at index 9. Dropping one leaves exactly one, which still satisfies the need. The negative count is the evidence that a duplicate exists, with no need to scan for it.

This is why the negative-count idea earns its place. **Without it, you'd have to re-count the window every time you wanted to know whether it was safe to drop a letter.**

### Record it, if it's better

```
r − l + 1 = 10 − 5 + 1 = 6
6 < 6 ?   no.  best stays ADOBEC
```

`CODEBA` ties at length 6. With a strict `<`, we keep the first one found. Use `<=` if the problem wants the latest.

### Break it

```python
need[s[l]] += 1       # need['C'] = 1
missing += 1          # 1
l += 1                # 6
```

```
 A   D   O   B   E   C  [ O   D   E   B   A ]  N   C
                          l               r
```

Now the window lacks a C, and the head resumes.

### The trace

```
 r │ ch │ missing │ l │ window       │ valid? │ best
───┼────┼─────────┼───┼──────────────┼────────┼──────────
 5 │ C  │    0    │ 0 │ ADOBEC       │  YES   │ ADOBEC (6)
        after break:   missing = 1,  l = 1
 6–9│ …  │    1    │ 1 │ growing      │  no    │
10 │ A  │    0    │ 1 │ DOBECODEBA   │  YES   │
        squeezed: l = 5, window CODEBA (6): ties, not better
        after break:   missing = 1,  l = 6
```

### Reading the picture

The window is `[5, 10]`, **with the C at the left and the A at the right marked found.** The map shows A 0, B 0, C 0 once more. Compare this frame with the earlier valid one. Both windows have length 6, and neither can be shortened: say what stops each of them from being trimmed.

### What an interviewer will push on

*"How do you know it's safe to remove a letter from the left of a valid window?"* "If its count in the need map is negative, the window holds more of it than required, so removing one still leaves enough. If it's zero, it is the last one needed, and removing it would break the window, which is where I stop."

> **New words**
> - **Tight window:** a valid window in which neither end can be shortened without becoming invalid.

### Check yourself

**1. A valid window has `need['X'] = -2` for a letter X at its left edge. May X be dropped?**
Yes. The window holds two more X's than needed, so dropping one still leaves a surplus of one.

**2. When two valid windows have equal length, which does `<` keep and which does `<=` keep?**
`<` keeps the first one found, and `<=` keeps the most recent.

## 6
### Four letters

The head moves on from index 10 through `N` and then to **`C`**, at the very end of the string, index 12. The window becomes valid again, this time with a much shorter stretch.

### What happened on the way

The window was `ODEBA` (indexes 6 to 10), missing a C. The head takes:

```
r = 11  'N'   not in t. surplus. need['N'] = -1
r = 12  'C'   need['C'] = 1 > 0.   missing = 0.   VALID
```

```
 A  D  O  B  E  C  O  D  E  B  A  N  C
                      [ O   D   E   B   A   N   C ]
                        l                       r
```

The window is `ODEBANC`, length 7, valid.

### Squeeze

Trim the surplus from the left:

```
l = 6   'O'   need['O'] = -3  < 0   drop.   l = 7
l = 7   'D'   need['D'] = -3  < 0   drop.   l = 8
l = 8   'E'   need['E'] = -3  < 0   drop.   l = 9
l = 9   'B'   need['B'] =  0        stop.   this B is the only one
```

```
 A  D  O  B  E  C  O  D  E  [ B   A   N   C ]
                              l           r
```

The window is **`BANC`**: indexes 9 to 12, length 4. A B at the left end, a C at the right end and an A in between, plus an `N` that is surplus but sits in the middle where we can't remove it.

### Record

```
r − l + 1 = 12 − 9 + 1 = 4
4 < 6 ?   yes.   best = BANC
```

### Why the N stays

A natural question. `N` isn't in `t`, so why does the window contain it? **Because a window is a contiguous stretch.** We can only trim from the two ends, and the `N` sits between the A and the C, both of which are needed. The answer to *"what is the shortest substring containing A, B and C?"* is allowed to contain letters that aren't required, as long as it is contiguous.

### The end of the string

The head has reached index 12, the last one. After recording, the code drops the leftmost needed letter and continues the `for` loop, which immediately ends. **The break at the end of the last iteration does nothing useful here, and it is harmless.**

### What the algorithm did and didn't do

```
windows examined by name       ADOBEC, DOBECODEBA→CODEBA, ODEBANC→BANC
all windows in the string      91
```

Three windows were measured. Everything else, the 88 others, was passed over **because a rule proved it couldn't be the shortest.** That is why it is O(n).

### The trace

```
 r │ ch │ missing │ l │ window   │ valid? │ best
───┼────┼─────────┼───┼──────────┼────────┼──────────
 5 │ C  │    0    │ 0 │ ADOBEC   │  YES   │ ADOBEC (6)
10 │ A  │    0    │ 5 │ CODEBA   │  YES   │ ADOBEC (6)
12 │ C  │    0    │ 9 │ BANC     │  YES   │ BANC (4)    ◀── new best
```

### Cost

Count pointer movements. `r` moves from 0 to 12. `l` moves from 0 up to 9 in total: never backwards. **Each index enters the window once and leaves at most once**, so the work is at most 2n counter updates, and each one is O(1). With a target `t` of length m, building the need counter is O(m).

```
time    O(n + m)
space   O(distinct characters)      the need counter
```

### Reading the picture

The window is `[9, 12]`, **both ends marked found: the B on the left and the C on the right.** All three requirements are met, and the map shows zeros. Check that the window is minimal by trying to drop a letter from each end: what breaks in each case? Then say why `CODEBA` and `ADOBEC` couldn't be shorter either.

### What an interviewer will push on

*"What's the complexity of Minimum Window Substring?"* "O(n + m), where n is the length of s and m the length of t. Building the need counter is O(m), and then each character of s enters the window once and leaves at most once, with O(1) counter updates. Space is O(distinct characters in t)."

> **New words**
> - **Contiguous:** forming an unbroken run, so only the ends can be trimmed.

### Check yourself

**1. In the window `BANC`, why can't the `N` be removed to shorten it?**
The window must stay contiguous. The `N` sits between the `A` and the `C`, both of which are needed, so only the two ends can be trimmed.

**2. What is the time complexity of the whole algorithm, in terms of n and m?**
O(n + m).

## 7
### The answer

The head has nowhere left to go. **The shortest window containing A, B and C is `BANC`**, at indexes 9 to 12.

### The finished code

```python
from collections import Counter

def min_window(s, t):
    need = Counter(t)
    missing = len(t)
    best_l, best_len = 0, float("inf")
    l = 0
    for r, ch in enumerate(s):
        if need[ch] > 0:
            missing -= 1
        need[ch] -= 1
        if missing == 0:
            while need[s[l]] < 0:
                need[s[l]] += 1
                l += 1
            if r - l + 1 < best_len:
                best_l, best_len = l, r - l + 1
            need[s[l]] += 1
            missing += 1
            l += 1
    return "" if best_len == float("inf") else s[best_l:best_l + best_len]
```

Each part with its sentence:

- `need[ch] > 0 → missing -= 1`: *this letter was genuinely needed, so a requirement is met*
- `need[ch] -= 1`: *one fewer needed, possibly into surplus*
- `while need[s[l]] < 0`: *drop surplus from the left, it's free*
- `best` update: *the window is tight and valid, so measure it*
- `need[s[l]] += 1; missing += 1; l += 1`: *drop a needed letter on purpose, so the head can hunt again*

### Tests that catch the usual bugs

```python
assert min_window("ADOBECODEBANC", "ABC") == "BANC"
assert min_window("a", "a") == "a"           # t equals s
assert min_window("a", "aa") == ""           # not enough of a letter
assert min_window("ab", "b") == "b"          # valid window is at the end
assert min_window("aabdec", "abc") == "abdec"
assert min_window("", "a") == ""
```

The third is the **multiplicity** test: `t` needs two a's and `s` has one. A solution that checks only which letters are present, ignoring counts, would wrongly return `"a"`. The `need` counter with `len(t)` as `missing` handles this naturally.

### Related problems, with the same machinery

Once you have this loop, several famous problems are small edits:

**Is there a permutation of `t` inside `s`?** This is a *fixed* window of length `len(t)` that is valid exactly when `missing == 0`:

```python
def check_inclusion(t, s):
    need = Counter(t)
    missing, k = len(t), len(t)
    for r, ch in enumerate(s):
        if need[ch] > 0:
            missing -= 1
        need[ch] -= 1
        if r >= k:                       # slide: the oldest letter leaves
            out = s[r - k]
            need[out] += 1
            if need[out] > 0:
                missing += 1
        if missing == 0:
            return True
    return False

check_inclusion("ab", "eidbaooo")   # True: "ba"
```

**Find all start indexes of anagrams of `t` in `s`:** the same loop, appending `r − k + 1` each time `missing == 0` instead of returning.

The fixed-window slide from the first lesson of this module and the counter from this one, together.

### Where it goes wrong in practice

Three places this tends to fail under interview pressure:

- **Updating `missing` on every letter**, instead of only when a *still-needed* letter enters. The guard `need[ch] > 0` is what separates a requirement from a surplus
- **Forgetting that squeezing and breaking are different.** The `while need[s[l]] < 0` loop trims for free. The three lines after the best update remove a needed letter on purpose
- **Using `if` where `while` is needed** in the squeeze. A valid window can have many surplus letters at its left edge

A useful habit: **after writing it, trace the first valid window by hand**, with the squeeze and the break, before running anything.

### The module on one page

The three lessons in the sliding window module are one loop, with different summaries:

| Lesson | Window size | Summary kept | The window is good when |
|---|---|---|---|
| Fixed window | Given, k | A running sum | Always: compare sums |
| Variable window | The answer | Last index per letter | No repeated letter |
| **Window with counts** | The answer | **Need counter + `missing`** | **`missing == 0`** |

The common thread: **keep a small summary of the window, update it in O(1) when an element enters or leaves, and move each pointer forward only.**

### How to choose

```
"every k in a row"?                     → fixed window
"longest ... where the condition is
   about the window as a whole"?        → variable, shrink while INVALID
"shortest ... that contains/covers"?    → variable, shrink while VALID
the condition counts several letters?   → need counter + missing
values can be negative, sum condition?  → NOT a window. prefix sums
```

### The whole answer, in one minute

> "I keep a counter of how many of each required letter the window still needs, and a single `missing` count of unmet requirements, so validity is `missing == 0`. I expand the right edge; if the new letter was still needed, missing goes down, and its count always decreases, going negative for surplus. When the window is valid I trim surplus letters from the left, which stay valid, record the length, and then drop one needed letter to break it and continue. Both pointers only move right, so it's O(n + m) time and space proportional to the distinct letters."

### Reading the picture

The final frame shows the full string with **the last four cells, `B A N C`, highlighted as found.** There is no map this time: the answer is the window. Take the original thirteen letters and put your finger on each of the three windows we measured, ADOBEC, CODEBA and BANC. Say which was the first valid window, which tied and which won, and which two letters bound the winner.

### What an interviewer will push on

*"What changes if the required characters can repeat, like `t = AABC`?"* "Nothing structurally. `missing` starts at len(t) = 4 and need holds A: 2, B: 1, C: 1. A third A would arrive when need[A] is already zero, so it's surplus and doesn't reduce missing. The same code handles it."

> **New words**
> - **Multiplicity:** how many times an element must appear, not just whether it appears.

### Check yourself

**1. What does `min_window("a", "aa")` return, and why?**
The empty string. `s` has only one `a` and `t` needs two, so `missing` never reaches 0.

**2. How would you change the loop to return the *longest* window that still has at least one of each of A, B, and C missing?**
That is a different problem. For a longest window with a bounded condition, shrink while the window is invalid and measure after the shrink, as in the previous lesson.

**3. What is the difference between `need[ch] > 0` and `need[ch] >= 0` as the guard for decrementing `missing`?**
`> 0` means the window still needs that letter. With `>= 0`, a letter that is not needed (count 0) would wrongly reduce `missing`, and the window could be declared valid too early.
