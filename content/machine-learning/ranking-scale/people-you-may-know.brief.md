### What this is about
Friend suggestions come mostly from friends of friends. A shared close friend means more than a shared celebrity, so popular connections are discounted.

### What you need to know
- The **degree** of a person is how many friends they have.
- **Adamic–Adar** score: the sum over shared friends of `1 / log(degree)`.
- **Hubs** with huge friend lists add noise and cost.
- **Blocks** apply in both directions.

### What you'll do
Run the first cell for a small friendship graph. Then do both tasks.

## Task 1
Write `suggest(user, k=3)` using `friends`. Candidates are friends of friends, not the user and not already friends. Score with Adamic–Adar. **Return** up to `k` names, highest first, ties by name.

## Task 2
Write `suggest(graph, user, blocked, k, hub=1000)`.
- Rank by the **number** of mutual friends, ties by id.
- Do not look through friends who have more than `hub` friends.
- Exclude the user, their friends and anyone in a `blocked` pair with them, either way round.
