### What this is about
One request for a feed: remove what the person has seen or should not see, score what is left for long-term value, not only clicks, and keep it varied and always available.

### What you need to know
- A **value score** weighs predictions: clicks, long views, reports.
- **Hard filters** remove items before scoring matters.
- A spacing rule keeps one creator from appearing twice in a row.
- A **fallback** list of popular items covers a slow ranker.

### What you'll do
Run the first cell for 500 items with predicted probabilities and creators. Then do both tasks.

## Task 1
Write `feed(k=10)` using the arrays from the first cell.
- Drop ids in `seen` and those with `p_report > 0.15`.
- Score `p_click + 3 × p_long - 20 × p_report`.
- Build the list best first, each time taking the best remaining item whose creator differs from the previous one.

**Return** `k` ids.

## Task 2
Write `feed(candidates, rank, popular, seen, k)`.
- Order `candidates` by `rank(item)`, highest first. If `rank` raises `TimeoutError`, drop the ranked list entirely.
- Append `popular` after it.
- Skip seen items and duplicates, and return the first `k`.
