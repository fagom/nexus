## 1
### Four queens on a small chessboard

Chess has a piece called the **queen**. It attacks in straight lines: along its row, along its column and along both diagonals, as far as it can see. The puzzle: **place 4 queens on a 4 × 4 board so that no queen attacks another.** (The famous version has 8 queens on an 8 × 8 board, but 4 is small enough to follow by hand.)

```
  col  0 1 2 3
row 0  . . . .
row 1  . . . .
row 2  . . . .
row 3  . . . .
```

Two queens attack each other if they share a **row**, a **column**, or a **diagonal**. Our job is to find positions where no two do.

### Reducing the search

The raw search space is huge: choose any 4 of 16 squares is 1,820 ways. We can shrink it with one observation:

> **Each row must contain exactly one queen.** If two shared a row, they would attack. With 4 queens and 4 rows, each row has exactly one.

So the question becomes: **in which column does each row's queen go?** For 4 rows and 4 columns, that's 4 × 4 × 4 × 4 = **256** combinations. That's the "256 column combinations" in the caption. We can reject most of them without looking at them, using the rule next.

### The idea: reject attacked squares immediately

Place queens one row at a time, from the top. For each row, try each column. **If the square is attacked by a queen already placed above, skip it at once.** Do not place it and continue "to see what happens". If a row has **no** safe column, the earlier choices were wrong: **back up** (undo the previous queen) and try its next column.

This is the same backtracking template as before (choose, explore, un-choose), with a new element: a **constraint check** that **prunes** branches early.

```
choose    put a queen in (row, col), if it's safe
explore   go on to the next row
un-choose remove the queen, try the next column
```

The caption says it exactly: *"One queen per row. Try each column, reject attacked squares immediately, and back up when a row has no option."*

### Why pruning is the whole game

Compare two approaches:

- **Generate and test.** Fill in all 4 rows with any columns, then check. 256 complete boards, each checked. For 8 queens: 8⁸ = 16.7 million boards
- **Backtracking with pruning.** Stop the instant a placement conflicts. The first conflicting queen kills thousands of boards at once, without ever building them

For 8 queens, backtracking with pruning explores only a few thousand partial boards, not millions. The savings come from one idea: **a partial solution that already breaks a rule can never be completed, so abandon it right away.**

```
N = 8
all column choices, one per row:        8⁸  = 16,777,216
permutations (columns also distinct):   8!  = 40,320
nodes actually visited with pruning:    a few thousand to find all 92
```

(Notice that if we also require different columns, the search space is permutations: 8! = 40,320. That is a link to the previous lesson, and the code below uses exactly that "used columns" idea.)

### How to test "attacked" quickly

We could scan the board for each candidate: O(n) per check. But there is a classic trick: keep three **sets** that record which lines are already taken.

```
columns taken:                 col
"\" diagonals taken:           row − col     (constant along a diagonal going down-right)
"/" diagonals taken:           row + col     (constant along a diagonal going down-left)
```

On every square of one diagonal, `row - col` is the same number. On the other diagonal, `row + col` is the same. For example the "\" diagonal through (0,0), (1,1), (2,2), (3,3) all have `row − col = 0`; the "/" diagonal through (0,3), (1,2), (2,1), (3,0) all have `row + col = 3`. So checking whether a square is attacked is **three set look-ups: O(1)**.

```python
def solve_n_queens(n):
    results = []
    cols, diag1, diag2 = set(), set(), set()
    placement = []                      # placement[r] = column of the queen in row r

    def backtrack(row):
        if row == n:
            results.append(placement[:])
            return
        for col in range(n):
            if col in cols or (row - col) in diag1 or (row + col) in diag2:
                continue                # attacked: prune
            cols.add(col); diag1.add(row - col); diag2.add(row + col)
            placement.append(col)       # choose
            backtrack(row + 1)          # explore
            placement.pop()             # un-choose
            cols.remove(col); diag1.remove(row - col); diag2.remove(row + col)

    backtrack(0)
    return results

solve_n_queens(4)
# [[1, 3, 0, 2], [2, 0, 3, 1]]
```

There are exactly **2** solutions for 4 queens. They are mirror images of each other. For comparison, 5 queens has 10, 6 has 4, 8 has 92, and 3 and 2 have none.

### The picture

The picture shows an empty 4 × 4 grid of dots (`.`). Queens appear as `Q`. Cells tinted *active* are the one currently being tried, cells tinted *bad* are an undo, and cells tinted *found* are the finished solution.

### The cost

```
without pruning     n^n  (or n! with distinct columns)
with pruning        far less in practice; still exponential in the worst case
per check           O(1) with the three sets (O(n) if you scan)
space               O(n)   recursion depth and the three sets
```

N-Queens has no polynomial solution to "list all of them", since the number of answers grows quickly. The complexity for the interviewer is "roughly O(n!) as an upper bound, much better with pruning."

### Reading the diagram

A 4 × 4 grid with every cell showing `.`, no queens yet, no tinted cells. **The board is empty, and every square is safe.** Before the next step, predict where the first queen goes if we try columns from the left, and whether any square in row 1 will be safe afterwards.

### What an interviewer will push on

*"Solve N-Queens."* "Place one queen per row with backtracking. For each row, try each column that isn't attacked, tracked in O(1) with sets for columns, row−col diagonals and row+col diagonals. Recurse to the next row, and remove the queen afterwards. When the row index reaches n, record the board."

*"Why is pruning important here?"* "A conflicting partial placement can never be completed. Detecting it immediately cuts off all the boards beneath it, so the search visits thousands of nodes instead of millions."

> **New words**
> - **Constraint:** a rule that any valid answer must satisfy.
> - **Pruning:** abandoning a partial solution as soon as it breaks a constraint.
> - **Diagonal index:** a number (row − col or row + col) shared by all squares on one diagonal.
> - **Constraint satisfaction problem (CSP):** finding values for variables that satisfy given constraints.
> - **N-Queens:** placing n queens on an n × n board with none attacking another.

