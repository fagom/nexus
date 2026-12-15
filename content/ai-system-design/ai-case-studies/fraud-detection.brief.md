### What this is about

A payment arrives and you have milliseconds to **allow** it, send it for **review** or **block** it. Much of the signal is *velocity*: what this card did in the last few minutes. A stolen card often shows several charges in quick succession. You build that decision, then make the counting survive the messiness of real event streams.

### What you need to know

- Each transaction is a tuple `(card, seconds, amount)`. `seconds` is the time it happened.
- A **sliding window** of 600 seconds means "the last ten minutes, counted back from this transaction".
- At decision time you may only use what had **already happened**. Using later data makes a system look accurate in testing and fail in production.
- Python: a dictionary from card to a list of its past `(time, amount)` pairs is enough; a `set` removes duplicates.

### What you'll do

Run the first cell to see six sample transactions. Task 1 turns them into decisions. Task 2 handles events that arrive late or twice.

## Task 1
Write `decide(txns, window=600)`. Go through the transactions in the order given and return a list with one decision for each.

For each transaction, look only at **earlier** ones on the **same card** that are at most `window` seconds old. Then apply the first rule that matches:

| Rule | Decision |
|---|---|
| this amount plus those earlier amounts is over 1500 | `"block"` |
| there are 2 or more earlier ones, or this amount is over 400 | `"review"` |
| otherwise | `"allow"` |

**Example:** card `c1` pays 20 at second 0 and 25 at second 30, both allowed. Its 900 at second 50 has two earlier payments, so it goes to review. Its 950 at second 55 takes the total to 1895, so it is blocked.

**Check expects** `["allow", "allow", "review", "review", "block", "allow"]` for the sample, and that one card never affects another.

## Task 2
In production, events arrive out of order, and some are delivered twice.

Write a class `Velocity(window)` with two methods:
- `add(event_id, card, at)` records an event
- `count(card, now)` returns how many **different** events that card has with `now - window < at <= now`

An `event_id` seen twice counts once, and the order of `add` calls must not change the answer. Note the edges: an event exactly `window` seconds old is **not** counted, and one later than `now` is not counted either. An unknown card has 0.
