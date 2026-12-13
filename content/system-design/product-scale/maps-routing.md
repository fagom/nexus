## Questions to ask first

Which travel modes, which regions, is live traffic required, how fresh must the map be, and how accurate must arrival estimates be?

## Requirements

"Design Google Maps": show the map, find a route, estimate arrival time with live traffic.

**Functional:** map display at any zoom; search for places; directions with alternatives; ETA; rerouting.

**Non-functional:** tiles load instantly; routes in under a second across continents; ETAs accurate and updated; massive read load.

## Numbers

Hundreds of millions of road segments worldwide. 1B route requests a day ≈ 12k/s, 50k/s at peak. 100M phones navigating, each sending a location every few seconds: tens of millions of updates a second to turn into traffic speeds.

## API and data model

```
GET /tiles/{z}/{x}/{y}                    (cached vector tiles)
POST /route {origin, destination, mode}   → {polyline, steps, eta, alternatives}
POST /traces [{lat, lon, ts}]             (anonymised)
edge(id, from, to, length, class, restrictions)   speed(edge_id, time_bucket, kmh)
```

## Architecture

Four subsystems with little coupling: **tiles** (precomputed, served by CDN), **places search**, **routing** (graph in memory), and **traffic** (streaming location data into edge speeds).

## Deep dive 1: tiles

The world is cut into a pyramid: zoom 0 is one tile, each level quarters the previous. Tiles are built offline from map data and cached at the edge. **Vector tiles** send geometry that the device draws, which is smaller and restyleable. Updates rebuild only affected tiles and version the URL, so caches never need purging.

## Deep dive 2: fast routing

Dijkstra from one city to another across a continent visits tens of millions of nodes. A* with a distance heuristic helps, not enough.

**Precompute.** Contraction hierarchies remove unimportant nodes in order, adding **shortcut** edges that preserve shortest distances. A query then searches only "upwards" from both ends and meets in the middle, touching a few hundred nodes.

The catch is traffic: changing edge weights invalidates shortcuts. **Customisable** variants split preprocessing into a slow topology step (the partition of the graph) and a fast weight step (recomputed every few minutes). Partitioning the graph into regions with precomputed boundary-to-boundary costs is the same idea and easier to explain.

## Deep dive 3: traffic

1. Collect location traces.
2. **Map-match** each to road segments (GPS is noisy; a hidden Markov model picks the most likely path).
3. Aggregate speeds per segment per minute.
4. Fill gaps with historical speed for that hour and weekday.

Require a minimum number of distinct devices before publishing a speed, for both accuracy and privacy.

## Deep dive 4: ETA

Summing current segment speeds ignores that you reach the far segment an hour later. Use **time-dependent** weights (predicted speed at arrival time), then correct the sum with a learned model using route features, time, weather and past error. Always be able to fall back to the simple sum.

## Spatial indexing

To find roads or places near a point, index by cell: geohash, S2 or Uber's **H3**, a hexagonal grid with 16 resolutions and 64-bit ids. Hexagons have equal distance to all six neighbours, which makes ring searches natural.

## A route, end to end

1. Snap the origin and destination to nearby road segments using the spatial index.
2. Run the hierarchical query on the current weights.
3. Produce alternatives that differ meaningfully.
4. Compute ETA with predicted speeds and the model.
5. While driving, compare position with the route; recompute when off it or traffic changes materially.

## Failure modes, rollout and cost

| Failure | Effect | Response |
|---|---|---|
| Traffic pipeline stale | wrong ETAs | historical speeds, flag staleness |
| Bad map update | impossible routes | validate, staged release, rollback |
| Region server loss | no routes there | replicas of the graph |
| Road closure | routes into it | fast edge override path |

Ship new map and weight versions like code: compare routes for a sample of real queries before and after. Cost is memory for graphs and CDN egress; offline map packs reduce both.

## Going deeper: alternatives, rerouting and freshness

**Alternative routes** must differ meaningfully. One method finds paths via intermediate points where forward and backward searches overlap, then filters out those sharing most of their length with the best one or that are much longer.

