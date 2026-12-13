## 1. Requirements

**Functional**

- Drivers' apps send their location every few seconds.
- Riders request a ride; the system finds nearby available drivers and dispatches one.
- Riders see nearby cars on the map and the assigned driver approaching.
- (The same proximity core powers "find restaurants near me".)

**Non-functional**

- 5M active drivers at peak globally, location updates every 4 s → high write rate.
- Nearby search < 100 ms; dispatch decision within a few seconds.
- A driver must never be assigned to two riders at once.
- Location data is ephemeral (current position matters); trip history is durable.

## 2. Estimates

- Location updates: 5M ÷ 4 s = **1.25M writes/s**. Each update ~100 bytes → 125 MB/s ingest.
- Ride requests: 30M rides/day ≈ 350/s average, ~2,000/s peak — each triggers a nearby search and dispatch.
- Map views (riders browsing nearby cars): many more reads — perhaps 50k–100k/s — but they tolerate staleness and approximation.
- Current-location state: 5M × ~100 bytes = 500 MB — tiny, fits in memory; the challenge is the update rate and spatial queries.

## 3. Spatial indexing

A database index on (lat, lng) can't efficiently answer "within 2 km" — two independent ranges intersect poorly. Spatial indexes map 2-D space into cells:

- **Geohash**: interleave latitude and longitude bits into a base32 string; a longer prefix = a smaller cell (precision 6 ≈ 1.2 km × 0.6 km, precision 7 ≈ 150 m). Nearby points usually share prefixes. To search, take the rider's cell plus its 8 neighbours (to handle boundary effects), fetch drivers in those cells, and filter by exact distance.
- **Quadtree**: recursively split space into four quadrants until each cell has ≤ N points — adapts to density (dense downtown cells are small; rural cells large). Good for static data like places; harder to maintain with millions of moving points.
- **Hexagonal grids (H3)**: hierarchical hexagons with uniform neighbour distances, used widely in ride-hailing for indexing, pricing zones and analytics.
- **S2 cells** (sphere-based hierarchical cells) — another common choice.

For moving drivers: an in-memory map **cell → set of driver ids** plus **driver → (cell, location, status, timestamp)**. On update, if the cell changed, move the driver between sets.

## 4. Architecture

1. **Location ingestion**: driver apps send updates to a gateway (via persistent connections or HTTP) → **location service** updates the in-memory index and publishes to a stream (Kafka) for analytics, ETA models and trip tracking.
2. **Location index**: sharded by **cell / city region** (geographic partitioning) — Redis with geo commands, or a custom in-memory service. Replicated for availability; losing it briefly is recoverable because drivers resend every 4 s.
3. **Nearby search**: query the index for cells around the rider (expanding rings until enough candidates), filter by status (available), vehicle type, exact distance.
4. **Dispatch / matching service**: for a ride request, rank candidates by **ETA** (road-network routing, not straight-line distance), driver acceptance likelihood, and fairness; offer the trip to the best driver.
5. **Trip service**: durable state machine for trips (requested → driver assigned → arrived → in progress → completed) in a strongly consistent database.

## 5. Deep dive: matching without double-booking

- When offering a trip to a driver, **atomically** transition the driver from `available` to `offered(trip_id)` with a conditional update (compare-and-set) or a short lock with TTL. If it fails, try the next candidate.
- The driver has ~10–15 s to accept; on timeout, release and offer to the next candidate.
- Batched matching: instead of matching each request greedily the moment it arrives, collect requests and drivers over a short window (e.g. 2 s) in an area and solve an assignment problem minimising total ETA — better global outcomes at busy times.

## 6. Deep dive: hot spots and scale

- Sharding by region keeps queries local, but dense cities (Manhattan at rush hour) become hot shards. Use finer-grained partitions in dense areas, and replicate read-heavy map views.
- Map views for riders don't need fresh exact data: serve from a cache with positions updated every few seconds, and send approximate/sampled cars for privacy and load.
- Driver updates: process asynchronously and coalesce — only the latest location per driver matters; drop stale updates.

## 7. Failures

- Location service shard down: drivers resend in 4 s to the failover replica; index rebuilds within seconds.
- Dispatch service failure: ride requests are persisted in the trip service and retried by another dispatcher instance.
- Network partitions on mobile: apps buffer location updates; trip state machine tolerates late events with timestamps.