### Check yourself

**1. Why must each row contain exactly one queen in a solution?**
Two queens in one row would attack each other, and n queens on n rows leave exactly one per row.

**2. Which two quantities identify the two diagonals through (row, col)?**
`row − col` for one direction and `row + col` for the other.

## 2
### Try row 0, column 0

We start with the first row and try the first column: **(0, 0).**

```
cols = {}        diag1 = {}        diag2 = {}
is (0,0) attacked?  nothing has been placed → no
```

The caption: *"No conflict with the queens above."* We place it.

```
cols = {0}   diag1 = {0}   diag2 = {0}
```

```
  col  0 1 2 3
row 0  Q . . .
row 1  . . . .
row 2  . . . .
row 3  . . . .
```

The picture shows the `Q` at the top-left, tinted active.

### What this queen attacks

A queen at (0,0) attacks every square in its row, in its column and along its down-right diagonal:

```
  col  0 1 2 3
row 0  Q x x x        the whole row
row 1  x x . .        column 0, and the diagonal square (1,1)
row 2  x . x .        column 0, and the diagonal square (2,2)
row 3  x . . x        column 0, and the diagonal square (3,3)
```

In row 1, the squares (1,0) and (1,1) are now unsafe. Columns 2 and 3 are free. In row 2, the unsafe ones are (2,0) and (2,2); columns 1 and 3 are free. We only look at the next row, though, because we place one queen per row.

### The first safe square isn't necessarily right

Greedy placement: put each queen in the first safe column, and carry on. That's exactly what we do, but we **must be ready to take it back**. A queen that's safe now might make a later row impossible. That's the situation in the next few steps. Backtracking is the discipline of making a tentative choice, going on, and undoing it if it leads to a dead end.

### The state of the search

```
call stack:    backtrack(0) is trying col = 0
placement:     [0]
```

The recursion goes one row deeper with each queen. The depth never exceeds n.

### Trace table

```
 step │ action              │ placement  │ result
──────┼─────────────────────┼────────────┼────────────────────────────
  2   │ try (0,0)           │ [0]        │ safe: place it
```

### Reading the diagram

A single `Q` sits at the top-left corner, tinted active; the rest of the board is dots. **The first queen is down.** Work out by hand which squares in row 1 it attacks, and predict which column the search will try first there.

### What an interviewer will push on

*"Which squares does a queen at (r, c) attack?"* "Every square in its row r and column c, and every square (r', c') where r' − c' = r − c or r' + c' = r + c, the two diagonals."

> **New words**
> - **Tentative choice:** a choice made provisionally and undone if it fails.

### Check yourself

**1. After placing a queen at (0,0), which columns in row 1 are free?**
Columns 2 and 3: column 0 is attacked by the column and column 1 by the diagonal.

**2. Why can't we just place each queen in its first safe column and stop?**
That choice may leave a later row with no safe square, so we need to be able to undo it.

## 3
### Row 1: column 2 is safe

Moving to row 1, we try columns in order.

```
col 0:  col 0 is in cols            → attacked, skip
col 1:  row − col = 0 is in diag1   → attacked (the diagonal of the queen at (0,0)), skip
col 2:  cols {0}: no.  diag1 {0}: row−col = -1: no.  diag2 {0}: row+col = 3: no   → SAFE
```

We place a queen at **(1, 2).**

```
cols = {0, 2}   diag1 = {0, -1}   diag2 = {0, 3}
placement = [0, 2]
```

```
  col  0 1 2 3
row 0  Q . . .
row 1  . . Q .
row 2  . . . .
row 3  . . . .
```

### What's attacked now

The queen at (1,2) adds attacks. Row 2's squares:

```
(2,0): column 0 (queen at (0,0))                     ✗
(2,1): diagonal "/" of (1,2): row+col = 3 → (2,1) has 3  ✗
(2,2): column 2 (queen at (1,2))                     ✗   also the "\" diagonal of (0,0)
(2,3): diagonal "\" of (1,2): row−col = −1 → (2,3) has −1 ✗
```

**Every square in row 2 is attacked.** Look again at each:

- (2,0): same column as the queen at (0,0). Attacked
- (2,1): `row + col = 3`, equal to the (1,2) queen's `1 + 2 = 3`: same "/" diagonal. Attacked
- (2,2): same column as (1,2). Attacked
- (2,3): `row − col = −1`, equal to the (1,2) queen's `1 − 2 = −1`: same "\" diagonal. Attacked

So this choice **will fail** in the next row. But the algorithm doesn't know that yet; it finds out by trying the next row and finding it empty.

### A cleverer check: lookahead

A **forward-checking** solver would notice immediately that row 2 has no safe square and prune this choice without even descending. It costs more work per step (checking the remaining rows) but cuts the tree further. For N-Queens, the plain backtracking with O(1) checks is usually enough, and forward checking is the kind of improvement you'd mention to show depth, not write.

### Trace table

```
 step │ action              │ placement  │ result
──────┼─────────────────────┼────────────┼────────────────────────────
  2   │ try (0,0)           │ [0]        │ safe: place it
  3   │ try (1,0)(1,1)(1,2) │ [0, 2]     │ (1,0),(1,1) attacked; (1,2) safe
```

### Reading the diagram

Two queens: one at the top-left, one in row 1 column 2, the latter tinted active. **Row 2 will turn out to have no free square.** Check each square of row 2 against both queens yourself, and predict what the algorithm does in row 2.

### What an interviewer will push on

*"What is forward checking?"* "After a placement, checking that every remaining row still has at least one safe option, and backtracking immediately if one doesn't. It prunes one level earlier at the cost of extra checking."

> **New words**
> - **Forward checking:** testing, right after a choice, whether the remaining decisions still have options.

### Check yourself

**1. Why are (1,0) and (1,1) rejected after the queen at (0,0)?**
(1,0) shares its column, and (1,1) lies on the same down-right diagonal.

