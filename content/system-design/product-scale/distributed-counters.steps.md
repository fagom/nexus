## 1
Every update locks the same row, so they queue. A row can take perhaps a few hundred to a few thousand updates a second, far below a viral video.

## 2
100,000 events become one write of “+100,000” per second. The number lags by a second or two, which no viewer notices. A durable log in front means nothing is lost if a consumer restarts.

## 3
If the consumer crashes and reprocesses, comparing offsets stops the same batch being added again. Store offset and count in one transaction. Without this, every crash quietly inflates the numbers a little.

## 4
A like is a fact about a user and an item. Pressing it twice changes nothing, unliking removes the row, and the count can always be rebuilt from the rows.

## 5
“1.2M” hides small differences, so a cached value a second old is fine. The viewer's own like is shown from their state at once. Cache misses for a viral item should be combined into one database read.

## 6
Show the fast count, then correct it after filtering suspicious traffic. Payments to creators use the validated figure. Show creators when a number is still provisional, to avoid disputes. Never delete the raw events a filter removed, in case it was wrong.

## 7
With the raw events stored cheaply, a bug in counting logic is fixed by replaying. A counter alone cannot tell you what it should have been. Expire raw events after the audit period to control storage cost.