## 8. Staff-level considerations

- **Privacy**: precise location is sensitive; retention limits, access controls, and coarsening for analytics.
- **Marketplace health**: matching objectives affect drivers' earnings and riders' wait times; surge pricing zones built from the same spatial index (H3 cells) and streaming demand/supply counts.
- **Multi-region**: cities map naturally to regions; keep each city's data local.
- **ETA quality** dominates matching quality — routing engines with live traffic and ML corrections.

## In production

Uber open-sourced H3, a hierarchical hexagonal grid for indexing the earth, used for analysing and matching supply and demand. See [H3: Uber's hexagonal hierarchical spatial index](https://www.uber.com/blog/h3/). Hexagons have neighbours at a consistent distance, which makes "search the surrounding cells" simple.

## Worked capacity

1M online drivers sending a location every 4 seconds is 250,000 writes per second. Each is small and only the latest matters, so keep it in memory with a short expiry and publish the stream to a log for history and analytics. A city-sized index of a few hundred thousand points fits on one node; partition by city or cell for isolation.

## API and data model

```
POST /drivers/location {lat, lng, heading}
POST /rides {pickup, dropoff} → ride_id          events: offered, accepted, arrived, completed
driver_state(driver_id, cell, status, version)   trip(id, rider, driver, state, fare)
```

## Deep dive: the offer

Matching picks a driver and must not offer them to two riders. Change status from **available** to **offered** with a compare-and-set on a version, with a timeout that returns them to available. The trip itself is a state machine; every transition is idempotent because mobile clients retry.

## Deep dive: batching matches

Greedy nearest-driver is locally good and globally poor. Collect requests for a few seconds in an area and solve the assignment together, weighing estimated arrival time rather than straight-line distance.

## Deep dive: a stadium empties

Demand concentrates in a few cells. Split hot cells into finer ones, queue requests with an honest wait estimate, apply pricing to move supply, and keep other cities unaffected by partitioning.

## Failure modes

| Failure | Effect | Response |
|---|---|---|
| Location node lost | drivers vanish briefly | next update rebuilds it |
| Matcher crash | offers stuck | expiry on offered state |
| Phone offline | stale position | discard old updates |
| Region outage | trips stall | keep trip state replicated; apps reconnect |

## Rollout and cost

Launch matching changes city by city, comparing wait, acceptance and cancellation rates; riders and drivers interact, so randomise by region or time slice.

## Debugging poor matches

A rider waits eight minutes with a car across the street. Replay the decision: which drivers were in the searched cells, how old each location was, which were excluded as busy or offline, the estimated arrival times, and whether an offer was declined or timed out. Stale locations are the common cause, from phones saving battery or losing signal, so attach a timestamp and ignore old positions. Straight-line distance misleads across rivers and one-way streets; rank candidates by road arrival time after the spatial filter.

## Degrading by region

The system is naturally regional, so fail regionally. Keep each city's matching independent, so that one region's overload or bad deployment does not stop the others. When arrival estimation is slow, fall back to distance; when pricing is unavailable, apply the last known multiplier; when the location store restarts, it refills from incoming updates within seconds, which is why it need not be durable. Trips and payments are different: they must survive, and the trip state machine should recover from a crash without losing or duplicating a ride.

## Harder follow-ups, answered

**Two riders are offered the same driver.** Reserve the driver with a conditional update before sending the offer, with a short expiry.

**A stadium empties and demand spikes in one cell.** Split the hot cell across more workers, batch matching every few seconds to improve pairings and show honest waiting times.

## The two-minute answer

"Drivers send locations to a geospatial in-memory index by cell, matching searches nearby cells, ranks by road arrival time, reserves atomically and tracks the trip as a durable state machine."

## What interviewers look for

- **Mid level:** store locations, query nearby drivers, basic dispatch.
- **Senior:** geohash/quadtree/H3 with neighbour cells, in-memory index with high update rate, geographic sharding, atomic driver assignment, ETA-based ranking.
- **Staff:** batched matching, hot-city handling, privacy and retention, marketplace objectives, multi-region by city, surge integration.
