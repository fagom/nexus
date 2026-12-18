## 1
### Fixing a typo with the fewest keystrokes

You typed the word **horse** into a search box in Mumbai, but you meant **ros**. How many single-letter fixes does it take to turn one into the other? You may do three kinds of fix, each costing one keystroke:

- **Insert** a letter
- **Delete** a letter
- **Replace** one letter with another

For example: `horse → rorse` (replace h with r) `→ rose` (delete r) `→ ros` (delete e). That's **3 edits**. Can it be done in fewer? This is the famous **edit distance** problem, also called the Levenshtein distance. Spell-checkers, search suggestions and DNA comparison tools all use it.

### Why it is hard to do by guessing

You could try all sequences of edits, but there are far too many. The better idea is the DP idea from the last two lessons, now with **two** words in play, so the table needs **two dimensions**.

### The state

```
dp[i][j] = the fewest edits to turn the first i letters of "horse"
           into the first j letters of "ros"
```

`i` ranges from 0 to 5 (the length of *horse*), `j` from 0 to 3 (the length of *ros*). Zero letters means the empty word. So the table has 6 rows and 4 columns, and the answer we want is the **bottom-right corner**, `dp[5][3]`: the first 5 letters of horse (all of it) into the first 3 of ros (all of it).

### The borders: the easy cases

Look at the picture. It's a grid with the letters of `horse` down the side (after an empty first row, written `''`) and the letters of `ros` along the top (after an empty first column). The first row and first column are already filled:

```
         ''   r   o   s
    ''    0   1   2   3
    h     1   .   .   .
    o     2   .   .   .
    r     3   .   .   .
    s     4   .   .   .
    e     5   .   .   .
```

- **Top row** (`dp[0][j] = j`): turning the empty word into the first j letters of *ros* needs j **inserts**. To get "ro" from nothing: 2 inserts
- **Left column** (`dp[i][0] = i`): turning the first i letters of *horse* into the empty word needs i **deletes**. To remove "hor": 3 deletes

The caption says: *"The borders are all inserts or deletes."*

### The recurrence: look at the last letter of each prefix

To fill `dp[i][j]`, look at the **last letters** of the two prefixes: `a = horse[i-1]` and `b = ros[j-1]`.

**If they are the same letter**, nothing needs doing for them. The cost equals the cost for the prefixes without them:

```
if a == b:   dp[i][j] = dp[i-1][j-1]          (copy the diagonal)
```

**If they differ**, we must spend one edit, and there are three choices. Take the cheapest:

```
replace a with b:    1 + dp[i-1][j-1]     (diagonal: both prefixes shrink by one)
delete a:            1 + dp[i-1][j]       (above: horse loses a letter, ros stays)
insert b:            1 + dp[i][j-1]       (left: ros's last letter is "made" by an insert)

dp[i][j] = 1 + min(diagonal, above, left)
```

An easy way to remember the directions in the table:

```
         j-1       j
  i-1   diag  ←  above        ↘ replace   ↓ delete   → insert
   i    left     [i][j]
```

Each cell looks at **three neighbours**: the one up-left, the one above and the one to the left. They are the "deps" lines the picture draws.

### The code

```python
def edit_distance(a, b):
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i                       # i deletes
    for j in range(n + 1):
        dp[0][j] = j                       # j inserts
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(dp[i - 1][j - 1],   # replace
                                   dp[i - 1][j],       # delete
                                   dp[i][j - 1])       # insert
    return dp[m][n]

edit_distance("horse", "ros")      # 3
```

### The cost

```
cells        (m + 1) × (n + 1)
per cell     O(1): three look-ups and a min

time     O(m × n)
space    O(m × n)   →  O(n) with two rows (the last step)
```

For two words of 1,000 letters that's a million cells, fast. Brute force over edit sequences would be exponential.

### Reading the diagram

A table with the empty-string row and column on the top and left. The first row reads `0 1 2 3` and the first column `0 1 2 3 4 5`. The rest of the cells are empty. **Only the borders are known**, and each is simply a count of inserts or deletes. Before the next step, compute `dp[1][1]` by hand: compare `h` with `r`, and look at the three neighbours.

### What an interviewer will push on

*"Define the DP for edit distance."* "dp[i][j] is the fewest edits to turn the first i characters of word one into the first j characters of word two. The borders are i deletes and j inserts. If the last characters match, copy the diagonal; otherwise take one plus the minimum of the diagonal for replace, above for delete and left for insert. The answer is the bottom-right cell, in O(m·n) time."

*"Why is the table two-dimensional?"* "There are two independent positions, one in each word, and the sub-problem depends on both."

> **New words**
> - **Edit distance (Levenshtein distance):** the fewest single-letter insertions, deletions and replacements to turn one word into another.
> - **Prefix:** the first k letters of a word.
> - **2-D DP:** a DP whose state has two indices.
> - **Diagonal / above / left:** the three neighbouring cells a cell reads from.

