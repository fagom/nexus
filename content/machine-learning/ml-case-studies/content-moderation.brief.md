### What this is about
Millions of posts, a few reviewers. Clear violations are removed automatically, doubtful ones go to people, and the order of the review queue decides how much harm spreads.

### What you need to know
- A classifier gives a **score** per policy.
- Two thresholds: **review at** and **remove at**, set per policy because mistakes cost differently.
- **Reach** (or views) says how many people a post may affect.
- Human capacity is limited, so priority is expected harm, roughly score × reach.

### What you'll do
Run the first cell for the policies and four posts. Then do both tasks.

## Task 1
Write `moderate(posts)` returning `(actions, queue)`.
- `actions[id]`: `"remove"` if **any** score reaches its policy's remove level; else `"review"` if any reaches review; else `"keep"`.
- `queue`: ids marked review, ordered by the post's highest score × `reach`, largest first.

## Task 2
Write `triage(items, capacity)`, items being `(id, score, views_per_hour)`.

**Return** `{"removed": [...], "review": [...], "limited": [...]}`:
- score 0.95 or more: removed
- 0.5 up to 0.95: the `capacity` highest by score × views go to review, the rest are limited (shown to fewer people)
- under 0.5: allowed, in none of the lists