**2. Which diagonal does (2,1) share with (1,2)?**
The "/" diagonal: both have row + col = 3.

## 4
### Undo (1, 2): a dead end

The next call, for row 2, tries every column and finds all four attacked (as we worked out). It runs out of columns and **returns without placing anything**.

```
backtrack(2):
    col 0 → attacked
    col 1 → attacked
    col 2 → attacked
    col 3 → attacked
    loop ends, return
```

Control comes back to `backtrack(1)`, just after its recursive call. Now it **un-chooses**:

```
placement.pop()                      placement = [0]
cols.remove(2); diag1.remove(-1); diag2.remove(3)
```

The picture shows the (1,2) square tinted **bad**, with the queen removed:

```
  col  0 1 2 3
row 0  Q . . .
row 1  . . . .       ← (1,2) tinted bad, then cleared
row 2  . . . .
row 3  . . . .
```

The caption: *"That choice leads nowhere. Remove it and try the next column."*

### What backtracking means

This is the moment the technique is named for. The search went down a path, found it blocked, and **backed up one step**, restoring the state to exactly what it was before the choice. The sets `cols`, `diag1` and `diag2` must lose exactly the values added for (1,2). If they didn't, later rows would see "phantom" attacks from a queen that is no longer there.

```
before choosing (1,2):   cols {0}     diag1 {0}      diag2 {0}
after choosing:          cols {0,2}   diag1 {0,-1}   diag2 {0,3}
after undoing:           cols {0}     diag1 {0}      diag2 {0}      ← identical to before
```

### The dead end cost us little

We spent a few checks. Without pruning, we'd have continued blindly: filled row 2 anyway, filled row 3, and found a conflict only at the end. With pruning, the whole subtree below (1,2) was **never built**.

```
boards under [0, 2, *, *]:   4 × 4 = 16 complete boards
actually examined:           0 (the dead end was found at row 2)
```

### Where the loop is

The frame for row 1 had been at `col = 2`. It now continues to `col = 3`, the next column. That's the next step.

### Trace table

```
 step │ action              │ placement  │ result
──────┼─────────────────────┼────────────┼────────────────────────────
  3   │ place (1,2)         │ [0, 2]     │ row 2 has no safe square
  4   │ undo (1,2)          │ [0]        │ back to the state of step 2
```

### Reading the diagram

The square at row 1, column 2 is tinted bad (the failed choice), and the board shows only the first queen, back at the top-left. **The undo restored the board exactly.** Predict the next column row 1 will try, and whether it will survive.

### What an interviewer will push on

*"What exactly must be undone when you remove a queen?"* "The queen from the placement list, and its column and both diagonal indices from the three sets. After the undo, all the state must equal what it was before the placement."

*"What does a dead end look like in the code?"* "A call whose loop finds no safe column and returns without recursing. The caller then undoes its own choice and tries its next option."

> **New words**
> - **Dead end:** a partial solution that cannot be extended to a full one.
> - **Phantom attack:** a stale constraint left behind by a missing undo.

### Check yourself

**1. What made row 2 a dead end after queens at (0,0) and (1,2)?**
All four of its squares were attacked: by a column, a diagonal or both.

**2. After undoing (1,2), what are `cols`, `diag1` and `diag2`?**
`{0}`, `{0}` and `{0}`, as before the choice.

## 5
### Row 1: column 3

The frame for row 1 continues its loop at `col = 3`.

```
(1,3): cols {0}: 3 not in.  diag1 {0}: row−col = -2, not in.  diag2 {0}: row+col = 4, not in.   → SAFE
```

Place a queen at **(1, 3).**

```
cols = {0, 3}   diag1 = {0, -2}   diag2 = {0, 4}
placement = [0, 3]
```

```
  col  0 1 2 3
row 0  Q . . .
row 1  . . . Q
row 2  . . . .
row 3  . . . .
```

### Row 2 options this time

```
(2,0): column 0 is taken                              ✗
(2,1): cols no; row−col = 1 no; row+col = 3 no        ✓  SAFE
(2,2): row−col = 0 is in diag1 (the (0,0) diagonal)   ✗
(2,3): column 3 is taken                              ✗
```

Only **(2, 1)** is safe. This time, there's an option, so the search continues.

### Why the earlier column was worse

Both (1,2) and (1,3) were safe for row 1. The first (1,2) killed row 2 entirely, the second leaves one option. The algorithm cannot tell in advance which is better. It simply tries them **in order** and lets the dead ends reveal themselves. That's the cost of backtracking: some wasted work, but a guarantee of finding a solution if one exists.

### The search order and completeness

Because the loop goes through **every** column in each row, and the recursion goes through every consistent row-by-row prefix, the search is **exhaustive**: nothing valid is skipped. So:

- If a solution exists, we will find it
- If none exists, we'll visit every consistent prefix and report none (as for n = 2 or 3)
- Collecting all solutions just means "do not stop at the first"

For "find any one solution", return as soon as one is found:

```python
def backtrack(row):
    if row == n:
        return True
    for col in range(n):
        if attacked(row, col):
            continue
        place(row, col)
        if backtrack(row + 1):
            return True                # stop the whole search
        remove(row, col)
    return False
```

Returning a boolean up the chain lets the search stop at the first solution, which is a big saving for "find one" (for n = 8 you reach the first answer after only a few hundred placements).

### Trace table

```
 step │ action              │ placement  │ result
──────┼─────────────────────┼────────────┼────────────────────────────
  4   │ undo (1,2)          │ [0]        │ back to one queen
  5   │ try (1,3)           │ [0, 3]     │ safe: place it
```

### Reading the diagram

Queens at the top-left and at row 1, column 3 (tinted active). **This time row 2 has a safe square.** Find it yourself: which single column of row 2 is neither attacked by a column nor by a diagonal?

### What an interviewer will push on

*"How do you stop after finding one solution?"* "Make the recursive function return a boolean. If a recursive call returns True, return True immediately without undoing, so the whole stack unwinds. If the loop ends, return False."

