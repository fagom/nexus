## Questions to ask first

How many instruments and orders per second, which order types, what latency matters, what are the recovery requirements and which regulations require audit?

## Requirements

"Design a matching engine." It inverts the usual instincts: correctness and predictable microsecond latency matter more than horizontal scale.

**Functional:** limit and market orders, cancel, match by price then time, publish trades and market data, enforce risk limits.

**Non-functional:** strictly fair ordering; deterministic; very low and stable latency; no lost or duplicated order; full audit trail.

## Numbers

Say 100k orders/s per exchange with bursts of a million, across a few thousand symbols. One symbol's book must be processed **in sequence**, so it cannot be split; symbols can be spread over engines.

## API and data model

```
NewOrder{client_order_id, symbol, side, type, price, qty}   Cancel{client_order_id}
ExecutionReport{order_id, status, filled, price, seq}
book: two sides; price level → FIFO queue of orders; orderId → node
```

With price levels in a sorted structure or an array indexed by tick, and a map from id to list node, add, cancel and match are effectively constant time.

## Architecture

Gateways authenticate and validate → **risk checks** → **sequencer** assigns a total order and journals → **matching engine** (one thread per group of symbols) → execution reports and a market data publisher.

## Deep dive 1: single-threaded in memory

It sounds wrong and is right. No locks, no cache contention, deterministic behaviour. Martin Fowler's description of the LMAX architecture reports a single business-logic thread handling about six million orders a second, fed by ring buffers, with no database calls in the path. The engine never waits for I/O: anything external is done before it or after it.

## Deep dive 2: event sourcing and recovery

The sequenced input journal is the truth. State is a pure function of it. So:

- restart = load snapshot, replay;
- a **hot replica** consumes the same sequence and computes the same state, ready to take over;
- audits and bug reproduction are replays.

Determinism is a requirement: no clocks, random numbers or unordered iteration inside the engine; time arrives as input.

## Deep dive 3: the sequencer and failover

The sequencer is the serialisation point and a single point of failure. Replicate its log to a standby synchronously within the data centre, and fence the old one on failover so two sequences never exist. An order is acknowledged only once it is durably sequenced.

## Deep dive 4: fairness and market data

Order of arrival at the sequencer decides priority. Exchanges go to lengths to equalise network paths. Market data is one-to-many: publish incremental updates by multicast with sequence numbers; a client that misses one requests a retransmission or a fresh snapshot.

## Risk checks

Before matching: does the account have funds or margin, is the price within bounds, is the rate acceptable? These must be fast, so keep positions in memory, updated from execution reports. Circuit breakers halt a symbol on extreme moves.

## A trade, end to end

1. Order arrives at a gateway; checked and risk-reserved.
2. Sequenced and journaled.
3. The engine matches against the best price, oldest first, possibly partially.
4. Execution reports go to both parties; trade and book updates are published.
5. Clearing and settlement consume the trades downstream.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Engine crash | brief halt | replica takes over at the same sequence |
| Bad input crashes the engine | replica crashes too | validate strictly; skip with an audited rule |
| Client retries | duplicate order | unique client order id |
| Slow consumer | backlog | drop and let it resync |
| Sequencer lost | halt | fenced failover |

The second row is the sharp one: determinism copies bugs as faithfully as data.

## Rollout, operations and cost

Release between trading sessions; replay yesterday's journal through the new engine and compare outputs exactly. Watch latency percentiles (the 99.99th, not the mean), queue depth and replica lag. Cost goes to specialised low-latency networking and redundancy, not fleet size.

## Going deeper: order types and the book

**Market orders** walk the book until filled and need price bands to avoid absurd executions. **Immediate-or-cancel** and **fill-or-kill** are variations on whether a remainder rests. A cancel racing a fill is resolved by sequence: whichever the sequencer saw first wins, and the client learns the outcome from the report.

