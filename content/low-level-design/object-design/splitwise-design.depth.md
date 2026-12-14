## Decisions and trade-offs

- **Store expenses and derive balances,** or keep running balances too for speed.
- **Where the odd cent goes** must be a stated rule.
- **Simplifying debts** reduces transfers and hides who owes whom.

## How it fails

Floating point loses cents and balances no longer sum to zero, concurrent edits overwrite each other, an edit does not reverse the old effect and currencies are added together.

## In production

Use integer minor units, make changes append-only with history, apply them transactionally, check the zero-sum invariant regularly and control who can see each group.
