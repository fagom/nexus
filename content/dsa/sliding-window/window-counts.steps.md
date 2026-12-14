## 1
The text is `ADOBECODEBANC` and we need `A`, `B` and `C`. `need` starts with one of each and `missing` is 3. A letter that is still needed lowers `missing`; surplus letters drive their `need` negative. Checking validity is then a single comparison, `missing == 0`, instead of comparing two whole frequency tables at every step.

## 2
The first letter is `A`, which is wanted, so `need[A]` drops to 0 and `missing` to 2. The window cannot be valid yet, so only the right edge moves. Letters that are not wanted, such as `D` and `O`, are also counted in `need`, going negative, which later tells the shrink loop they are safe to drop.

## 3
`B` arrives and `missing` falls to 1. Between the matches the window picks up irrelevant letters, and that is fine: they are trimmed later from the left. Trying to skip them now would complicate the code. Keep the two phases separate: expand until valid, then shrink while it stays valid.

## 4
`C` completes the set with the window `ADOBEC`, length 6. First trim from the left any letter whose `need` is negative, then record the window. Next, deliberately drop the required `A` and set `missing` to 1, so the search for a different, hopefully shorter, window can begin from the next position.

## 5
The window becomes valid again as `CODEBA`, also length 6, so the best is unchanged; use a strict comparison if the problem wants the leftmost answer. Surplus `B`, `O` and `E` letters inside do not matter. Dropping the leading `C` makes it invalid again, and the right edge resumes.

## 6
Reaching the final `C` gives a valid window that shrinks to `BANC`, length 4, the new best. Note how the left edge jumped over `ODE` in one trimming loop. The loop is nested in code, yet `l` only moves forward, so across the whole run it takes at most n steps.

## 7
`BANC` is the answer. Each of the 13 characters entered the window once and left at most once, so time is O(n + m) for text length n and pattern length m, with memory proportional to the alphabet. Remember the edge cases: the pattern has repeated letters, or no window exists, where you return an empty string.