> **New words**
> - **Exhaustive search:** trying every possibility, guaranteeing completeness.

### Check yourself

**1. Which squares of row 2 are safe with queens at (0,0) and (1,3)?**
Only (2,1).

**2. Why does backtracking guarantee finding a solution if one exists?**
It explores every consistent partial placement, so no valid arrangement is skipped.

## 6
### Row 2: column 1

The next call, for row 2, finds **(2, 1)** safe (as computed) and places a queen there.

```
cols = {0, 3, 1}   diag1 = {0, -2, 1}   diag2 = {0, 4, 3}
placement = [0, 3, 1]
```

```
  col  0 1 2 3
row 0  Q . . .
row 1  . . . Q
row 2  . Q . .
row 3  . . . .
```

### Will row 3 work?

Check each column of the last row against the three queens:

```
(3,0): column 0 is taken (queen at (0,0))                     ✗
(3,1): column 1 is taken (queen at (2,1))                     ✗
(3,2): row+col = 5? diag2 = {0,4,3}: 5 is not in.  row−col = 1: diag1 = {0,-2,1}: 1 IS in.   ✗
(3,3): column 3 is taken (queen at (1,3))                     ✗
```

To be precise about (3,2): `row − col = 3 − 2 = 1`, and the queen at (2,1) has `2 − 1 = 1`: the same "\" diagonal. So (3,2) is attacked by the queen directly above-left of it.

**Row 3 has no safe square.** Another dead end, one level deeper this time.

### Depth of the dead end

The deeper we get before failing, the more work was wasted. Here we got to 3 queens before failing. That's the reason **ordering** matters in harder CSPs: choose the most constrained variable first (the row with the fewest options). For N-Queens, a standard heuristic is to place queens starting from the middle columns, but for 4 or 8 it doesn't matter.

### Why the sets pay off

At row 3 we did four checks. Each took three set look-ups, so 12 operations, constant per check. Scanning the board for attackers would have taken O(n) each, 4 squares × up to 3 queens × 3 line tests. For n = 8 or n = 12 (the larger interview sizes), the difference between O(1) and O(n) per check is a large constant factor over millions of checks.

### Trace table

```
 step │ action              │ placement  │ result
──────┼─────────────────────┼────────────┼────────────────────────────
  5   │ try (1,3)           │ [0, 3]     │ safe: place it
  6   │ try (2,1)           │ [0, 3, 1]  │ safe; but row 3 will have no square
```

### Reading the diagram

Three queens: (0,0), (1,3) and (2,1) (the last tinted active). **Row 3 is going to fail.** Check each square of row 3 against the queens by hand, and name the rule that rejects each one.

### What an interviewer will push on

*"Why use sets for the attacked lines instead of scanning the board?"* "A set lookup is O(1), while scanning for attackers costs O(n) per candidate. Over millions of candidate checks that is a big saving."

*"Would the order in which you pick rows or columns matter?"* "Yes, for harder problems. Choosing the most constrained variable first, the one with the fewest options, finds dead ends sooner and shrinks the tree."

> **New words**
> - **Most-constrained-first (MRV):** choosing the variable with the fewest remaining options next.

### Check yourself

**1. Why is (3,2) attacked after queens at (0,0), (1,3) and (2,1)?**
It shares the "\" diagonal with (2,1): both have row − col = 1.

**2. How many set lookups does one square check take?**
Three: columns, row−col diagonals and row+col diagonals.

## 7
### Undo (2, 1): row 3 had no option

`backtrack(3)` tried all columns, found each attacked, and returned. Now `backtrack(2)` un-chooses its queen:

```
placement.pop()                         placement = [0, 3]
cols.remove(1); diag1.remove(1); diag2.remove(3)
```

The picture shows (2,1) tinted bad, and the queen removed:

```
  col  0 1 2 3
row 0  Q . . .
row 1  . . . Q
row 2  . . . .       ← (2,1) tinted bad
row 3  . . . .
```

### Row 2's other columns

The frame for row 2 was at `col = 1`; its loop continues with `col = 2` and `col = 3`:

```
(2,2): row−col = 0 is in diag1 (the (0,0) queen's diagonal)    ✗
(2,3): column 3 is taken by (1,3)                              ✗
```

Neither works (as computed earlier). So **row 2 is exhausted** with queens at (0,0) and (1,3). The call for row 2 returns without success.

### The failure propagates upward

Because row 2 has no remaining option, row 1's choice of column 3 is also a dead end. Dead ends **chain**: a row with no safe column makes the row above try its next column, and if that one has no more columns either, it too fails and passes the failure up. This is the cascade in the next step.

```
row 3:  no safe column  →  return   (row 2 undoes (2,1))
row 2:  no more columns →  return   (row 1 undoes (1,3))
row 1:  no more columns →  return   (row 0 undoes (0,0))
```

### How many dead ends in total?

For 4 queens, the whole search tree has a few dozen nodes. The first solution appears after only a few dozen placements. For 8 queens, the whole search for all 92 solutions visits a few thousand nodes, compared with 40,320 permutations and 16.7 million raw column choices. The pruned search is **dramatically** faster, and the gap widens as n grows.

```
n     nⁿ brute force          permutations n!    backtracking
4     256                     24                 a few dozen nodes
8     16,777,216              40,320             a few thousand nodes
12    8.9 × 10¹²              4.8 × 10⁸          under a million nodes
```

### Trace table

```
 step │ action              │ placement  │ result
──────┼─────────────────────┼────────────┼────────────────────────────
  6   │ try (2,1)           │ [0, 3, 1]  │ row 3 has no safe square
  7   │ undo (2,1)          │ [0, 3]     │ (2,2),(2,3) also attacked: row 2 is exhausted
```

### Reading the diagram

Only the queens at (0,0) and (1,3) remain, with the square (2,1) tinted bad. **Row 2 has now run out of options.** Predict what happens next: which undo is the next one, and what that means for the queen in row 1.

