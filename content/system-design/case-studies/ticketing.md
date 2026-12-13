## Questions to ask first

Are seats numbered, how large is the biggest on-sale, how long may a hold last, and what fairness rules and purchase limits apply? Which events are expected to sell out, and which are not?

## 1. Requirements

**Functional**

- Browse events and see which seats are available.
- Select seats, hold them for a few minutes, and pay.
- Never sell the same seat twice.

**Non-functional**

- Demand is extremely spiky: a popular on-sale brings **millions of people in one minute** for 50,000 seats.
- Fairness: people who arrived first should not lose to bots or refresh-spamming.
- Correctness for inventory and payment; browsing may be slightly stale.

## 2. Estimates

- On-sale: 2M users arrive in ~1 minute, each making a few requests → **100k+ requests/s** at the edge.
- Only 50,000 seats exist, so at most ~25,000 successful orders. Writes that matter are tiny; the problem is the **crowd and contention**.
- The seat table for one event fits in memory many times over.

## 3. API

```
GET  /v1/events/{id}/seatmap            → availability (cached, seconds old)
POST /v1/events/{id}/holds  {seat_ids}  → {hold_id, expires_at}   409 if taken
POST /v1/orders             {hold_id, payment_token}   Idempotency-Key
```

## 4. Data model

- `seats`: (event_id, seat_id) primary key, status `free | held | sold`, hold_id, held_until, price.
- `holds`: hold_id, user_id, expires_at.
- `orders`: order_id, hold_id (unique), payment status.

## 5. High-level design

1. A **CDN** serves static pages and a cached seat map.
2. A **virtual waiting room** admits users at a rate the backend can handle.
3. The **booking service** creates holds with atomic writes to a relational database, sharded by event.
4. A **payment service** charges through a provider and confirms the order.
5. Expiry releases abandoned holds.

## 6. Deep dive: holding a seat without double selling

One conditional update does it:

```sql
UPDATE seats
   SET status = 'held', hold_id = :h, held_until = now() + interval '8 minutes'
 WHERE event_id = :e AND seat_id = :s
   AND (status = 'free' OR (status = 'held' AND held_until < now()));
```

Exactly one concurrent request changes the row; the others update zero rows and get `409`. For several seats, do them in one transaction, locking in seat order to avoid deadlocks, and roll back if any fails.

- Expired holds are treated as free by the predicate, so correctness does not depend on a cleanup job running on time.
- On payment success: `held → sold` **only if** `hold_id` still matches and has not expired. If it has, refund automatically.
- A Redis lock can take load off the database but must not be the source of truth.

## 7. Deep dive: the waiting room

Without it, millions of requests hit the booking path at once.

- Visitors before the on-sale time are given a **random position** at opening, so refreshing early gains nothing.
- The queue page is static on the CDN and polls a lightweight position endpoint.
- The room admits users at a controlled rate, issuing a **signed token** with an expiry. The booking API rejects requests without one.
- Admission rate follows live capacity and remaining inventory. When seats are gone, tell the queue immediately.

This is backpressure applied to people, and it turns an unbounded spike into a steady, known load.

## 8. Availability display

Exact live availability for millions of viewers is expensive and unnecessary. Publish seat-state changes to a cache and push diffs to admitted users every second or two. The hold request is the moment of truth, and the UI handles "that seat just went" gracefully.

## 9. Payment

Holds last long enough to pay (5–10 minutes). Payment uses an idempotency key and treats a timeout as *unknown*, resolved by the provider's status or webhook. Extend the hold while a payment is in flight.

## 10. Fairness, abuse and staff-level concerns

- Bots: rate limits, device and behaviour signals, verified accounts, purchase limits per account and payment method, pre-registration for big events.
- **Isolate the hot event**: its own shard or cell, so one on-sale does not take down every other event.
- Load-test the on-sale path and rehearse; the peak is known in advance.
- Define degradation: disable seat selection in favour of "best available" when contention is extreme, which greatly reduces conflicts.

## Worked capacity

A stadium show: 60,000 seats and 2M people arriving at once. Even at one request per second each, that is 2M requests per second against a system that only needs to complete a few hundred purchases per second. So the design is mostly **admission control**: serve the waiting page from the CDN and let in only as many as the booking path can handle.

If checkout takes 5 minutes and you allow 20,000 people inside at once, about 4,000 finish a minute.

## API and data model

```
POST /events/{id}/queue → token, position
POST /holds {event, seats[], token} → hold_id, expires_at
POST /orders {hold_id, payment, idempotency_key}
seat(event, seat_id, status, holder, expires_at, version)
```

## Deep dive: the hold

One conditional update per seat: set held only where status is free or the previous hold has expired. All requested seats in one transaction, ordered by seat id to avoid deadlock. A sweeper releases expired holds, and the condition also treats them as free, so correctness does not depend on the sweeper.

## Deep dive: seat map freshness

Do not query the booking database for the map. Publish changes to a cache and push deltas; a user may click a seat that just sold and get a clear error.

## Deep dive: payment at the edge of expiry

The hold expires while payment is processing. Extend the hold when payment starts, and if the seat is lost anyway, refund automatically.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Queue service down | stampede or lockout | fail closed with a static page |
| Bots | fans lose out | verified accounts, per-account limits, challenges |
| Payment provider slow | holds expire | longer hold during payment |
| Database hot partition | slow booking | partition by event and section |

## Rollout and cost

Load-test with realistic arrival spikes before every large sale and have a manual admission-rate dial. Capacity is needed for hours a month, so scale ahead of the announced time.

## Debugging a double sale

Two people hold the same seat. The guarantee must live in one place: a uniqueness constraint or conditional update on the seat for that event, not a check in application code or a cache. Look for a second path that bypasses it, such as an admin tool, a retried request without an idempotency key, or a hold that expired while its payment was still in flight. For that last case, a payment that completes after expiry must be refunded automatically, or the hold extended while payment is pending with a hard limit.

Audit every seat transition with who, when and why, so support can explain what happened.

## Rehearsing the on-sale

The traffic is predictable to the minute and unlike any normal day. Load test the whole path with realistic think time, including the waiting room, payment provider limits and the login system, which is often the first thing to fall. Pre-scale, pre-warm caches of seat maps, and switch off non-essential features. Give operators control of the admission rate so they can slow entry when downstream latency rises. Fairness matters publicly: randomise the order among those waiting at opening time, limit tickets per account, and treat automated buyers as an explicit part of the design.

## Harder follow-ups, answered

**Seats appear available and fail on selection. Acceptable?** Some staleness is unavoidable at this load. Refresh the map frequently, mark held seats quickly, and on failure offer the nearest alternatives instead of an error.

**Sell by section instead of seat?** A counter with a conditional decrement, sharded if hot, with holds that return on expiry.

**Payment provider slows during the on-sale.** Extend holds within a limit, lower the admission rate and queue payments, since admitting more buyers only creates more expired holds.

## The two-minute answer

"A waiting room admits buyers at a controlled rate. Seat maps are served from cache; choosing a seat places a short hold with a conditional write on the authoritative row; payment uses an idempotency key and converts the hold to a sale, or it expires. A uniqueness guarantee in one place prevents double sales. I load test the whole path, defend against bots, degrade optional features and give operators control of the admission rate."

## What interviewers look for

- **Mid level:** a seat table, holds with expiry, payment.
- **Senior:** atomic conditional updates, idempotent payment, expiry semantics, sharding by event.
- **Staff:** the waiting room and admission control, bot resistance and fairness, hot-event isolation, degradation choices and business trade-offs.
