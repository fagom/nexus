### What this is about
A feed can't score every item with an expensive model, so it works in two stages: cheaply fetch a few hundred **candidates**, then carefully **rank** them. A pure top-score list gets repetitive, so you add variety rules.

### What you need to know
- A **dot product** of user and item vectors estimates interest: `items @ user`.
- `np.argsort(-scores)` gives positions from highest to lowest.
- Ranking can add other signals, here popularity.
- **Diversity rules** limit how many items of one kind appear.

### What you'll do
Run the first cell for 1,000 items and one user. Then do both tasks.

## Task 1
Write `candidates(user, n=100)`: ids of the `n` items with the highest dot product.

Write `rank(user, ids, k=5)`: score each as `dot + 2 * popularity`, walk from best to worst and keep at most **2** items per category (`id % 10`) until you have `k`. Return a list of ids.

## Task 2
Write `diversify(ranked, category, k, max_run)`, where `category[item]` gives its kind.
- Keep rank order, but never more than `max_run` items in a row of one category.
- A blocked item is **postponed**, not dropped: at each position take the first remaining item that is allowed.
- Stop at `k` items, or when nothing is allowed.

**Example:** `a b c d e f`, where only `d` and `f` differ from the rest, with `max_run=2` gives `a b d c e f`.
