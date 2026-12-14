## 1
Tiles are read-heavy static files, search is an index, routing is computation on a graph and traffic is a stream. Design them separately. Ask which of them the interviewer wants, since each could fill the hour.

## 2
Zoom level 0 is one image and each level has four times as many. A CDN serves them, and a new map version gets new URLs. Vector tiles are smaller and can be styled on the device.

## 3
A naive shortest path explores in all directions. For a long route that takes seconds, far too slow for millions of requests. The A* heuristic helps, but not enough at continental scale.

## 4
Shortcuts between important junctions are computed offline, so a query climbs to motorways, travels and descends near the destination, in milliseconds. Traffic changes weights, so keep the structure and refresh the numbers on top.

## 5
Phones report positions, which are matched to road segments. Averaging many gives current speed; privacy requires aggregating and discarding identities. Discard traces that are stationary or walking, or they look like jams.

## 6
A segment an hour into the journey will not look as it does now. Combine history by time of day with live conditions. The estimate improves as the trip proceeds and is recalculated.

## 7
Routes still work with typical speeds. Saying the estimate is without live traffic is better than presenting stale data as current. Alert when data age grows, since users cannot tell that it is stale.