**Rerouting** at scale is its own load: an incident can make 50,000 drivers ask at once. Detect off-route on the device, batch server-side checks by road segment, and notify only drivers whose best route actually changed. Beware of herding: sending everyone down the same side street creates the next jam, so spread suggestions among near-equal routes.

## Building the map

Sources are survey vehicles, imagery, public data and user reports. A build pipeline validates connectivity (no unreachable islands, no one-way traps), computes the partitions and shortcuts, renders tiles and publishes a version. Releases are staged by region, and the previous version stays available for rollback.

## Memory, worked

A few hundred million segments at tens of bytes each is around 10 GB, plus shortcuts and weights: a continent fits in one large server's memory. So replicate for throughput, and partition only across continents, with an overlay of long-distance roads linking them.

## Debugging a bad route

"It sent me down a closed street." Reproduce with the same origin, destination, time and map version, which requires logging them and keeping recent graph versions. Then find which input was wrong: the road data (closure not recorded, one-way reversed), live traffic (stale or misread, such as parked phones looking like congestion), the turn restriction model, or the cost function preferring a shortcut no driver would choose. Fix data problems in the pipeline that produces the graph, since patching one route does not fix the next.

Watch quality from behaviour: how often drivers leave the suggested route at the same junction is a strong signal of a map error, and the gap between predicted and actual arrival time by area and hour shows where the model is poor.

## Publishing a new map safely

A bad map build can break routing for a country. Validate before release: the graph stays connected, lengths and speeds are within sane bounds, a fixed set of reference routes does not change dramatically, and key places remain reachable. Roll out region by region with the previous version ready, since servers hold the graph and its precomputed structures in memory and switching means loading both.

Precomputation is the cost of fast queries. When live traffic changes edge weights, a fully precomputed hierarchy would need rebuilding. Techniques that separate the graph's structure from its weights allow weights to be refreshed in seconds to minutes. Name that separation as the reason you chose the method.

## Memory and partitioning

A continental road graph with shortcuts occupies tens of gigabytes. Partition by region and keep a sparse layer of major roads that connects regions, so that a long route needs only the two end regions in detail plus the backbone. Route servers are then stateless apart from the loaded map, and scaled by region and query load. Cross-region queries are the edge case to describe.

## Privacy and safety

Location traces are among the most sensitive data there is. Aggregate and anonymise for traffic, drop the beginning and end of trips, require a minimum number of vehicles before reporting a speed, and set short retention for raw points. Routing also has side effects on the world, such as pushing heavy traffic through residential streets, so the cost function encodes policy. Saying so shows judgment beyond the algorithm.

## Arguing the algorithms

Plain Dijkstra is correct and too slow across a continent. A* with a distance heuristic helps and still explores much. Hierarchical precomputation answers in milliseconds at the price of build time and complexity. For a city-sized product, A* may be entirely adequate, and saying so is better than building the continental machine for a delivery app.

## Harder follow-ups, answered

**Traffic changes every minute but preprocessing takes hours. How?** Separate the graph's partitioning, which depends only on roads, from the edge weights. Recompute the shortcuts within each partition from new weights in seconds, in parallel, and swap them in atomically.

**How accurate must an arrival estimate be, and how do you improve it?** Measure error distribution by trip length, area and hour. A learned correction on top of the route's sum of edge times captures turns, lights and parking better than the graph alone. Under-promising slightly is usually preferred, which is a product choice to state.

**The destination is across an ocean. What happens?** Reject for road routing, or compose with ferry and other modes as special edges with schedules.

## The two-minute answer

"Maps are tiles served from a content delivery network, and routing is shortest path on a road graph. Plain search is too slow at continental scale, so I precompute shortcuts, keeping graph structure separate from weights so traffic can be refreshed quickly. Traffic comes from anonymised device traces matched to roads and aggregated, with minimum counts for privacy. Estimated arrival is the sum of edge times plus a learned correction. Route servers load regional graphs and scale with queries, with a backbone for long trips. New map builds are validated against reference routes and rolled out region by region. I watch off-route behaviour and estimate error to find bad data."

## Follow-up questions

**Cross-region routes?** An overlay graph of major roads connects regional graphs.

**Turn restrictions?** Model turns as edges between road segments.

**Privacy of traces?** Strip identifiers, trim trip ends, aggregate with thresholds.