### Check yourself

**1. What do `dp[0][3]` and `dp[4][0]` equal, and why?**
3 and 4: three inserts to build "ros" from nothing, and four deletes to remove "hors".

**2. When the last letters match, which cell do you copy?**
The diagonal, `dp[i-1][j-1]`.

## 2
### Filling the first row: h against s

The picture jumps to the cell `dp[1][3]`: the first 1 letter of *horse* (`h`) against the first 3 of *ros* (`ros`). The table for the first row is now complete:

```
         ''   r   o   s
    ''    0   1   2   3
    h     1   1   2   3
```

The caption: *"1 + the cheapest of replace (diagonal), delete (above) or insert (left)."* The current cell, `dp[1][3] = 3`, is highlighted, with its three neighbours marked as its dependencies: the diagonal `dp[0][2] = 2`, above `dp[0][3] = 3`, and left `dp[1][2] = 2`.

### Working out `dp[1][3]`

The last letters are `h` and `s`: different. So:

```
replace h with s:   1 + dp[0][2] = 1 + 2 = 3
delete h:           1 + dp[0][3] = 1 + 3 = 4
insert s:           1 + dp[1][2] = 1 + 2 = 3
min = 3
```

So `dp[1][3] = 3`: to turn "h" into "ros", replace h with r and insert o and s... that's 3 edits (or equivalently, the replace and two inserts).

### How the other cells in that row came out

The picture shows the whole first row filled in at once, but each cell follows the same rule:

```
dp[1][1]  h vs r:  different.  min(dp[0][0]+1, dp[0][1]+1, dp[1][0]+1) = min(1, 2, 2) = 1
dp[1][2]  h vs o:  different.  min(dp[0][1]+1, dp[0][2]+1, dp[1][1]+1) = min(2, 3, 2) = 2
dp[1][3]  h vs s:  different.  min(dp[0][2]+1, dp[0][3]+1, dp[1][2]+1) = min(3, 4, 3) = 3
```