### What an interviewer will push on

*"What happens when a deeper row fails?"* "Its call returns with nothing placed. The caller undoes its own queen and tries its next column. If that caller has no more columns, it too returns, so the failure unwinds up the stack until some row still has an untried safe column."

> **New words**
> - **Cascade:** a failure that propagates upward through several levels.

### Check yourself

**1. Why does row 2 have no working option with queens at (0,0) and (1,3)?**
(2,0) shares column 0, (2,2) lies on the (0,0) diagonal and (2,3) shares column 3. The one safe square, (2,1), was tried and left row 3 with no option.

**2. What does a failure at row k do to row k − 1?**
Row k − 1 undoes its queen and tries its next column.

## 8
### Undo (1, 3): row 1 is exhausted

Row 1's frame un-chooses its queen at (1,3):

```
placement.pop()                       placement = [0]
cols.remove(3); diag1.remove(-2); diag2.remove(4)
```

The picture shows (1,3) tinted bad, with only the first queen left on the board.

### Row 1 has no more columns

It had tried columns 0, 1, 2 and 3: 0 and 1 attacked, 2 a dead end, 3 a dead end. **The loop is finished.** Row 1 returns with failure. That means: *with a queen at (0,0), there is no solution.*

```
queen at (0,0):
    row 1 col 2  →  row 2 impossible
    row 1 col 3  →  row 3 impossible (after (2,1)), row 2 otherwise impossible
    → NO solution begins with a queen in the top-left corner
```

That's a **proof** by exhaustion, and a genuine insight: for 4 queens, the corner is a bad start. Backtracking has just *proved* it by searching, and in doing so it has eliminated one quarter of the top-level options.

### The cascade up

Row 0's frame now un-chooses (0,0):

```
placement.pop()                       placement = []
cols.remove(0); diag1.remove(0); diag2.remove(0)
```

```
  col  0 1 2 3
row 0  . . . .       ← (0,0) tinted bad, now cleared
row 1  . . . .
row 2  . . . .
row 3  . . . .
```

The board is empty again, as at the start. All of the state sets are empty.

### Symmetry could save half the work

The 4-queens board has mirror symmetry: any solution has a mirror image (flip left to right). So if we only search first-row columns 0 and 1 (the left half), and mirror the answers, we cover everything. For n = 8, that halves the work. A neat detail to mention in an interview, though plain backtracking is what most people write.

```
solutions with the first queen in col c  ↔  mirror: first queen in col n−1−c
```

For 4 queens: the solutions are `[1,3,0,2]` and `[2,0,3,1]`: mirror images, one starting in column 1 and the other in column 2.

### Trace table

```
 step │ action              │ placement  │ result
──────┼─────────────────────┼────────────┼────────────────────────────
  7   │ undo (2,1)          │ [0, 3]     │ row 2 exhausted
  8   │ undo (1,3)          │ [0]        │ row 1 exhausted
  9   │ undo (0,0)          │ []         │ no solution starts with (0,0)
```

### Reading the diagram

Step 8's picture shows (1,3) tinted bad with just the first queen left. The next step (9) shows the whole board empty, with (0,0) tinted bad. **Every placement beginning with a queen at (0,0) has been proved impossible.** Predict the first column row 0 will try next, and whether the board has a mirror-image solution.

### What an interviewer will push on

*"What does an exhausted loop tell you?"* "That the choices made above it can't be completed, so the caller must undo and try something else. If the topmost call is exhausted, there is no solution at all."

*"How could symmetry reduce the work?"* "Boards come in mirror pairs, so I'd search only half the first-row columns and reflect each solution, roughly halving the time."

> **New words**
> - **Proof by exhaustion:** showing something is impossible by trying all cases.
> - **Symmetry:** transformations (such as mirroring) that map solutions to solutions.

### Check yourself

**1. What has the search proved after returning from (0,0)?**
That no valid placement of 4 queens has a queen at the top-left corner.

**2. How are the two 4-queens solutions related?**
They are mirror images of each other.

## 9
### Row 0, column 0 is cleared

The picture for this step shows the board with (0,0) tinted bad and **no queens**:

```
  col  0 1 2 3
row 0  . . . .
row 1  . . . .
row 2  . . . .
row 3  . . . .
```

The caption: *"That choice leads nowhere. Remove it and try the next column."*

### What we have so far

```
work done:
   explored the subtree under (0,0) entirely
   found no solution there
state:
   cols = {}   diag1 = {}   diag2 = {}   placement = []
```

Row 0's loop now moves to `col = 1`. We start a fresh subtree, with all the earlier knowledge discarded (except through the code's progress).

### A deliberate pause: what did all that cost?

Count the placements tried in the (0,0) subtree: (0,0), (1,2), (1,3), (2,1): four queens placed, four removed, plus the rejected squares. The search tree for the first column is small, perhaps a dozen checks. That's the whole price of proving the corner doesn't work.

### Memoising dead ends?

Could we remember that "queens at (0,0), (1,3) lead nowhere" and skip it if it comes up again? In N-Queens, a partial state is determined by *which* squares are placed, and the same partial board is never reached twice by this row-by-row ordering. So there's nothing to cache. By contrast, in problems where different paths lead to the **same sub-problem** (like the word-break or coin-change problems), caching the dead ends gives **dynamic programming**. A useful distinction:

```
backtracking:  each path reaches a distinct state   →  no caching helps
DP:            different paths reach the same state →  cache the result
```

That's the bridge to the dynamic-programming module.

### Trace table

```
 step │ action              │ placement  │ result
──────┼─────────────────────┼────────────┼────────────────────────────
  9   │ undo (0,0)          │ []         │ board empty; try column 1 next
```

### Reading the diagram

The board is entirely empty, with (0,0) highlighted as bad. **Nothing remains from the first attempt.** Predict the first queen's next square, and whether the algorithm is more likely to succeed with it, given the symmetry noted before.

