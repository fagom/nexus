## 1
This is a small amount of data with extreme contention. Correctness must hold at the database, and fairness is a product requirement you should state. Ordinary pages can be cached heavily; only the seat state itself needs a strictly consistent store.

## 2
Two million people refreshing is hundreds of thousands of requests a second against a database that may complete a few thousand bookings. Most must be held back outside it.

## 3
Everyone present at opening is shuffled, which removes any advantage to clicking fastest. A signed token shows the booking service that a visitor has been admitted.

## 4
One row per seat and a conditional update is enough: 0 rows changed means someone else has it. Set `held_until`, and treat an expired hold as free in the same condition.

## 5
Showing a seat map exactly up to date is impossible with this churn. A slightly stale map is fine if a failed hold is reported quickly and clearly.

## 6
Charge with the booking ID as the idempotency key. Confirm with another conditional update on the hold; if it fails, refund automatically and tell the buyer. Never charge inside the database transaction that holds the seat lock, since the provider may take seconds.

## 7
If booking completes 500 a second, admit about that many, adjusting from live measurements. Show each waiting person their position, which reduces refreshing. A token given on admission stops people skipping the queue by calling the booking API directly.

## 8
Starting payment can extend the hold by a couple of minutes, once. The refund path still needs to exist, because a provider can confirm very late.
