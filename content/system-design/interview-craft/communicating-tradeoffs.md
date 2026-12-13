## Why the explanation matters

Two candidates can draw the same diagram and get very different results. One says "we'll use Cassandra". The other says "writes outnumber reads 5 to 1 and we query only by device and time range, so a wide-column store partitioned by device fits well; we give up ad hoc queries and transactions, which we don't need here; if analysts need ad hoc queries we'll stream into the warehouse." The second shows **judgment**, which is what the interview is measuring.

Every meaningful design decision is a trade-off. Interviewers want to see that you know the alternatives, know what you're giving up, and chose deliberately for *this* problem.

## A simple pattern: options → criteria → decision → revisit

1. **Options**: name two or three realistic alternatives, not a straw man.
2. **Criteria**: what matters *here*, tied back to the requirements: latency, consistency, cost, operational burden, team familiarity, time to market.
3. **Decision**: choose, and say clearly what you give up.
4. **What would change my mind**: the condition under which another option wins. This is the strongest signal of mature judgment.

> "For the timeline we could fan out on write, fan out on read, or do a hybrid. The criteria are read latency (200 ms p99), write cost, and celebrity accounts. Reads are 100× writes, so I'd fan out on write to precomputed timelines in Redis. We pay with heavy writes for accounts with millions of followers, so those use fan-out on read and get merged at query time. If the follower distribution were flatter, or if we needed strict ordering across sources, I'd revisit."

## Name the trade-off precisely

Vague: "NoSQL scales better." Precise: "a key-value store partitioned by user id scales writes horizontally, but we lose joins and multi-row transactions, so the follower count must be maintained asynchronously and may lag by a few seconds."

Useful axes to have at your fingertips:

- **Consistency vs availability and latency** (CAP/PACELC).
- **Read cost vs write cost** (precompute vs compute on demand; indexes; denormalisation).
- **Latency vs throughput** (batching, buffering).
- **Freshness vs cost** (cache TTLs, streaming vs batch).
- **Simplicity vs flexibility** (monolith vs services; one database vs many).
- **Build vs buy** (operational burden vs control and cost).
- **Now vs later** (what's needed at today's scale vs 10× scale).

## Quantify when you can

Numbers make trade-offs concrete: "a 5-minute cache TTL cuts database reads by ~95%, and the cost is that prices can be 5 minutes stale. That's acceptable for the catalogue page, not for checkout, which reads through to the database."

## Handle pushback well

Interviewers often challenge a choice to see how you think, not because you're wrong.

- **Don't cave immediately**, and don't dig in defensively. Restate the criteria and reasons.
- **Engage with the new information**: "If writes must be visible to all users immediately, that changes things. Then I'd…"
- **Acknowledge real weaknesses**: "That's a fair concern; the hot partition is the weakest point of this design. Two mitigations are…"

Changing your mind for a good reason is a positive signal.

## Make decisions reversible where possible

Point out which decisions are **one-way doors** (data model, partition key, public API contracts, ID formats) and deserve more care, versus **two-way doors** (cache size, instance types, which queue product) that you can change cheaply later. Spending your time on the one-way doors is itself good judgment.

## Mini-template for the whiteboard

```
Decision: timeline storage
Options: fan-out on write | on read | hybrid
Criteria: p99 < 200 ms, 100:1 read/write, celebrities up to 50M followers
Choice: hybrid (push for normal users, pull for >1M followers)
Cost: write amplification; merge logic at read time
Revisit if: follower distribution flattens, or storage cost of timelines dominates
```

## What interviewers look for

- **Mid level:** recognises that alternatives exist and picks reasonably.
- **Senior:** compares options against explicit requirements, names the costs, quantifies, and responds well to pushback.
- **Staff:** frames decisions by reversibility and risk, ties them to business and organisational context (team skills, operational burden, cost), and states clearly what evidence would change the decision.