(The step's picture is a snapshot taken at the end of the row, so you see the whole row, but the highlighted cell shows the rule at work.)

### What each move means physically

It helps to attach a story to the three arrows:

- **Diagonal (replace):** both words use up one letter. `h` becomes `s`, and both are now matched
- **Above (delete):** the word on the side (horse) uses up a letter without matching anything: that letter is thrown away
- **Left (insert):** the word on top (ros) uses up a letter without the other advancing: that letter is created out of nothing

```
move       horse position   ros position   cost
diagonal   +1               +1             1 if letters differ, 0 if equal
above      +1               0              1
left       0                +1             1
```

An optimal edit sequence is a **path** from the top-left corner to the bottom-right, where each step is one of these three moves. The DP finds the cheapest path. In effect, this is a **shortest-path problem on a grid**, in which cells cost 1 or 0.

### Why the recurrence looks only at the last letters

Because any sequence of edits turning prefix A into prefix B has some **last** operation. It either dealt with both last letters (replace, or free match), or only A's last letter (delete), or only B's last letter (insert). Enumerating those four possibilities covers every edit script. After removing the last operation, what remains is an edit script for smaller prefixes: the sub-problem. That's the argument for correctness: **optimal substructure** again.

### Trace table

```
 cell      │ letters │ diagonal + 1 │ above + 1  │ left + 1   │ value
───────────┼─────────┼──────────────┼────────────┼────────────┼──────
 dp[1][1]  │ h, r    │ 0 + 1 = 1    │ 1 + 1 = 2  │ 1 + 1 = 2  │  1
 dp[1][2]  │ h, o    │ 1 + 1 = 2    │ 2 + 1 = 3  │ 1 + 1 = 2  │  2
 dp[1][3]  │ h, s    │ 2 + 1 = 3    │ 3 + 1 = 4  │ 2 + 1 = 3  │  3
```

### Reading the diagram

The row for `h` is `1 1 2 3`. The highlighted cell is at row `h`, column `s`, with three neighbours marked: the diagonal (value 2), above (value 3) and left (value 2). **The smallest neighbour is 2, so the cell is 2 + 1 = 3.** Predict `dp[2][2]`: the letters `o` and `o` match. Which neighbour will that cell copy?

### What an interviewer will push on

*"Why does looking at the last operation give a correct recurrence?"* "Any edit script ends with one operation: a replace or match handling both last letters, a delete handling the first word's last letter, or an insert handling the second's. Removing that operation leaves an edit script for smaller prefixes, so the best cost is the best of those cases."

*"Can you picture edit distance as a path?"* "Yes: a path through the table from the top-left to the bottom-right, where diagonal moves replace or match, vertical moves delete and horizontal moves insert. The DP finds the cheapest path."

> **New words**
> - **Edit script:** the sequence of edits turning one word into another.
> - **Path (in the table):** a route of moves from the top-left cell to the bottom-right.

### Check yourself

**1. What is `dp[1][1]` and which neighbour gives it?**
1, from the diagonal `dp[0][0] = 0` plus the one replace.

**2. What do the three moves correspond to?**
Diagonal is replace (or free match), above is delete, left is insert.

## 3
### Matching letters: o and o

Now the cell `dp[2][2]`: the first 2 letters of horse (`ho`) against the first 2 of ros (`ro`). The last letters are **both `o`**.

```
a = horse[1] = 'o'      b = ros[1] = 'o'      equal!
dp[2][2] = dp[1][1] = 1
```

The caption: *"'o' equals 'o': copy the diagonal, no edit."* The picture highlights only one dependency, the diagonal `dp[1][1] = 1`.

### What it means

To turn "ho" into "ro": the final `o`s already match, so they cost nothing. What's left is turning "h" into "r": one replace. So the cost is 1. The table so far:

```
         ''   r   o   s
    ''    0   1   2   3
    h     1   1   2   3
    o     2   2   1   .
```

The `1` in the middle of the second row is the first cell that went **down**: a match brought the cost back to 1 from 2.

### Why copying the diagonal is enough when letters match

One might worry: "Even though the letters match, maybe it's cheaper to delete or insert instead of matching?" Never. Matching a pair of equal last letters is **always at least as good** as any other choice. Reasoning: whatever you did with these two letters, pairing them up for free can't cost more. So when `a == b`, the cheapest option is the diagonal with no extra cost, and the other two options (which cost at least `dp[i-1][j] + 1` and `dp[i][j-1] + 1`) are never smaller. This is a small proof worth knowing, in case an interviewer asks why you don't compare all three in the matching case.

Some people write the code compactly as

```python
cost = 0 if a[i-1] == b[j-1] else 1
dp[i][j] = min(dp[i-1][j-1] + cost, dp[i-1][j] + 1, dp[i][j-1] + 1)
```

which computes all three always. It's equivalent. Either way gives the same table.

### The match rate matters

If two words share many letters in the same order, the table has many diagonal copies, and the distance is small. Here is the picture of a match-heavy example:

```
kitten → sitting    (3 edits: replace k→s, replace e→i, insert g)
```

The three non-matching spots are the three edits; the other letters (itt, n) match for free.

### The link to Longest Common Subsequence

The very close cousin of edit distance is the **longest common subsequence (LCS)**: *the longest sequence of letters that appear in both words in the same order (not necessarily adjacent)*. The table has the same shape:

```python
def lcs(a, b):
    m, n = len(a), len(b)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                dp[i][j] = dp[i - 1][j - 1] + 1          # match: extend the diagonal
            else:
                dp[i][j] = max(dp[i - 1][j], dp[i][j - 1])  # skip a letter from one word
    return dp[m][n]

lcs("horse", "ros")      # 2   ("os" or "rs")
```

Same grid, different recurrence: a match adds 1 (instead of copying), a mismatch takes the better of above and left (no replace). Many problems in this family are "same table, different rules": edit distance, LCS, shortest common supersequence, distinct subsequences, interleaving strings, regular expression matching. Learn the table once.

### Trace table

```
 cell      │ letters │ rule                       │ value
───────────┼─────────┼────────────────────────────┼──────
 dp[1][3]  │ h, s    │ 1 + min(2, 3, 2)           │  3
 dp[2][2]  │ o, o    │ equal: copy diagonal dp[1][1] │  1
```

### Reading the diagram

The cell at row `o`, column `o` shows `1`, and a single arrow points at the diagonal cell (value 1). **Only one dependency is drawn because a match copies one cell.** Predict `dp[2][3]`: the letters `o` and `s` differ, so which three cells does it consult?

### What an interviewer will push on

*"What changes between edit distance and longest common subsequence?"* "The table and loops are the same. For LCS, a match adds one to the diagonal, and a mismatch takes the max of above and left, with no replace option. The borders are all zero."

*"When the letters match, why is copying the diagonal always optimal?"* "Pairing two equal letters costs nothing and leaves a smaller problem, which can't be worse than deleting or inserting one of them and paying for it."

> **New words**
> - **Longest common subsequence (LCS):** the longest sequence that appears, in order, in both strings.
> - **Subsequence:** letters taken in order, not necessarily adjacent.

### Check yourself

**1. Why is `dp[2][2] = 1`?**
The last letters match, so we copy `dp[1][1] = 1`, the cost of turning "h" into "r".

**2. What is the LCS of "horse" and "ros"?**
Length 2, for example "os".

## 4
### o against s

The cell `dp[2][3]`: "ho" into "ros". The last letters are `o` and `s`: different.

```
diagonal:  dp[1][2] = 2   →  replace o with s:     1 + 2 = 3
above:     dp[1][3] = 3   →  delete o:             1 + 3 = 4
left:      dp[2][2] = 1   →  insert s:             1 + 1 = 2   ← best
dp[2][3] = 2
```

The caption: *"1 + the cheapest of replace (diagonal), delete (above) or insert (left)."* The picture marks three dependencies, `[1,2]`, `[1,3]` and `[2,2]`, and the cell shows 2.

```
         ''   r   o   s
    ''    0   1   2   3
    h     1   1   2   3
    o     2   2   1   2
```

### Reading the winning move

The cheapest is **insert**, from the left neighbour. In words: "turn 'ho' into 'ro' (cost 1, from the previous step), then insert an 's' on the end to reach 'ros' (cost 1 more)." Total 2. So going from "ho" to "ros" takes two edits: replace h with r, and add s.

### A path through the table

If we trace which neighbours each chosen cell came from, a path forms:

```
(0,0) → (1,1) diagonal (h→r replace) → (2,2) diagonal (o=o match) → (2,3) right (insert s)
```

That path spells out the edits for "ho → ros": replace h→r, keep o, insert s. **Reading the path off the table gives the actual edit script**, not just its length. This needs the choice at each cell (or recomputation by comparing neighbours when walking back):

```python
def edit_script(a, b, dp):
    i, j, ops = len(a), len(b), []
    while i > 0 or j > 0:
        if i > 0 and j > 0 and a[i-1] == b[j-1] and dp[i][j] == dp[i-1][j-1]:
            ops.append(f"keep {a[i-1]}"); i -= 1; j -= 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i-1][j-1] + 1:
            ops.append(f"replace {a[i-1]} with {b[j-1]}"); i -= 1; j -= 1
        elif i > 0 and dp[i][j] == dp[i-1][j] + 1:
            ops.append(f"delete {a[i-1]}"); i -= 1
        else:
            ops.append(f"insert {b[j-1]}"); j -= 1
    return ops[::-1]
```

This is how tools like `diff` and spell-checkers show you **what** to change, and not only how much.

### The effect of costs

In real systems the three operations rarely cost the same. A spell-checker might make a replace of a neighbouring keyboard key (like `s` for `d`) cheaper than an arbitrary replace. A weighted version replaces the `1 +` terms with costs:

```python
dp[i][j] = min(dp[i-1][j-1] + sub_cost(a[i-1], b[j-1]),
               dp[i-1][j]   + del_cost(a[i-1]),
               dp[i][j-1]   + ins_cost(b[j-1]))
```

The structure is unchanged. Bioinformatics uses the same table (the Needleman–Wunsch algorithm) with scores for matching DNA bases.

### Trace table

```
 cell      │ letters │ diagonal + 1 │ above + 1  │ left + 1   │ value
───────────┼─────────┼──────────────┼────────────┼────────────┼──────
 dp[2][2]  │ o, o    │ match: copy dp[1][1] = 1              │  1
 dp[2][3]  │ o, s    │ 2 + 1 = 3    │ 3 + 1 = 4  │ 1 + 1 = 2  │  2
```

### Reading the diagram

Three neighbours of the cell at row `o`, column `s` are marked: above (3), diagonal (2) and left (1). **The left neighbour is the smallest, so the move is an insert.** Predict `dp[3][1]`: the letters `r` and `r` match, so only one cell gets copied. Which one?

### What an interviewer will push on

*"How would you output the actual edits and not just the distance?"* "Walk back from the bottom-right cell. At each cell, work out which neighbour it came from: diagonal for keep or replace, above for delete, left for insert. Record the operation and move there, then reverse the list at the end."

*"What if the operations have different costs?"* "I'd replace the constant 1 in each branch with the cost of that operation, and keep the same table. This weighted form underlies spell-checkers and sequence alignment in biology."

> **New words**
> - **Weighted edit distance:** edit distance in which operations have different costs.
> - **Alignment:** a matching of letters of one sequence to those of another, with gaps.

### Check yourself

**1. Which move gives `dp[2][3] = 2`?**
An insert, from the left neighbour `dp[2][2] = 1`.

**2. How does the table yield the edit script itself?**
By walking back from the corner and noting at each cell which neighbour it was computed from.

## 5
### r against r: another match

The cell `dp[3][1]`: "hor" into "r". The last letters are `r` and `r`: equal.

```
dp[3][1] = dp[2][0] = 2
```

The caption: *"'r' equals 'r': copy the diagonal, no edit."* Only the diagonal `[2,0]` is highlighted.

```
         ''   r   o   s
    ''    0   1   2   3
    h     1   1   2   3
    o     2   2   1   2
    r     3   2   .   .
```

### Reading it

To turn "hor" into "r": the final `r` matches for free, and "ho" must be deleted entirely: 2 deletes. Total 2. The diagonal cell `dp[2][0]` is in the **left column** (the border), which says exactly "delete 2 letters".

### A second look at the borders

This is a nice moment to see why the borders matter. The cell `dp[3][1]` reads from `dp[2][0]`, a border cell. If the borders had been left as 0, we'd get 0 here (wrong). The border values `i` and `j` are the **base cases** of the recurrence, the equivalent of `dp[0] = 0` in coin change. A frequent bug is forgetting to initialise them, leaving zeros that make the answer too small.

```python
dp = [[0] * (n + 1) for _ in range(m + 1)]
for i in range(m + 1): dp[i][0] = i      # don't forget these two loops
for j in range(n + 1): dp[0][j] = j
```

### A sanity-check technique

For any DP table, test two properties:

1. **The edit distance is at least the difference in lengths**: `abs(m − n)`. For horse (5) and ros (3), at least 2. We get 3 ✓.
2. **It's at most the longer length**: `max(m, n)` (replace every letter, then insert or delete the rest). 5 ≥ 3 ✓.
3. **It is symmetric**: `edit("horse", "ros") == edit("ros", "horse")`, since delete and insert swap roles.

Property tests like these are a quick way to catch off-by-one errors in the table.

### Trace table

```
 cell      │ letters │ rule                       │ value
───────────┼─────────┼────────────────────────────┼──────
 dp[2][3]  │ o, s    │ 1 + min(2, 3, 1)           │  2
 dp[3][1]  │ r, r    │ equal: copy diagonal dp[2][0] = 2 │  2
```

### Reading the diagram

The cell at row `r`, column `r` shows 2, with one arrow to the diagonal, a **border cell** in the left column. **The match brings the cost down to the cost of deleting "ho".** Predict `dp[3][3]`: `r` against `s` differ; list its three neighbours and take the smallest.

### What an interviewer will push on

*"What bug do you see most often in DP tables with borders?"* "Forgetting to set the first row and column, leaving zeros that make distances too small. They are the base cases and must be filled first."

*"What simple properties can you test about edit distance?"* "It is symmetric, at least the difference in lengths, and at most the length of the longer word."

> **New words**
> - **Border cells:** the first row and column of a table, holding base cases.
> - **Symmetric:** giving the same result when the two inputs are swapped.

### Check yourself

**1. Why is `dp[3][1] = 2`?**
The final `r` matches, so the cost is that of deleting "ho" from "hor" to leave "r": 2.

**2. What lower bound does the length difference give?**
The distance is at least `abs(m − n)`, because that many inserts or deletes are unavoidable.

## 6
### r against s

The cell `dp[3][3]`: "hor" into "ros". Last letters `r` and `s`: different.

```
diagonal:  dp[2][2] = 1   →  replace r with s:    1 + 1 = 2   ← best (tie)
above:     dp[2][3] = 2   →  delete r:            1 + 2 = 3
left:      dp[3][2] = 2   →  insert s:            1 + 2 = 3
dp[3][3] = 2
```

The caption: *"1 + the cheapest of replace (diagonal), delete (above) or insert (left)."* Three dependencies: `[2,2]`, `[2,3]`, `[3,2]`.

```
         ''   r   o   s
    ''    0   1   2   3
    h     1   1   2   3
    o     2   2   1   2
    r     3   2   2   2
```

### What it says

"hor" can become "ros" in **2** edits. Follow the diagonal chain: `dp[2][2] = 1` was "ho" → "ro" (replace h by r, keep o), and then the last letters `r` and `s` differ, so one more replace. **Two replaces** in all. Indeed "hor" and "ros" differ only in positions 1 and 3: `h/r`, `o/o`, `r/s`.

### Looking at a row

Row `r` is now `3 2 2 2`. The value in the last column stays at 2 across the last three cells: the table values change slowly from cell to cell. In fact, **neighbouring cells in an edit-distance table differ by at most 1**. That's a useful property:

```
|dp[i][j] − dp[i-1][j]| ≤ 1
|dp[i][j] − dp[i][j-1]| ≤ 1
|dp[i][j] − dp[i-1][j-1]| ≤ 1
```

Because you can always add one more delete/insert/replace. It's a quick eye-test: if a table you've filled has a jump of 2 between adjacent cells, there's an error.

### Banded and early-exit versions

If the interviewer only cares whether two words are within `k` edits of each other (a common spell-check need), cells farther than `k` from the diagonal can never matter: such a path would need more than `k` inserts or deletes. So only a **band** of width `2k + 1` around the diagonal needs filling, bringing the time from O(m·n) to O(k·n). For `k = 2` on two million-letter strings, that's the difference between a trillion and a few million cells.

```
band around the diagonal, k = 1:

   x x . . . .
   x x x . . .
   . x x x . .
   . . x x x .
```

### Trace table

```
 cell      │ letters │ diagonal + 1 │ above + 1  │ left + 1   │ value
───────────┼─────────┼──────────────┼────────────┼────────────┼──────
 dp[3][1]  │ r, r    │ match: copy dp[2][0] = 2              │  2
 dp[3][3]  │ r, s    │ 1 + 1 = 2    │ 2 + 1 = 3  │ 2 + 1 = 3  │  2
```

### Reading the diagram

Three neighbours of the cell at row `r`, column `s`: diagonal (1), above (2) and left (2). **The diagonal wins, so the move is a replace.** Predict `dp[4][3]`: `s` and `s` are the same letter. Which neighbour does a match copy, and what value will it have?

### What an interviewer will push on

*"What property do neighbouring cells of an edit-distance table have?"* "They differ by at most one, since one extra edit can always account for a neighbouring cell's difference. It's a good sanity check on a hand-filled table."

*"If you only need to know whether the distance is at most k, can you go faster?"* "Yes: only cells within k of the diagonal can matter, so I fill a band of width 2k + 1, giving O(k·n) time."

> **New words**
> - **Banded DP:** filling only a strip around the diagonal when large distances are irrelevant.

### Check yourself

**1. Which move gives `dp[3][3] = 2`?**
A replace, from the diagonal `dp[2][2] = 1`.

**2. How much can two adjacent cells in the table differ?**
By at most 1.

## 7
### s against s: the match that matters

The cell `dp[4][3]`: "hors" into "ros". The last letters are `s` and `s`: **equal.**

```
dp[4][3] = dp[3][2] = 2
```

The caption: *"'s' equals 's': copy the diagonal, no edit."* One dependency: `[3,2]`.

```
         ''   r   o   s
    ''    0   1   2   3
    h     1   1   2   3
    o     2   2   1   2
    r     3   2   2   2
    s     4   3   3   2
```

### Reading it

"hors" → "ros": the final `s` matches for free. The rest, "hor" → "ro", costs `dp[3][2] = 2`: for example "hor" → "ror" (replace h by r) → "ro" (delete the last r). So the whole script is `hors → rors → ros`: replace h with r, then delete the second r. **2 edits.**

### A better route exists in the table than the obvious one

At the start, one might think "just delete h, delete e"... for "horse" → "ros" the obvious edit is: delete `h`... gives "orse", not "ros". The table finds 3 as the minimum, and we've seen the path: `horse → rorse → rose → ros`. DP removes the guesswork about which letters line up.

### Alignment view

Another picture of an edit script is an **alignment**, placing the two words one above the other with gaps:

```
h o r s e
r o - s -
```

Column by column: `h/r` replace, `o/o` match, `r/-` delete, `s/s` match, `e/-` delete. Three edits: one replace and two deletes. That's the picture of the path the DP discovers: diagonal, diagonal, down, diagonal, down.

### Where this appears

| Task | Same table |
|---|---|
| Spell-check suggestions | Edit distance to dictionary words |
| `diff` and version control | LCS of lines |
| DNA/protein alignment | Weighted edit distance |
| Plagiarism detection | Edit or LCS over tokens |
| Autocorrect | Weighted by keyboard layout |
| Fuzzy search | Edit distance within k |

### Trace table

```
 cell      │ letters │ rule                       │ value
───────────┼─────────┼────────────────────────────┼──────
 dp[3][3]  │ r, s    │ 1 + min(1, 2, 2)           │  2
 dp[4][3]  │ s, s    │ equal: copy diagonal dp[3][2] = 2 │  2
```

### Reading the diagram

The cell at row `s`, column `s` shows 2, and one arrow points up-left to a cell with value 2. **The match carries the cost forward at no charge.** Predict the last cell: `e` against `s` differ; check its three neighbours, remembering the one to its left lies at the bottom of the table's first columns.

### What an interviewer will push on

*"How does `diff` use this idea?"* "It finds the longest common subsequence of the two files' lines using the same two-dimensional DP, then shows lines not in the LCS as additions or deletions."

*"Show an alignment for horse and ros."* "h/r replace, o/o match, r/− delete, s/s match, e/− delete: three edits."

> **New words**
> - **Alignment (picture):** the two sequences written one above the other, with gaps marked.
> - **`diff`:** a tool that shows the changes between two texts.

### Check yourself

**1. Why does the match at `dp[4][3]` cost nothing?**
The last letters are equal, so the cost equals that of the smaller prefixes, `dp[3][2] = 2`.

**2. How does `diff` relate to this lesson?**
It computes the longest common subsequence of lines, using the same table shape.

## 8
### e against s: the last cell

The cell `dp[5][3]`: "horse" into "ros". The last letters are `e` and `s`: different.

```
diagonal:  dp[4][2] = 3   →  replace e with s:   1 + 3 = 4
above:     dp[4][3] = 2   →  delete e:           1 + 2 = 3   ← best
left:      dp[5][2] = 4   →  insert s:           1 + 4 = 5
dp[5][3] = 3
```

The caption: *"1 + the cheapest of replace (diagonal), delete (above) or insert (left)."* The dependencies are `[4,2]`, `[4,3]` and `[5,2]`.

```
         ''   r   o   s
    ''    0   1   2   3
    h     1   1   2   3
    o     2   2   1   2
    r     3   2   2   2
    s     4   3   3   2
    e     5   4   4   3
```

### Reading it

The best move is **delete the `e`**, then "hors" → "ros" costs 2. Total 3. The table's bottom-right cell is **3**.

### Extra row: the last row

The last row, `e`, reads `5 4 4 3`. Here is how each came out:

```
dp[5][1]  e vs r:  1 + min(dp[4][0] = 4, dp[4][1] = 3, dp[5][0] = 5) = 1 + 3 = 4
dp[5][2]  e vs o:  1 + min(dp[4][1] = 3, dp[4][2] = 3, dp[5][1] = 4) = 1 + 3 = 4
dp[5][3]  e vs s:  1 + min(dp[4][2] = 3, dp[4][3] = 2, dp[5][2] = 4) = 1 + 2 = 3
```

### The full run

```
 cell      │ rule
───────────┼──────────────────────────────────────────
 dp[1][1]  │ h≠r: 1 + min(0, 1, 1) = 1
 dp[1][2]  │ h≠o: 1 + min(1, 2, 1) = 2
 dp[1][3]  │ h≠s: 1 + min(2, 3, 2) = 3
 dp[2][1]  │ o≠r: 1 + min(1, 1, 2) = 2
 dp[2][2]  │ o=o: copy dp[1][1] = 1
 dp[2][3]  │ o≠s: 1 + min(2, 3, 1) = 2
 dp[3][1]  │ r=r: copy dp[2][0] = 2
 dp[3][2]  │ r≠o: 1 + min(2, 1, 2) = 2
 dp[3][3]  │ r≠s: 1 + min(1, 2, 2) = 2
 dp[4][1]  │ s≠r: 1 + min(2, 2, 4) = 3
 dp[4][2]  │ s≠o: 1 + min(2, 2, 3) = 3
 dp[4][3]  │ s=s: copy dp[3][2] = 2
 dp[5][1]  │ e≠r: 1 + min(4, 3, 5) = 4
 dp[5][2]  │ e≠o: 1 + min(3, 3, 4) = 4
 dp[5][3]  │ e≠s: 1 + min(3, 2, 4) = 3
```

Fifteen cells, one pass.

### The effect of the order of filling

Each cell depends on cells **above, to the left, and diagonally up-left**, so row by row, left to right, always finds its dependencies already filled. Equally valid: column by column, or along anti-diagonals. This flexibility matters for parallelism (all cells on one anti-diagonal are independent) and for the memory trick in the final step.

### Trace table

```
 cell      │ letters │ diagonal + 1 │ above + 1  │ left + 1   │ value
───────────┼─────────┼──────────────┼────────────┼────────────┼──────
 dp[4][3]  │ s, s    │ match: copy dp[3][2] = 2              │  2
 dp[5][3]  │ e, s    │ 3 + 1 = 4    │ 2 + 1 = 3  │ 4 + 1 = 5  │  3
```

### Reading the diagram

Three neighbours of the bottom-right cell: diagonal (3), above (2) and left (4). **The smallest is above, so the move is a delete.** Say the complete edit script, working from the corner back to the origin, and how many of its moves were diagonal.

### What an interviewer will push on

*"Walk back through the table to give the edit script for horse to ros."* "From the corner, the cell came from above, so delete e. Then dp[4][3] matched s with s, so keep it. Then dp[3][2] came from replacing, so on to the diagonal... the result is: replace h with r, keep o, delete r, keep s, delete e. Three edits."

*"In what orders can the table be filled?"* "Any order in which each cell comes after the cells above, to the left and diagonally above-left: row by row, column by column, or by anti-diagonals."

> **New words**
> - **Anti-diagonal:** a line of cells where row + column is constant.

### Check yourself

**1. Which move gives the final value 3?**
A delete of `e`, from the cell above, `dp[4][3] = 2`.

**2. In what order can the cells be computed?**
Any order that respects the dependencies on above, left and diagonal cells.

## 9
### The answer: 3 edits

The final picture highlights the bottom-right cell, `dp[5][3] = 3`, tinted found. The caption: *"The bottom-right corner. Each row only reads the one above, so memory can be O(n)."*

```
         ''   r   o   s
    ''    0   1   2   3
    h     1   1   2   3
    o     2   2   1   2
    r     3   2   2   2
    s     4   3   3   2
    e     5   4   4   3     ← the answer: 3
```

The distance between "horse" and "ros" is **3**: replace h with r, delete r, delete e (or equivalent).

### Saving memory: two rows

Each cell reads only from the **current row** (to its left) and the **previous row** (above and diagonal). Once we've finished a row, the rows before the previous one are never read. So we keep just two rows:

```python
def edit_distance_two_rows(a, b):
    m, n = len(a), len(b)
    prev = list(range(n + 1))                    # row i - 1
    for i in range(1, m + 1):
        curr = [i] + [0] * n                     # row i; the first cell is i deletes
        for j in range(1, n + 1):
            if a[i - 1] == b[j - 1]:
                curr[j] = prev[j - 1]
            else:
                curr[j] = 1 + min(prev[j - 1],   # replace
                                  prev[j],       # delete
                                  curr[j - 1])   # insert
        prev = curr
    return prev[n]
```

The space drops from O(m × n) to **O(n)**, and the time stays O(m × n). If one word is much shorter, make it the column dimension (swap the arguments) so the rows are as short as possible.

```
time    O(m × n)
space   O(min(m, n))    with two rows of the shorter word's length
```

Even leaner: **one row** plus one saved diagonal variable. But two rows is clearer and enough.

The cost of saving memory: you lose the table, so you **can't** walk back for the edit script. For a script with low memory, there's **Hirschberg's algorithm**, which uses divide and conquer to recover the path in O(n) space. It's beyond what an interview expects, but worth a mention.

### Grid path DP: the same shape

The lesson title mentions grids. Here's the simplest, **unique paths**: *a robot walks from the top-left of an m × n grid to the bottom-right, moving only right or down. How many paths?*

```
paths[i][j] = paths[i-1][j] + paths[i][j-1]       (arrive from above or from the left)
```

```python
def unique_paths(m, n):
    row = [1] * n                      # the first row: one way to each cell
    for _ in range(1, m):
        for j in range(1, n):
            row[j] += row[j - 1]       # row[j] is "above"; row[j-1] is "left"
    return row[-1]

unique_paths(3, 7)       # 28
```

It's the edit-distance table with fewer arrows. Variants: obstacles (set a blocked cell to 0), minimum path sum (`grid[i][j] + min(above, left)`), maximal square (min of three neighbours plus 1), dungeon game (fill backwards from the goal). In every one: define `dp[i][j]`, say which neighbours it reads, set the borders, pick an order.

| Problem | Reads | Combine |
|---|---|---|
| Unique paths | above, left | `+` |
| Minimum path sum | above, left | `min` + cell |
| Edit distance | above, left, diagonal | `1 + min`, or diagonal on match |
| LCS | above, left, diagonal | `max`, or diagonal + 1 on match |
| Maximal square | above, left, diagonal | `1 + min` if the cell is 1 |

### The whole answer, in one minute

> "I'd use a two-dimensional DP. Let dp[i][j] be the fewest edits to turn the first i letters of the first word into the first j letters of the second. The first row and column are j inserts and i deletes. For each cell, if the last letters match I copy the diagonal; otherwise I take one plus the minimum of the diagonal, which is a replace, the cell above, which is a delete, and the cell to the left, which is an insert. I fill row by row, and the answer is the bottom-right cell. For horse and ros that's 3. It's O(m·n) time. Since each row reads only the previous row, I can keep two rows and use O(min(m, n)) space, though then I lose the ability to recover the edits."

### Reading the diagram

The full table is shown, with the corner tinted found and showing 3. **Every cell has its value.** Read the last row and the last column and describe in words what each number means. For example: what does the `2` at row `s`, column `s` tell you about "hors" and "ros"?

### What an interviewer will push on

*"What is the complexity and how can you cut the space?"* "O(m·n) time. Since each row depends only on the previous row, I keep two rows and the space is O(n), choosing the shorter word as the row length. I'd keep the full table if I need to recover the edits."

*"How does unique paths in a grid relate?"* "It's a simpler 2-D DP: paths to a cell are the paths to the cell above plus those to the left, with ones along the borders. Obstacles set a cell to zero, and a minimum path sum replaces the plus with a min."

> **New words**
> - **Two-row optimisation:** keeping only the current and previous rows of a 2-D DP.
> - **Hirschberg's algorithm:** a divide-and-conquer method that recovers an alignment in linear space.
> - **Unique paths:** counting right/down routes across a grid.

### Check yourself

**1. What is the edit distance from "horse" to "ros", and which cell holds it?**
3, in the bottom-right cell `dp[5][3]`.

**2. Why can two rows replace the whole table?**
Each cell reads only the current and previous rows, so older rows are never needed again.

**3. What changes between edit distance and unique paths?**
Unique paths reads only above and left and adds them, with borders of 1. Edit distance also reads the diagonal and takes a minimum plus one, with borders of i and j.
