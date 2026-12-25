---
title: Four queens, no quarrel
level: advanced
minutes: 11
summary: "Place queens so that none threatens another. You put one down, and if there's no going on, you take it back. The question of whether a square is free has to be answered in one step."
outcomes:
  - Search with constraints, and undo cleanly
  - Check rules in O(1) with sets
  - Search for a path in a grid without using a cell twice
  - Choose the order in such a way that less has to be tried
key_points:
  - One queen per row. That alone excludes most.
  - Column, row minus column and row plus column. Three sets are enough for the check.
  - Mark on entering, erase on leaving.
  - Begin where there are the fewest options.
references:
  - {kind: article, title: "Solving Every Sudoku Puzzle", url: "https://norvig.com/sudoku.html", source: Peter Norvig, minutes: 25, why: "Shows in 100 lines how much is gained by a clever order and thinking ahead."}
  - {kind: article, title: "Eight queens puzzle", url: "https://en.wikipedia.org/wiki/Eight_queens_puzzle", source: Wikipedia, minutes: 10, why: "History, numbers of solutions and other methods."}
  - {kind: paper, title: "Algorithms, chapter 2: Backtracking", url: "https://jeffe.cs.illinois.edu/teaching/algorithms/book/02-backtracking.pdf", source: Jeff Erickson, minutes: 45, why: "Begins with exactly this puzzle."}
interview:
  - q: N-Queens. How do you check in O(1) whether a square is attacked?
    level: advanced
    a: "I put one queen per row, so rows never collide. For the rest three sets. The columns, and both kinds of diagonals. On one, row minus column is constant, on the other row plus column. When placing I add three values, when taking back I remove them. Without this I'd have to compare with all the queens so far, O(n) per square. With bitmasks it gets quicker still, because I get all the free columns at once."
  - q: Word search in a grid. What does it cost, and where do you prune?
    level: intermediate
    a: "From each cell at most 4 directions at first and then 3, since I don't go back, so roughly cells times 3 to the word length. I prune immediately if the letter doesn't match. Beforehand I can check whether all letters occur often enough in the grid. And I can start from the end of the word if its last letter is rarer than the first. For many words at the same time, I build a trie."
---
A queen in chess threatens her row, her column and both diagonals. Place **four** of them on a 4 × 4 board so that none threatens another.

Try all ways? 16 squares, 4 queens: 1,820. With 8 × 8 it's over 4 billion.

First thought: **each row gets exactly one queen.** So the question's only: in which column? That's 4⁴ = 256. And if the columns must be different too, 4! = 24.

A good formulation of the problem already saves more than any fast code.

:::slides
title: Put down, get stuck, take back
frames:
  - {title: "Row 0: column 0", step: 2, text: "The first possible."}
  - {title: "Row 1: column 2", step: 3, text: "0 and 1 are threatened."}
  - {title: "Row 2: nothing works. Take back", step: 4, text: "All four squares are threatened. So row 1 was wrong."}
  - {title: "Row 1: column 3", step: 5, text: "The next attempt …"}
  - {title: "Everything back, to the beginning", step: 9, text: "… doesn't work either. **With a queen in the corner there's no solution.**"}
  - {title: "Row 0: column 1", step: 10, text: "New beginning."}
  - {title: "Solved", step: 14, text: "1, 3, 0, 2."}
:::

## Is this square free?

You could compare with every queen already there. Better is a number per line:

- **Column:** `c`
- **Diagonal ↘:** `r − c` is the same on it everywhere. (0,0), (1,1), (2,2) → 0
- **Diagonal ↙:** `r + c` is the same everywhere. (0,3), (1,2), (2,1) → 3

Three sets, three look-ups.

```python
def queens(n):
    out, place = [], []
    cols, down, up = set(), set(), set()
    def go(r):
        if r == n:
            out.append(place[:])
            return
        for c in range(n):
            if c in cols or r - c in down or r + c in up:
                continue
            cols.add(c); down.add(r - c); up.add(r + c); place.append(c)
            go(r + 1)
            cols.remove(c); down.remove(r - c); up.remove(r + c); place.pop()
    go(0)
    return out
```

:::quiz
questions:
  - q: "Queens at (1, 4) and (3, 2). Do they threaten each other?"
    options: ["Yes: 1 + 4 = 3 + 2 = 5, the same diagonal", "No", "Yes, the same column", "Only on a large board"]
    answer: 1
    why: "One look at the sum, instead of walking along the diagonal."
  - q: "Only the **number** of solutions for a board that's symmetrical left-right is wanted. How do you save half?"
    options: ["Not at all", "Sort", "Count for the first row only the left half, double it, and add the middle column for odd n", "Two threads"]
    answer: 3
    why: "Every solution has a mirror image. Using symmetry is one of the simplest prunings."
