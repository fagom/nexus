## 1
The core flows are: create a group, add an expense, view balances and record a payment. Ask whether balances are per group or overall, since that changes the model.

## 2
For a ₹900 dinner paid by Asha and split three ways, store the three shares of ₹300. Recomputing from a rule later could give different results if members join.

## 3
`split(total, participants)` returns shares in paise. Equal splits of ₹100 among three give 33.34, 33.33 and 33.33: assign the remainder deliberately, so shares always add up to the total.

## 4
Editing an expense in place would silently change what people owe. Add a reversing entry and a corrected one. A settlement is just another entry from debtor to creditor.

## 5
Balances are the sum of all entries, too slow to recompute on every view. Keep a running net per member, which must sum to zero across the group, a cheap integrity check.

## 6
With nets of +60, −20 and −40, two payments settle everything. Repeatedly pay the largest debt to the largest creditor, at most n − 1 payments. Finding the true minimum is much harder.

## 7
Store the exchange rate on the expense so history does not move. Two people editing one expense are caught by a version check, and the second is asked to reload.