### What an interviewer will push on

*"When does backtracking become dynamic programming?"* "When different partial choices lead to the same remaining sub-problem. Then I can cache its answer by a state key and avoid re-searching it. In N-Queens each partial board is distinct, so caching wouldn't help."

> **New words**
> - **Memoisation:** caching results of sub-problems so they are computed once.

### Check yourself

**1. What is the state after row 0 undoes its queen?**
All the sets are empty and the placement is empty: the initial state.

**2. When would caching dead ends help?**
When different paths reach the same remaining sub-problem, as in DP problems.

## 10
### Row 0, column 1

Row 0's loop now tries `col = 1`. The state is empty, so **(0, 1)** is safe.

```
cols = {1}   diag1 = {-1}   diag2 = {1}
placement = [1]
```

```
  col  0 1 2 3
row 0  . Q . .
row 1  . . . .
row 2  . . . .
row 3  . . . .
```

### Row 1's options

```
(1,0): row+col = 1 is in diag2 (the "/" diagonal of (0,1))     ✗
(1,1): column 1 is taken                                       ✗
(1,2): row−col = -1 is in diag1 (the "\" diagonal of (0,1))    ✗
(1,3): cols no; row−col = -2 no; row+col = 4 no                ✓  SAFE
```

Only **(1,3)** works. That's next.

### Why this start is promising

The queen in column 1 of the top row attacks diagonally into row 1's columns 0 and 2, and by column into column 1, leaving just column 3 in row 1. A solution must go through it if one exists with (0,1). Each choice drastically narrows what follows: this "forced move" pattern is typical of constrained problems, and is exactly why pruning works so well.

### Forced moves and propagation

When a row has exactly one safe square, a smart solver places it without trying anything else. More generally, **constraint propagation** (as in Sudoku solvers) repeatedly applies such forced moves before guessing. A Sudoku solver, for instance, fills in every cell that has only one possible digit, and only when none remains does it guess and backtrack. That combination, **propagate, then guess**, is how real solvers handle large puzzles.

### A look at Sudoku

The same template solves Sudoku:

```
choose:    for the first empty cell, try each digit 1–9 not already in its row, column or box
explore:   recurse to the next empty cell
un-choose: clear the cell
```

with three tracked sets (digits used per row, column and 3 × 3 box), mirroring the three sets of N-Queens. A plain version solves most puzzles in well under a second. Trying the **most constrained empty cell first** (fewest candidate digits) makes even the hard ones instant.

### Trace table

```
 step │ action              │ placement  │ result
──────┼─────────────────────┼────────────┼────────────────────────────
  9   │ undo (0,0)          │ []         │ board empty
 10   │ try (0,1)           │ [1]        │ safe; row 1 has a single option, column 3
```

### Reading the diagram

One queen sits in row 0 at column 1, tinted active. **Three of row 1's four squares are attacked.** Mark each of the three and name the line that attacks it, then predict the one square left.

### What an interviewer will push on

*"How would you solve Sudoku?"* "With the same backtracking: find an empty cell, try each digit not already in its row, column or box (tracked in sets), recurse, and clear the cell on failure. Choosing the cell with the fewest candidates first prunes dramatically."

*"What is constraint propagation?"* "Applying forced deductions, such as a cell with only one possible value, before making any guess, so the search needs far fewer guesses and dead ends."

> **New words**
> - **Constraint propagation:** using the rules to deduce forced choices before guessing.
> - **Forced move:** a choice that is the only legal option.

### Check yourself

**1. Which row 1 squares does the queen at (0,1) attack?**
(1,0) on the "/" diagonal, (1,1) on the column and (1,2) on the "\" diagonal.

**2. What are the three sets in a Sudoku solver?**
Digits used in each row, in each column and in each 3 × 3 box.

## 11
### Row 1, column 3

The call for row 1 places **(1, 3)**, the only safe square.

```
cols = {1, 3}   diag1 = {-1, -2}   diag2 = {1, 4}
placement = [1, 3]
```

```
  col  0 1 2 3
row 0  . Q . .
row 1  . . . Q
row 2  . . . .
row 3  . . . .
```

### Row 2's options

```
(2,0): cols no; row−col = 2 no; row+col = 2 no                 ✓  SAFE
(2,1): column 1 is taken                                       ✗
(2,2): row−col = 0 no; row+col = 4 is in diag2 (the "/" diagonal of (1,3))   ✗
(2,3): column 3 is taken                                       ✗
```

Only **(2, 0)** is safe: it's the only free column (0 and 2 are free; 2 is on a diagonal of the queen at (1,3)).

### The shape of a solution emerging

We have queens at columns 1 and 3 for rows 0 and 1. Rows 2 and 3 have columns 0 and 2 left. A solution needs (2,0) with (3,2), or (2,2) with (3,0). Row 2 col 2 is attacked, so it must be (2,0) and (3,2). That's what the next steps do, and it's the solution `[1, 3, 0, 2]`.

### Each column once: a permutation view

A solution has all four queens in **different columns**, so a solution is a permutation of the columns `0..3`: the lesson on permutations. N-Queens is permutations with extra rules: the diagonals. In the previous lesson we noted that "if a rule restricts arrangements, check it as you add each element and prune". N-Queens is the classic example: **permutations of columns, pruned by the two diagonal rules.** The solution `[1, 3, 0, 2]` is the permutation placing row 0's queen in column 1, row 1's in 3, row 2's in 0 and row 3's in 2.

### Trace table

```
 step │ action              │ placement  │ result
──────┼─────────────────────┼────────────┼────────────────────────────
 10   │ try (0,1)           │ [1]        │ safe
 11   │ try (1,3)           │ [1, 3]     │ the only safe square in row 1
```

### Reading the diagram

Two queens now: row 0 at column 1 and row 1 at column 3 (the latter tinted active). **Row 2 will have a single safe square.** Find it, and then work out what row 3 must be.

### What an interviewer will push on