:::

## A path in the grid

Is `ABCCED` in the grid, from cell to neighbouring cell, using each **only once**?

```python
def exists(grid, word):
    R, C = len(grid), len(grid[0])
    def go(r, c, i):
        if i == len(word):
            return True
        if not (0 <= r < R and 0 <= c < C) or grid[r][c] != word[i]:
            return False
        grid[r][c] = "#"                         # I'm standing here
        found = any(go(r + dr, c + dc, i + 1)
                    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        grid[r][c] = word[i]                     # erase the track
        return found
    return any(go(r, c, 0) for r in range(R) for c in range(C))
```

:::note
kind: insight
title: Mark forever, or only for now?
text: "With \"count islands\" a visited cell stayed marked: nobody has to go there again. Here the mark has to be **erased**, because the same cell may belong to another path. The question to ask is: \"does it matter by which way I got here?\" If yes, erase."
:::

## Search less

The template's quickly written. It gets fast through three things:

:::compare
title: Three levers
tabs:
  - label: Prune early
    text: |
      Check **before** going in, not when it's finished.

      Think ahead too: "if I put this here, does everyone still have at least one option?" If not, back right away.
  - label: The hardest first
    text: |
      Sudoku: don't start top left but with the cell that has the **fewest options**.

      A cell with 1 option doesn't branch at all. One with 2 halves. One with 9 blows up the tree.
  - label: Use symmetry
    text: |
      If two choices are interchangeable, try only one. When dividing onto 4 equal boxes, don't put the first item into each of the four empty ones.
:::

:::bars
title: Tried placements for 8 queens
unit: placements
caption: "The same problem, only described better and better. The last bar is the number of queens really put down when searching for all 92 solutions."
items:
  - {label: "one queen per row", value: 16777216}
  - {label: "columns different", value: 40320}
  - {label: "prune at once", value: 2056}
:::

:::order
prompt: "Solve a sudoku."
items:
  - "For each empty cell, know which digits are still possible"
  - "Choose the cell with the fewest options"
  - "Enter one, and remove it from row, column and block"
  - "If a cell has no option left: take back, next digit"
  - "If no empty cell's left: solved"
why: "A naive solver from top left can take minutes for nasty puzzles. With the second step, it's nearly always milliseconds."
:::

:::sort
prompt: What kind of marking?
buckets: [Stays, Is taken back]
items:
  - {text: "Fill an area with paint", into: Stays, why: "Once painted, finished."}
  - {text: "All paths from start to finish without visiting a cell twice", into: Is taken back, why: "Each path has its own used cells."}
  - {text: "Is the destination reachable?", into: Stays, why: "If it didn't work from here, it never will, regardless of the way here."}
  - {text: "Place the digits in a sudoku", into: Is taken back, why: "A wrong attempt mustn't leave any trace."}
:::

In practice, for timetables, shift plans and the like, people use a finished solver (OR-Tools, for example). It does exactly these things, only much better. You describe the rules.

:::video
youtube_id: Ph95IHmRp5M
title: "N-Queens - Backtracking - Leetcode 51 - Python"
channel: NeetCode
minutes: 17
why: "Explains both diagonals with their constant numbers in detail."
:::

:::think
prompt: |
  You're to divide `[4, 3, 2, 3, 5, 2, 1]` into **4 groups with equal sums**. Write down how you'd search, and find at least three ways of pruning.
answer: |
  Sum 20, so 5 per group. Take each number in turn and try putting it into one of the four groups. Without pruning: 4⁷ = 16,384, with 16 numbers 4 billion.

  **Prunings:**

  1. Sum not divisible by 4, or a number above 5 → "no" at once.
  2. **Largest numbers first.** They have the fewest options, so the tree branches little at the top.
  3. Group would be over 5 → don't go in.
  4. **Two groups with the same content are interchangeable.** If the 5 failed in the empty group 1, it needn't be tried in the empty group 2.

  ```python
  def can_split(nums, k):
      total = sum(nums)
      if total % k:
          return False
      goal, nums, groups = total // k, sorted(nums, reverse=True), [0] * k
      def go(i):
          if i == len(nums):
              return True
          tried = set()
          for g in range(k):
              if groups[g] in tried or groups[g] + nums[i] > goal:
                  continue
              tried.add(groups[g])
              groups[g] += nums[i]
              if go(i + 1):
                  return True
              groups[g] -= nums[i]
          return False
      return go(0)
  ```

  Solution: 5 | 4+1 | 3+2 | 3+2.

  The fourth is the strongest and is forgotten most often. The set `tried` with the current group sums takes care of it in two lines.
:::
