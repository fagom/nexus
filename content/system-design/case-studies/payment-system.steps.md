## 1
Ask about currencies, refunds, payout timing and volume. Even a million payments a day is only about 12 a second, so the challenge is correctness, not throughput. Every state change should be recorded, so any payment's history can be explained months later.

## 2
The provider's hosted field or SDK sends the card to them directly. Your servers never see it, which removes most of the PCI compliance burden and the risk of leaking it.

## 3
The client's key stops double orders, and your payment ID as the provider's key stops double charges. On a timeout, show “processing” and resolve it by query or webhook, never by guessing.

## 4
A ₹1,000 sale with a ₹50 fee debits the buyer 1,000, credits the seller 950 and the platform 50. Entries sum to zero and are never edited; a refund adds reversing entries.

## 5
Compare the provider's settlement file and the bank statement line by line with the ledger. A charge they have and you do not is a lost webhook; treat every mismatch as work to be closed.

## 6
The job reads balances, creates one payout record per seller per day with a unique constraint, then sends it. Running the job twice finds the record and does nothing more.

## 7
Marking it failed and letting the user retry can charge twice. Keep the state pending, query the provider with the same reference, and give up only on a definite answer.

## 8
Webhooks can be delayed, duplicated or lost, and they must be verified by signature. The daily file is the final check that both sides agree on every amount. Mismatches go to a queue for investigation; a rising count is often the first sign of a bug.