Data structures: an array indexed by price tick around the current price gives constant-time access; each level holds an intrusive linked list of orders; a hash map from order id to node makes cancel constant time. Preallocate everything.

## Latency engineering

Pin the engine thread to a core, avoid system calls and allocation in the hot loop, pass messages through ring buffers, and keep data compact enough for the CPU cache. Measure with timestamps at each hop and report tail percentiles under burst load, since averages hide the pauses that matter.

## Opening, closing and halts

Markets open and close with an **auction** that collects orders and chooses the single price maximising volume. A halt stops matching while still accepting cancels. These are explicit states of the engine, entered by sequenced commands so replicas change state at exactly the same point.

## Debugging a disputed trade

A participant says their order should have matched first. The system must answer from the record. Every input is assigned a sequence number before the matching engine sees it, and the engine is deterministic, so replaying the log up to that number reproduces the book exactly, including queue position at each price. Timestamps for audit are taken at the gateway and at the sequencer, with clocks synchronised and their accuracy monitored. If two machines can replay the same log and reach different states, that is the first bug to fix.

## Sources of non-determinism

Determinism is easy to lose: reading the current time inside the engine, iterating a hash map whose order varies, random identifiers, floating point prices, or concurrency. Take time from the input event, use ordered structures or fixed iteration, derive ids from sequence numbers, hold prices as integers in ticks, and process on one thread. Test by replaying production logs through a new build and comparing every output byte before release.

## Deploying without stopping

Upgrades happen between sessions where possible. Run the new version as a shadow consuming the same sequenced input and compare outputs for days. Switch at a defined sequence number, with the old version kept as a follower that can take over. Where the market never closes, this discipline of shadow, compare and switch at a sequence boundary is the only safe route.

## Protecting the market

A faulty client algorithm can send thousands of orders a second. Gateways enforce message rate limits, maximum order size, price bands around the last trade and credit checks before an order reaches the sequencer. Provide a switch that cancels all of one participant's open orders, and automatic cancel-on-disconnect. Market-wide halts stop matching while still accepting cancellations, then reopen with an auction so that the first price is not set by whoever reconnects fastest.

## Arguing against a distributed design

Candidates often reach for partitioning, consensus on every order and many services. Within one instrument, ordering is the product, and a single thread in memory processes millions of simple operations a second with predictable latency. Scale by assigning instruments to different engines. Durability comes from replicating the input log, not from a database transaction in the matching path. Explaining why you are deliberately not distributing the core is the insight this question is after.

## Harder follow-ups, answered

**The matching engine crashes mid-session. What do members see?** A short pause. A follower that has processed the same sequenced input takes over from the last acknowledged sequence number, and no acknowledged order is lost because it was replicated before acknowledgement. Gateways resend anything unacknowledged, and sequence numbers remove duplicates.

**How do you prevent two active engines?** A single sequencer with an epoch number; output carrying an old epoch is rejected. A human or a consensus service makes the switch, never each node deciding alone.

**Why not a database for the order book?** Each match would pay disk and lock latency and lose determinism. The book lives in memory; the input log is the durable record.

## The two-minute answer

"Gateways authenticate and run risk checks, a sequencer stamps a total order on every input, and a single-threaded matching engine per instrument applies price then time priority to an in-memory book. Because the engine is deterministic, a follower replaying the same input is an exact replica, recovery is replay plus snapshots, and any dispute can be reconstructed. Market data goes out to everyone by the same path for fairness. Scale by assigning instruments to engines, not by parallelising one book. Controls include rate limits, price bands, cancel on disconnect and halts with reopening auctions. New versions run in shadow and switch at a sequence boundary. Correctness and predictable latency outrank throughput tricks."

## Follow-up questions

**Scale beyond one machine?** Partition by symbol; cross-symbol orders become a distributed problem most venues avoid.

**Why not a database transaction per order?** Locking and disk round trips are thousands of times slower than the budget.

**Garbage collection pauses?** Preallocate and reuse objects, or use a language without them.
