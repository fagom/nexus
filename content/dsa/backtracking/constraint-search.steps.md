## 1
A 4 × 4 board has 1,820 ways to place four queens on any squares. Saying “one per row” cuts that to 256, and rejecting attacked squares early cuts far deeper. Keep three sets for used columns and both diagonals (`row - col` and `row + col`), so each attack check is O(1) instead of a board scan.

## 2
Rows are filled from the top, so only earlier rows can attack the new queen. The empty board accepts column 0. We add its column and two diagonals to the sets and recurse to row 1. Those three additions are the “choose” part, and each must be reversed later.

## 3
In row 1, column 0 shares a column and column 1 a diagonal, so the first legal square is column 2. We place it and go down. Each rejection happened before recursing, so no work was spent on any board that would have started with those squares.

## 4
With queens at (0,0) and (1,2), every square in row 2 is attacked. There is no point continuing to row 3. We remove the queen from row 1 and clear its column and diagonals. Forgetting one of those removals is the usual bug: later branches see phantom queens.

## 5
Back in row 1, the loop resumes after column 2 and finds column 3 legal. The loop variable remembers where we were, which is why recursion suits this: the call stack stores the progress of every row without any bookkeeping of your own.

## 6
Row 2 accepts column 1, the only square not attacked by the queens at (0,0) and (1,3). The search is three rows deep and looks promising, but a partial solution carries no guarantee; it only says no rule is broken yet.

## 7
Row 3 has no legal square, so the row 2 queen is removed. Row 2 has no other option either, and control returns to row 1. Backtracking can unwind several levels in a row, automatically, as each recursive call finishes its loop and returns.

## 8
Column 3 was the last choice in row 1, so it is undone too. Everything that starts with a queen at (0,0) has now been explored, and none of it works. Proving that took only a handful of placements rather than all 64 completions.

## 9
The first row's queen is removed and the board is empty again. We now know the corner is impossible in the 4 × 4 case. By mirror symmetry, the far corner is too, and solvers use such symmetry to halve the work on larger boards.

## 10
Column 1 in the first row blocks a different set of diagonals. The sets hold just this one queen, restored exactly to a clean state by all the undo steps. That clean state is the contract of backtracking: every call leaves things as it found them.

## 11
Row 1 rejects columns 0, 1 and 2 as attacked and takes column 3. Choosing the most constrained row or column first is a common heuristic in harder puzzles such as Sudoku, because failing early prunes larger parts of the tree.

## 12
Row 2 accepts column 0. Its diagonals do not cross either queen above. Constant-time checks matter here, since the check runs far more often than a placement does; for large boards people use bitmasks, which combine all three tests into one operation.

## 13
Row 3 accepts column 2, the last row is filled, and we have a solution: columns 1, 3, 0, 2. Record a copy of it, not a reference to the list you keep mutating, or every stored answer will end up empty once the search unwinds.

## 14
The solver found this without building most of the 256 column combinations. The worst case is still exponential, roughly O(n!), and no trick changes that; pruning changes which n is practical. The same skeleton solves Sudoku, word search and graph colouring.