*"How is N-Queens related to permutations?"* "A valid placement uses a different column in each row, so it's a permutation of the columns. The extra constraint is the diagonals, which I check as I add each queen to prune the permutation tree."

> **New words**
> - **Permutation with constraints:** an arrangement that also satisfies extra rules.

### Check yourself

**1. Which row 2 squares are free of attack with queens at (0,1) and (1,3)?**
Only (2,0).

**2. What kind of object is the solution `[1, 3, 0, 2]`?**
A permutation of the columns, with the diagonal constraints satisfied.

## 12
### Row 2, column 0

The call for row 2 places **(2, 0).**

```
cols = {1, 3, 0}   diag1 = {-1, -2, 2}   diag2 = {1, 4, 2}
placement = [1, 3, 0]
```

```
  col  0 1 2 3
row 0  . Q . .
row 1  . . . Q
row 2  Q . . .
row 3  . . . .
```

### Row 3's options

```
(3,0): column 0 is taken                                           ✗
(3,1): column 1 is taken                                           ✗
(3,2): cols no (2 is free); row−col = 1 not in {-1,-2,2}; row+col = 5 not in {1,4,2}   ✓  SAFE
(3,3): column 3 is taken                                           ✗
```

**(3, 2)** is the only free square, and it passes all three tests. This is the last row.

### Verifying (3,2) by eye

The queen at (3,2) must not attack, nor be attacked by, any other:

```
vs (0,1): different column (2 vs 1); row diff 3, col diff 1 → not diagonal ✓
vs (1,3): different column; row diff 2, col diff 1 → not diagonal ✓
vs (2,0): different column; row diff 1, col diff 2 → not diagonal ✓
```

Two queens are on a diagonal exactly when the row difference equals the column difference (in absolute value). In none of these three pairs are they equal. **A knight-move apart, rather than a diagonal.**

### The test that doesn't need the sets

An equivalent check: queens at (r1, c1) and (r2, c2) attack diagonally if `abs(r1 - r2) == abs(c1 - c2)`. For checking a *finished* board, a short validator is handy for tests:

```python
def valid(placement):
    n = len(placement)
    for r1 in range(n):
        for r2 in range(r1 + 1, n):
            c1, c2 = placement[r1], placement[r2]
            if c1 == c2 or abs(c1 - c2) == r2 - r1:
                return False
    return True

valid([1, 3, 0, 2])      # True
valid([0, 2, 1, 3])      # False
```

Use it to test the solver on small n against known counts: n = 4 → 2, n = 5 → 10, n = 6 → 4, n = 7 → 40, n = 8 → 92.

### Trace table

```
 step │ action              │ placement     │ result
──────┼─────────────────────┼───────────────┼────────────────────────────
 11   │ try (1,3)           │ [1, 3]        │ forced
 12   │ try (2,0)           │ [1, 3, 0]     │ forced; row 3's single square is (3,2)
```

### Reading the diagram

Three queens: (0,1), (1,3) and (2,0), the last tinted active. **Only the last row remains**, and one square is open. Predict which one, and check it against all three queens using the "equal row and column difference" test.

### What an interviewer will push on

*"How would you test your N-Queens solver?"* "Compare the number of solutions with the known values (2 for n = 4, 10 for n = 5, 92 for n = 8), and run a validator that checks that no two queens share a column or have equal row and column differences."

> **New words**
> - **Validator:** a function that checks a candidate answer against the rules.

### Check yourself

**1. Why is (3,2) safe?**
Its column is unused, and its row and column differences from the other three queens are never equal.

**2. What are the known counts for n = 4, 5, 6, 8?**
2, 10, 4 and 92.

## 13
### Row 3, column 2: solved

The call for row 3 places **(3, 2).**

```
placement = [1, 3, 0, 2]
```

```
  col  0 1 2 3
row 0  . Q . .
row 1  . . . Q
row 2  Q . . .
row 3  . . Q .
```

Then `backtrack(4)` is called with `row == n`, which is the base case: record the placement.

```
results = [ [1, 3, 0, 2] ]
```

The picture shows (3,2) tinted active, with all four queens down.

### The base case

```python
if row == n:
    results.append(placement[:])
    return
```

Reaching `row == n` means **every row has a queen, and each placement passed the check when it was made**. No final validation is needed: the pruning guaranteed validity step by step. That's an elegant property: **correctness is maintained as an invariant, not checked at the end.**

### Turning the placement into a board

For output, a placement `[1, 3, 0, 2]` is converted into strings of `.` and `Q`:

```python
def to_board(placement):
    n = len(placement)
    return ["." * c + "Q" + "." * (n - c - 1) for c in placement]

to_board([1, 3, 0, 2])
# ['.Q..', '...Q', 'Q...', '..Q.']
```

LeetCode's "N-Queens" asks for exactly this format.

### Finding the other solution

If we were collecting **all** solutions, the search would continue: undo (3,2), undo (2,0), ... and eventually try (0,2), finding `[2, 0, 3, 1]`, the mirror image. Then (0,3), which fails like (0,0). The total is two solutions. For "find one", we stop here.

### Trace table

```
 step │ action              │ placement     │ result
──────┼─────────────────────┼───────────────┼────────────────────────────
 12   │ try (2,0)           │ [1, 3, 0]     │ forced
 13   │ try (3,2)           │ [1, 3, 0, 2]  │ row == n: SOLUTION
```

### Reading the diagram

Four queens: (0,1), (1,3), (2,0) and (3,2), the last one tinted active. **The board is full.** Verify the solution once more yourself: one queen per row and column, and no two sharing a diagonal. Then say what the next step will highlight.

### What an interviewer will push on

*"Why don't you need to validate the board when you reach row n?"* "Every queen was checked against all earlier ones when it was placed. So any complete placement already satisfies the constraints: the invariant held at every step."

*"Return the boards in the usual format."* "Convert each column index c in the placement into a string of n characters with a Q at position c and dots elsewhere."

