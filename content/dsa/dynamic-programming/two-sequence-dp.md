## Shape

State is a pair of prefixes (or a grid cell). The transition looks at the neighbours above, left and diagonal.

| Problem | Match | Mismatch |
|---|---|---|
| LCS | diagonal + 1 | max(up, left) |
| edit distance | diagonal | 1 + min(three) |
| unique paths | — | up + left |

## Recovering the solution

Walk back from the corner, following whichever neighbour produced each value. That needs the full table, so memory compression and reconstruction trade off.

## Real uses

`diff` is built on LCS; spell checkers and DNA alignment use edit distance.
