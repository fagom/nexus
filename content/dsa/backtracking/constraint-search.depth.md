## Real costs and memory

Worst case stays exponential; pruning and choosing the most constrained variable first change practical running time enormously. Undo state exactly on the way back.

## Where it is used

Timetabling, configuration and dependency resolution. Real systems usually call a SAT or constraint solver, with a timeout.

## A worked example

```python
def queens(n):
    cols, diag, anti, pos, out = set(), set(), set(), [], []
    def place(r):
        if r == n:
            out.append(pos[:]); return
        for c in range(n):
            if c in cols or r - c in diag or r + c in anti:
                continue
            cols.add(c); diag.add(r - c); anti.add(r + c); pos.append(c)
            place(r + 1)
            cols.remove(c); diag.remove(r - c); anti.remove(r + c); pos.pop()
    place(0)
    return out
```

There are 2 solutions for n = 4 and 92 for n = 8. Cells on one diagonal share `r − c`, and on the other `r + c`, so each attack test is three set lookups.

Word search has the same skeleton on a grid: mark the cell, try four neighbours, unmark. Sudoku chooses an empty cell, tries the digits allowed by its row, column and box, and undoes on failure.

## Making it fast

- Check constraints before recursing, not after.
- Choose the most constrained variable first: the Sudoku cell with fewest candidates.
- Order values so likely successes come first when one solution is enough.
- Use bitmasks for the sets.
- Exploit symmetry and halve the first row.
- Prune when the remaining items cannot possibly reach the goal.

## Common mistakes

- Not restoring state on every exit path, including early returns.
- Scanning the whole board for each check.
- Continuing to search after the first solution when only one is wanted.
- Marking visited cells and forgetting to restore them, so other paths are blocked.
- Copying the whole board at each step, when undo is enough.

## What interviewers probe

Name the variables, their possible values and the constraints. Then give an upper bound, such as O(n!) for queens or O(rows × cols × 4 × 3^(L−1)) for word search, and describe the pruning that makes it practical. Say when a specialised tool is better: real scheduling problems go to a constraint or integer-programming solver, which adds propagation and learning from failures.

## Check yourself

**Why is one queen per row a safe assumption?** Two queens in a row attack each other, and n queens in n rows must then be one each.

**How is backtracking different from brute force?** It abandons a partial assignment as soon as it cannot succeed, skipping everything that would extend it.

## Practice problems

1. **Generate parentheses.** Constraints on counts prune every invalid prefix.
2. **N-queens** and counting solutions.
3. **Sudoku solver.** Keep a set for each row, column and box, and choose the emptiest cell.
4. **Word search** on a grid with in-place marking.
5. **Restore IP addresses.** Four parts, each 0 to 255 with no leading zero.
6. **Partition into k equal subsets.** Sort descending, place each number into a bucket and skip buckets with the same total.
7. **Graph colouring** with m colours.

Problem 6 shows how much symmetry matters: without skipping identical buckets, the search repeats every arrangement k! times.

Start each by writing the three functions in words: is this choice legal, apply it, undo it. Keeping apply and undo next to each other in the code prevents most state bugs.

Test instances with no solution, since that is where the whole tree is explored and slowness shows. For the grid search, use a board of repeated letters and a word that almost matches. Report both the theoretical bound and how many nodes your pruned search actually visits.

## Before you move on

Solve the 4 × 4 board on paper once, marking attacked squares after each queen. You will see how quickly rows run out of legal columns, which is the whole argument for checking early.

Then say what you would change to return a single solution, and what you would change to only count them: return true and stop in the first case, keep a counter instead of copying the board in the second.

## In one minute

Build a solution one decision at a time, reject a choice as soon as it breaks a rule, and undo it before trying the next.