> **New words**
> - **Invariant maintained incrementally:** a property guaranteed at each step so that no final check is needed.

### Check yourself

**1. What is the base case of the N-Queens recursion?**
`row == n`: every row has a queen, and each was placed safely.

**2. Which board does `[1, 3, 0, 2]` correspond to?**
`.Q..`, `...Q`, `Q...`, `..Q.`.

## 14
### Solved: a valid placement

The final picture shows the finished board, with all four queens tinted **found**:

```
  col  0 1 2 3
row 0  . Q . .
row 1  . . . Q
row 2  Q . . .
row 3  . . Q .
```

The caption: *"Pruning skipped most of the 256 column combinations."*

### How much did pruning save?

Count the nodes examined to find this first solution. The placements made, in order:

```
(0,0) (1,2) (1,3) (2,1)                       4 placements, in the dead (0,0) subtree
(0,1) (1,3) (2,0) (3,2)                       4 placements, reaching the solution
```

Eight placements, plus the rejected squares (about 20 checks). Compare with **256** column combinations for brute force, or 24 for permutations of columns. For 8 queens the saving is far larger: a few hundred placements for the first solution, against 16.7 million raw combinations.

```
brute force, all columns:       256 boards, each checked
permutations of columns:        24 boards, each checked
backtracking with pruning:      8 placements, ~20 square checks
```

### Marking and unmarking cells: the grid pattern

N-Queens is one case of a wide family: **grid search with marking.** Another well-known one is **Word Search**: *given a grid of letters, does a word appear by moving to adjacent cells without reusing a cell?*

```python
def exist(board, word):
    rows, cols = len(board), len(board[0])
    def dfs(r, c, k):
        if k == len(word):
            return True
        if not (0 <= r < rows and 0 <= c < cols) or board[r][c] != word[k]:
            return False
        saved = board[r][c]
        board[r][c] = "#"                       # mark: used on this path
        found = (dfs(r+1, c, k+1) or dfs(r-1, c, k+1) or
                 dfs(r, c+1, k+1) or dfs(r, c-1, k+1))
        board[r][c] = saved                     # unmark: restore
        return found
    return any(dfs(r, c, 0) for r in range(rows) for c in range(cols))
```

The three beats appear again: mark the cell (choose), recurse to the neighbours (explore), restore the cell (un-choose). Marking in the grid itself saves a `visited` set.

This differs from the BFS/DFS flood fill from the graph lesson in one way: in flood fill, a visited cell **stays** marked (it's visited forever). In backtracking search, the mark is **removed** on the way back, because the cell may legitimately be used on a different path.

```
flood fill (count islands):     mark, never unmark    →  O(cells)
path search (word search):      mark, then unmark     →  exponential worst case
```

### Making constraint checks O(1)

The pattern in this lesson: **replace a scan with a lookup** by maintaining auxiliary structures that mirror the partial solution.

| Problem | Constraint | O(1) structure |
|---|---|---|
| N-Queens | No shared column or diagonal | Three sets |
| Sudoku | No repeated digit in a row, column or box | A set per row, column and box |
| Word Search | Don't reuse a cell on a path | Mark in the grid |
| Combination sum | Running total ≤ target | A running integer |
| Permutations | Element not already used | A boolean array |

Whenever the constraint check looks like a loop over the partial solution, ask what small summary could answer it instantly, and keep that summary updated with the choose and undo.

### A pruning checklist

1. **Check constraints when you choose**, not when you finish
2. **Order choices** so failures show up early (most constrained first)
3. **Bound the branch**: if the best the branch can achieve can't beat the best known, cut it off (branch and bound)
4. **Skip symmetric or duplicate branches** (sort and skip equal values; use mirror symmetry)
5. **Cache repeated sub-problems** if different paths reach the same state: that's DP

### The whole answer, in one minute

> "I'd place one queen per row with backtracking. For each row I try each column, but I reject a square immediately if it's attacked: I track used columns and the two diagonals, row minus column and row plus column, in sets, so the check is O(1). If the square is safe I place the queen, recurse to the next row, and remove the queen and its set entries afterwards. If a row has no safe column, the call returns and the previous row tries its next column. When the row index reaches n, I record the placement. Pruning means I never build most of the boards that brute force would: for 8 queens, thousands of nodes, not millions. The worst case is still exponential, roughly O(n!)."

### Reading the diagram

Four queens at (0,1), (1,3), (2,0) and (3,2), all tinted found: the finished solution. **No two share a row, a column or a diagonal.** Say why the first attempt, beginning with a queen in the corner, had to fail, and what the mirror-image solution looks like.

### What an interviewer will push on

*"What's the complexity of N-Queens?"* "Exponential: an upper bound of O(n!), since columns are distinct, but pruning makes the real number of nodes far smaller. Each check is O(1) with the three sets, and space is O(n)."

*"What is the difference between marking in flood fill and marking in backtracking?"* "In flood fill a visited cell stays marked, since I only want to visit each once. In backtracking search the mark is removed on return, because the cell can be used on another path."

*"How would you speed this up for large n?"* "Bitmasks for the column and diagonal sets, so each check is a bit operation, plus symmetry to search only half the first row. And the most-constrained-first order for harder puzzles such as Sudoku."

> **New words**
> - **Branch and bound:** pruning a branch whose best possible result can't beat the best answer found so far.
> - **Mark / unmark:** setting a temporary flag on a cell while it's on the current path, and clearing it on return.
> - **Auxiliary structure:** extra data kept in step with the search to make checks fast.

### Check yourself

**1. How many placements did the search make before reaching the first solution?**
Eight: four in the (0,0) subtree, which failed, and four in the successful (0,1) branch.

**2. What's the difference between marking in flood fill and in word search?**
Flood fill never unmarks. Word search unmarks on return, since the cell may be used on other paths.

**3. Name three pruning ideas besides checking constraints early.**
Order choices most-constrained first, skip duplicate or symmetric branches, and cut a branch that can't beat the best answer so far.
