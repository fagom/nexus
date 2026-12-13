## Scope

Users form groups. Someone records an expense: who paid, the total, and how it is divided. The product shows balances and helps people settle. Ask about currencies, editing, and whether friends outside groups exist.

## Model

```text
User(id, name)
Group(id, members)
Expense(id, group, payer, amount_cents, currency, created_at, version)
Share(expense_id, user, amount_cents)
Payment(id, group, from, to, amount_cents)
```

A `SplitStrategy` turns a total and its parameters into shares, and rejects input that does not add up: exact amounts must total the expense, percentages must total 100. The invariant "shares sum to the amount" is worth enforcing in one place and testing with random inputs.

## Rounding

Money is integer minor units. Dividing 1000 among three gives 333 each with one unit left. Give the remainder deterministically, for example to the first members in a stable order, or rotate it so the same person does not always pay the extra. Never use floating point, and never round each share independently and hope they add up.

## Balances

Every expense moves value from participants to the payer, so the sum of all net balances in a group is always zero. You can derive balances by summing the ledger. That is simple and correct, and slow for a group with years of history, so keep a materialised balance per member updated in the same transaction. Because the ledger remains the truth, a bug in the cache can be repaired by replaying.

## Edits and concurrency

Editing is the trap. Changing an expense in place loses history and makes disputes impossible to resolve. Either append a reversal plus a replacement, or keep versions and recompute. Two people editing at once should not silently overwrite each other: update only if the version is unchanged. Mobile clients retry, so creation needs a client-generated idempotency key with a unique constraint.

## Settling up

Given net balances, repeatedly let the biggest debtor pay the biggest creditor the smaller of the two amounts. Each payment settles at least one person, so there are at most *n − 1* payments. It is not always the minimum: if a subset of members already sums to zero, it can be settled separately with fewer payments, and finding those subsets is exponential in the worst case. Greedy is the right engineering answer.

Users are sometimes surprised to owe someone they never shared a meal with. Make simplification a group setting and keep the original pairwise view available.

## Scaling discussion

Data partitions naturally by group, which keeps each transaction local. A person's overview across groups is a read model assembled from per-group balances. Notifications on new expenses are events published after commit, using an outbox so none are lost.
