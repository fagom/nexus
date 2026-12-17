## 1
### One app, four products

You open a maps app in Bengaluru and do what everybody does:

```
1. you look at the city, pinch, zoom in          → map images
2. you type "airport"                            → place search
3. you tap Directions. a blue line appears       → routing
4. part of the line is red. "58 min"             → traffic and ETA
```

It feels like one thing. **It is four systems, with almost nothing in common**, and the most useful first move in this interview is to separate them.

### What makes them different

Ask four questions of each: what is the data, how often does it change, how heavy is one request and can the answer be cached?

| | **Map images** | **Place search** | **Routing** | **Traffic** |
|---|---|---|---|---|
| Data | Roads, parks, labels, drawn | ~200M named places | A graph of intersections | Speeds per road |
| Changes | **Weekly** | Daily | Weekly, for the roads | **Every minute** |
| One request | Fetch a file | An index lookup | **A graph search. CPU heavy** | A stream of writes |
| Same answer for everyone? | **Yes** | Mostly | **No.** Every start and end differ | Yes, per road |
| Right tool | **A CDN** | A geospatial search index | **In-memory graph servers** | **A stream pipeline** |

Read the bottom row. **A single architecture for all four would be wrong for at least three of them.**

### Numbers

```
daily users                         100 million
map tiles fetched        50 per session × 3 sessions
                         = 15 billion a day       ≈ 170,000 /s average
route requests           500 million a day        ≈   6,000 /s, peak 20,000
phones reporting location while navigating
                         5 million × 1 point per 2 s ≈ 2.5 million writes/s
road segments in the world                        ~ hundreds of millions
```

Each line points at a different difficulty:

- **170,000 tile requests a second** would be expensive to compute and are trivial to cache
- **20,000 routes a second** is a small request rate, **but each one is potentially a search over millions of intersections.** Here the problem is work per request
- **2.5 million location points a second** is a write-heavy stream where no single point matters

### Scope it

In 45 minutes you cannot do all four in depth, and saying so is a good sign. A reasonable agreement with the interviewer:

> "I'll cover tiles briefly, since it's mostly caching, treat place search as a search index and spend most of the time on routing and on traffic and ETA, which is where the interesting problems are. Does that work?"

Requirements for that scope:

- **A route across the country in under ~200 ms**
- **Routes reflect current traffic** within a few minutes
- **The ETA is trustworthy.** "58 min" should usually mean 55 to 62
- **It keeps working when traffic data is unavailable**, with worse estimates

### What is deliberately out

Naming the exclusions takes ten seconds and shows that you saw them: building the map itself from surveys and satellite imagery, street-level photography, public transport timetables, turn-by-turn voice on the device and offline maps.

### The problems, in order

| Problem | Step |
|---|---|
| Serving billions of map images cheaply | 2 |
| **Shortest path on a graph with tens of millions of nodes** | 3 |
| Making that take milliseconds | 4 |
| Knowing how fast traffic is moving right now | 5 |
| Predicting the arrival time | 6 |
| The traffic pipeline stops | 7 |

### Reading the diagram

Only two boxes: a **phone** and a **maps API.** Every one of the four products starts as an arrow between them, and the lesson is the story of each arrow needing something different behind it. **Before reading on, guess which of the four will not go through the API box at all.** (It is the tiles.)

### What an interviewer will push on

*"Design Google Maps."* Split it into tiles, place search, routing and traffic, and say in a line how each scales: CDN, search index, precomputed graph in memory and a stream pipeline. Then propose going deep on routing and ETA and confirm that is what they want.

> **New words**
> - **ETA:** estimated time of arrival.
> - **Road segment:** a stretch of road between two intersections, the basic unit for routing and traffic.
> - **Geospatial index:** a data structure for finding things by location, such as all places within 2 km.

### Check yourself

**1. Which of map images and routes is easy to cache, and why?**
Map images. Everyone looking at the same place at the same zoom needs the same picture, while nearly every route request has a different start and end.

**2. 3 million phones each report their position every 3 seconds. How many writes a second is that?**
One million.

## 2
### Don't draw the map when it is asked for

You pan the map over Indiranagar. **Where does the picture come from?**

The naive answer: the server looks up every road, park and label in that rectangle and draws an image. That is perhaps 100 ms of work, **170,000 times a second, to produce pictures that are identical to ones drawn a second earlier for somebody else.**

The roads of Indiranagar did not change between your request and theirs. **So draw them once.**

### Cut the world into squares

The map is divided into square images called **tiles**, usually 256 × 256 pixels. But a user can be looking at the whole of India or at one street, **so there is a separate grid for each zoom level.**

- **Zoom 0**: the whole world in **one** tile
- **Zoom 1**: split each side in two. **4** tiles
- **Zoom 2**: split again. **16** tiles
- Every level has four times as many as the one before

```
   zoom 0           zoom 1             zoom 2
  ┌───────┐      ┌───┬───┐        ┌─┬─┬─┬─┐
  │       │      │   │   │        ├─┼─┼─┼─┤
  │ world │  ──▶ ├───┼───┤   ──▶  ├─┼─┼─┼─┤
  │       │      │   │   │        ├─┼─┼─┼─┤
  └───────┘      └───┴───┘        └─┴─┴─┴─┘
    1 tile        4 tiles         16 tiles
```

This is the **tile pyramid.** It is a quadtree, and it gives every tile a three-number address: **zoom, column, row.**

### The phone can work out what it needs

That addressing scheme is the clever part. Given a latitude, a longitude and a zoom, **the tile is pure arithmetic.** No server is asked.

```python
import math

def tile_for(lat, lon, z):
    n = 2 ** z                       # tiles per side
    x = int((lon + 180) / 360 * n)
    r = math.radians(lat)
    y = int((1 - math.asinh(math.tan(r)) / math.pi)
            / 2 * n)
    return z, x, y

tile_for(12.9716, 77.6412, 15)   # Indiranagar
```

A phone screen covers perhaps 15 tiles. It computes the 15 addresses and fetches 15 files:

```
GET https://tiles.example.com/v412/15/23450/15200.png
```

**That is a static file.** It goes on a CDN, is served from a city near the user and never touches our servers in the common case.

### How many tiles are there?

Worth computing, because the answer changes the design:

| Zoom | Shows | Tiles worldwide |
|---:|---|---:|
| 5 | A large country | ~1,000 |
| 10 | A city | ~1 million |
| 15 | A neighbourhood | **~1 billion** |
| 18 | Individual buildings | **~69 billion** |

Drawing all 69 billion in advance would be silly. **Most of them are open ocean or desert that nobody will ever look at.** So:

- **Precompute the low zooms**, where there are few tiles and every one is popular
- **Precompute the high zooms only for busy areas**, such as cities
- **Render the rest on first request**, then cache
- **Store one copy of the plain blue tile** and point every ocean address at it

### The road changed

A new flyover opens. Some tiles are now wrong, **and they are cached in hundreds of CDN locations and on millions of phones.**

Purging all those caches is slow and unreliable. Look again at the URL: **`/v412/`.** The data version is part of the address.

```
before   /v412/15/23450/15200.png     cached for a year
after    /v413/15/23450/15200.png     a new URL. never seen. no stale copy
```

Because the content at a given URL **never changes**, it can be cached essentially for ever:

```http
Cache-Control: public, max-age=31536000, immutable
```

Publishing new map data means **rendering the changed tiles under the new version and telling clients the new version number.** Old ones age out by themselves. It is the same technique as hashed filenames for a website's JavaScript.

(In practice the version is often per region, so that a flyover in Bengaluru does not invalidate Lisbon.)

### Images or vectors?

A refinement to mention. Modern apps mostly serve **vector tiles**: the same pyramid, but each tile contains the *geometry*, roads as lines and parks as polygons, and **the phone draws it.**

| | Raster (PNG) | **Vector** |
|---|---|---|
| Size | ~20 to 50 KB | **Often much smaller** |
| Dark mode, another language | A whole new set of tiles | **Same tiles, drawn differently** |
| Rotating and smooth zoom | Labels turn upside down | **Natural** |
| Work on the phone | Almost none | Needs a GPU |

The caching story is identical.

### Traffic is not in the tiles

One separation to keep. **The red and orange lines change every minute, and the tiles are cached for a year.** So traffic is a separate, thin overlay with a short TTL, drawn on top. If it were baked into the tiles, we would have thrown away all of the caching for the sake of the fastest-changing 1% of the picture.

### Reading the diagram

A new box: **tile CDN**, with an arrow from the phone labelled *tiles*, **bypassing the maps API.** Pinch to zoom from zoom 14 to 15 and narrate: what does the phone compute, what does it request and which box answers?

### What an interviewer will push on

*"How do you serve the map itself?"* A tile pyramid addressed by zoom, x and y, so clients compute which tiles they need. Precompute popular tiles, render the long tail on demand and serve from a CDN with the data version in the URL so tiles are immutable. Keep live traffic in a separate overlay.

> **New words**
> - **Tile:** a small square piece of the map at a particular zoom level.
> - **Tile pyramid:** the set of tile grids for all zoom levels, each with four times as many tiles as the one above.
> - **Immutable URL:** an address whose content never changes, so it can be cached indefinitely.

### Check yourself

**1. How many tiles cover the world at zoom 6?**
4,096, which is 4 to the power of 6.

**2. Map data for a city is updated. How do you make sure phones stop seeing the old tiles without purging any cache?**
Publish the new tiles under a new version in the URL. Clients switch to the new URLs, which no cache has an old copy for.

## 3
### A road map is a graph

Now the interesting part. You are in Bengaluru and want to drive to Delhi. **How does a computer find the way?**

First, turn roads into something a computer can search. **Every intersection is a node. Every stretch of road between two intersections is an edge. Each edge has a cost: the seconds it takes to drive.**

```
        90 s            40 s
   A ──────────── B ──────────── C
   │              │              │
   │ 60 s         │ 200 s        │ 30 s
   │              │              │
   D ──────────── E ──────────── F
        70 s            50 s
```

"Fastest route from A to F" is now **shortest path in a weighted graph.** Reading it off: A→B→C→F costs 160. A→D→E→F costs 180. **Take the first.**

One-way streets are edges with a direction. A banned right turn is a rule on a pair of edges. The model holds up well.

### Dijkstra

The textbook algorithm is Dijkstra's, and it is worth being able to say how it works in one breath: **keep a frontier of places you can reach, and always extend from the one that is cheapest to reach so far. When the destination comes off the frontier, you have the shortest path.**

```python
import heapq

def shortest(graph, start, goal):
    best = {start: 0}
    frontier = [(0, start)]
    while frontier:
        cost, node = heapq.heappop(frontier)
        if node == goal:
            return cost
        if cost > best.get(node, float("inf")):
            continue                     # stale entry
        for nxt, seconds in graph[node]:
            c = cost + seconds
            if c < best.get(nxt, float("inf")):
                best[nxt] = c
                heapq.heappush(frontier, (c, nxt))
    return None
```

It is correct, and on the six-node graph it is instant.

### Now run it on India

How it explores matters. **Dijkstra spreads out evenly in every direction, like ink on paper.** It settles every intersection that is closer than the destination before it reaches the destination.

```
                  . . . . . . . .
              . . . . . . . . . . . .
            . . . . . . Delhi . . . . .
          . . . . . . . . ★ . . . . . . .
          . . . . . . . . . . . . . . . .
          . . . . . . . . . . . . . . . .
          . . . . . . . . ● . . . . . . .   ● Bengaluru
          . . . . . . . . . . . . . . . .
            . . . . . . . . . . . . . .     every dot is an
              . . . . . . . . . . . .       intersection it
                  . . . . . . . .           examined
```

Delhi is 2,100 km away. **So before it finds Delhi, it will have examined nearly every lane in Chennai, Hyderabad, Mumbai and Bhopal**, and a great deal of the country in the wrong direction.

Put numbers on it:

```
intersections examined           ~30 million
time per intersection            ~0.3 µs, in memory, optimised
                                 ──────────
one route                        ~9 seconds of a CPU core

requests at peak                 20,000 per second
cores needed                     180,000
```

And that is with the whole graph already in memory. **Nine seconds is 45 times the latency budget, and the fleet would be absurd.** That is the point of this step.

### A* helps, but not enough

The first improvement anyone suggests is **A\***: add an estimate of the remaining distance, the straight line to Delhi divided by a top speed, **so the search prefers nodes that are heading the right way.**

```python
priority = cost_so_far + straight_line(node, goal) / MAX_SPEED
```

The circle becomes an ellipse pointing north. It is a real gain, often several times fewer nodes. **It is still millions.** The estimate has to be optimistic to keep the answer correct, and on real roads a very optimistic estimate is a weak guide.

**Bidirectional search**, from both ends at once until the two meet, helps by another factor: two circles of half the radius have half the area of one big one. Still millions.

### What kind of fix is needed

Step back and notice two facts about this problem:

1. **The graph hardly changes.** Roads are built over years
2. **The same graph is searched half a billion times a day**

When the data is nearly static and the queries are enormous in number, **the answer is nearly always to do a great deal of work once, in advance, so that each query does very little.** That is the next step.

### Where this runs

Already we can place the component. Routing needs the graph **in memory**: a few hundred million edges at a few tens of bytes each is **tens of gigabytes**, which fits on a large server. So there is a fleet of **router** servers, each loading the graph for a region at startup and answering from RAM.

They are **stateless** in the useful sense: any router for a region can answer any query for it, so they scale by adding copies. **A database query per node would be hopeless**: 30 million round trips.

### Reading the diagram

New boxes: a **router**, marked *graph in memory*, and behind it the **road graph + shortcuts.** (The shortcuts are the next step.) Note what is between the phone and the router: the maps API. **Trace a tap on "Directions" and compare the path with that of a tile request.**

### What an interviewer will push on

*"How do you compute a route?"* Model roads as a weighted directed graph, with intersections as nodes and travel time as edge weight, held in memory on router servers. Then volunteer the problem: plain Dijkstra explores tens of millions of nodes for a cross-country query, and A* isn't enough, so preprocessing is needed.

> **New words**
> - **Weighted graph:** nodes connected by edges that each have a cost.
> - **Dijkstra's algorithm:** a shortest-path search that repeatedly extends from the cheapest node reached so far.
> - **A\*:** Dijkstra guided by an optimistic estimate of the remaining cost to the goal.

### Check yourself

**1. Why does Dijkstra examine roads in Chennai when routing from Bengaluru to Delhi?**
It settles nodes in order of cost from the start, in every direction. Chennai is far closer to Bengaluru than Delhi is, so it is explored long before Delhi is reached.

**2. Why is the road graph kept in memory and not queried from a database?**
A single search touches a very large number of nodes. A database round trip per node would take far too long.

## 4
### Think about how you would do it

Before any algorithm, ask how **you** would plan a drive from your flat in Bengaluru to a friend's house in Delhi. It is something like this:

1. Get from my lane to the main road. **Local streets**
2. Get onto NH44. **A major road**
3. **Follow NH44 for two thousand kilometres**
4. Leave it for a ring road in Delhi
5. Find their street. **Local streets again**

You did not consider a single lane in Nagpur, although you drove straight past the city. **Small roads matter near the start and near the end. In the middle, only big roads matter.**

That observation is most of the answer. The job is to teach it to the computer, in advance.

### Add shortcuts

Look at a stretch where the fastest way through is obvious:

```
before

  A ──10── B ──12── C ── 9── D ──11── E
           │        │        │
         lane     lane     lane

driving from A to E means visiting B, C and D, every single time
```

Nobody doing a long trip cares about B, C or D. **So add one new edge, straight from A to E, with cost 42**, and remember that it stands for A-B-C-D-E.

```
after

  A ═══════════════ 42 ════════════════ E      ◀── shortcut
  A ──10── B ──12── C ── 9── D ──11── E       ◀── still there
```

A long search can now **cross in one hop.** The shortest distance has not changed at all, only the number of steps to discover it.

### Do it in layers

Now repeat that systematically, **from the least important intersection to the most important.** Remove a dead-end lane junction and add shortcuts to preserve any paths through it. Then the next. Then side streets, then arterial roads, then state highways.

What emerges is a **hierarchy.** At the top are a small number of major junctions connected by very long shortcuts.

```
level 3    Bengaluru ═══════════════ Nagpur ═══════════════ Delhi
                ▲                                             │
level 2        NH44 entry                              ring road
                ▲                                             │
level 1     main road                                    main road
                ▲                                             │
level 0    your lane                                  their street
                ●                                             ●
              start                                          end
```

### The query

The search then has a very simple rule. **Search from both ends at once, and from each end only ever move upward, to more important nodes.** They meet somewhere near the top.

```python
def route(start, goal):
    up   = search(start, edges=lambda n: n.upward)
    down = search(goal,  edges=lambda n: n.upward_reverse)
    meet = min(up.keys() & down.keys(),
               key=lambda n: up[n] + down[n])
    return unpack(start, meet, goal)    # expand shortcuts
```

Because it never descends in the middle, **the lanes of Nagpur are never looked at.** At the end, the shortcuts on the answer are unpacked back into real roads, to draw the blue line and give turn-by-turn directions.

This technique is called **contraction hierarchies.**

### What it buys

| | Nodes examined | Time |
|---|---:|---:|
| Dijkstra | ~30,000,000 | ~9 s |
| A*, bidirectional | ~3,000,000 | ~1 s |
| **Contraction hierarchy** | **~500** | **~1 ms** |

**Four orders of magnitude, with exactly the same answer.** The fleet for 20,000 routes a second goes from a hundred thousand cores to a few dozen.

The price is paid in advance: **preprocessing takes from minutes to hours**, and the shortcuts roughly double the size of the graph. For data that changes weekly and is queried half a billion times a day, that is an outstanding trade.

### The catch: traffic

Now the follow-up question, which a good interviewer will ask. **The shortcut from A to E costs 42 because of the travel times when it was computed. There is now an accident between C and D.** The shortcut is wrong. So is every higher shortcut built on top of it.

And traffic changes every minute, while preprocessing takes an hour.

The answer is to **split the preprocessing in two**, which is the idea behind *customizable route planning*:

| Phase | Depends on | How often | Takes |
|---|---|---|---|
| **1. Structure**: partition the map into cells, decide which shortcuts exist | **Which roads exist** | Weekly | Hours |
| **2. Customisation**: compute what each shortcut currently costs | **Current speeds** | **Every few minutes** | **Seconds** |

Picture the map cut into cells of a few thousand intersections. For each cell, precompute the cost of crossing it **from each of its entry points to each of its exits.** An accident in Hyderabad **changes the numbers for one cell and nothing else**, so only that cell is recomputed.

```
    ┌───────────┐  ┌───────────┐  ┌───────────┐
    │  cell 1   │  │  cell 2   │  │  cell 3   │
    │           ●══●   💥      ●══●           │
    │  start    │  │ recompute │  │    goal   │
    └───────────┘  │ this one  │  └───────────┘
                   └───────────┘
```

### You don't need the name

In an interview, nobody expects you to derive these papers. **What they want to hear is the shape**: precompute shortcuts or partitions so that a query skips over most of the map, and separate the part that depends on the roads from the part that depends on traffic. If you can say that and explain why, you have it.

### Reading the diagram

No new boxes, and the change reads **+ precomputed hierarchy.** It lives in the *road graph + shortcuts* box. Ask of that box: **what has to be redone when a new flyover opens, and what when a lorry breaks down on NH44?**

### What an interviewer will push on

*"Dijkstra is too slow. What do you do? And then how do you handle live traffic?"* Precompute a hierarchy or partition with shortcut edges so a query touches hundreds of nodes. For traffic, separate the metric-independent structure, rebuilt rarely, from the shortcut weights, recomputed in seconds for the cells whose speeds changed.

> **New words**
> - **Shortcut edge:** a precomputed edge that represents a longer path, with the same total cost.
> - **Contraction hierarchy:** a preprocessing technique that orders nodes by importance and adds shortcuts, so searches only move upward.
> - **Customisation:** recomputing edge and shortcut weights for new travel times without changing the graph's structure.

### Check yourself

**1. A shortcut from P to T stands for P→Q→R→T with costs 5, 8 and 4. What is the shortcut's cost, and what changes if Q→R becomes 20?**
17. After the slowdown it must be recomputed as 29, or it would advertise a route that no longer exists at that speed.

**2. Why split preprocessing into a structure phase and a weights phase?**
The roads change rarely and traffic changes every minute. The split lets the expensive part run weekly and only a cheap part run every few minutes.

## 5
### How does anyone know that the road is slow?

At 6:40 pm your route shows the Silk Board junction in dark red. **Nobody phoned that in.** How does the system know?

**The other drivers told it, without doing anything.** Every phone that is navigating sends its position every couple of seconds. If four hundred phones on one stretch of road are all moving at 6 km/h, that stretch is jammed.

Turning that idea into a number per road is this step, and it is a classic streaming pipeline with one unusual stage.

### The raw data is bad

A location report looks like this:

```json
{ "trip": "t_9f31", "ts": "18:40:02",
  "lat": 12.91731, "lon": 77.62288, "accuracy_m": 18 }
```

Note the last field. **GPS in a city is routinely wrong by 10 to 30 metres**, more between tall buildings. Plot a few seconds of one car's reports:

```
                 ●
  ═══════════●════════════●═════   the flyover
        ●                     ●
  ───────────────●─────●────────   the service road, 15 m away
```

**Is this car on the flyover at 50 km/h, or on the service road below it at 8?** From any single point, you cannot tell. And getting it wrong would report a jam on an empty flyover.

### Map matching

The first stage of the pipeline answers that. **It takes a sequence of noisy points and finds the path along real roads that best explains all of them together.** This is **map matching.**

It uses two kinds of evidence:

- **How far each point is from a candidate road.** Closer is more likely
- **Whether the sequence is drivable.** A car cannot be on the flyover, then the service road and then the flyover again within four seconds, because there is no ramp

The second is what resolves the ambiguity. (The standard formulation is a hidden Markov model solved with the Viterbi algorithm. The intuition is enough.)

```
in    (12.91731, 77.62288) 18:40:02
      (12.91744, 77.62301) 18:40:04
      (12.91752, 77.62325) 18:40:06

out   segment 88213 (service road), 31 m in 4 s  →  28 km/h
```

### Aggregate per road segment

The output of matching is **observations**: *a car covered segment 88213 at 28 km/h at 18:40.* The next stage is one you have built before, in the ad click lesson: **key by segment, window by time, aggregate.**

```python
(observations
   .key_by(lambda o: o.segment)
   .window(Sliding(minutes=5, every=minutes(1)))
   .aggregate(median_speed)
   .filter(lambda r: r.devices >= MIN_DEVICES)
   .sink(edge_speeds))
```

Three choices in there deserve a sentence each:

- **Median, and not mean.** One car parked at a chai stall with navigation still running reports 0 km/h. The median ignores it
- **A sliding five-minute window**, recomputed every minute. One minute alone has too few cars on most roads, and a traffic light makes it noisy
- **A minimum number of devices.** One car is an anecdote. (It is also a privacy matter, which returns in step 7)

### Size

```
in     2.5 million points a second
       × ~100 bytes                         ≈ 250 MB/s
out    speeds for the segments that had traffic
       ~5 million segments, once a minute   ≈ 80,000 rows/s
```

Partition the stream by geography, so that one worker sees all the cars on a given road. **A city is a natural unit**, with very large cities split further.

### Feed it back into routing

The result is a table: **segment → current speed.** It has two consumers:

- **The red and orange overlay** on the map
- **The routers.** Every minute or two, they pull the changed speeds and run the customisation from step 4: recompute the edge weights and the shortcuts for the affected cells

```
phones ──▶ location  ──▶  map       ──▶  speed per   ──▶  routers
           stream         matching       segment          (new weights)
  ▲                                                          │
  └──────────────  better routes for the same phones  ◀──────┘
```

Notice the loop. **The people using the product are the sensor for the product.**

### And notice the other loop

A subtle point that is good to raise. Silk Board is jammed, so we reroute **everybody** through a quiet residential road. **In five minutes, the residential road is jammed**, by us, and Silk Board clears. So we send everybody back.

The router's output changes its own input. Real systems damp this: **spread drivers over several near-equal routes**, require a meaningful saving before rerouting someone already driving and account for the traffic they are about to create.

### Reading the diagram

Three new boxes in a row: **location stream**, **map matching** and **edge speeds**, with the last arrow going into the router, labelled *weights.* Start from a phone on the service road at Silk Board **and follow its GPS point all the way round until it changes the route on somebody else's phone.** Estimate how many minutes that took.

### What an interviewer will push on

*"Where does live traffic come from?"* Location traces from navigating phones. A stream job map-matches the noisy points to road segments, computes a median speed per segment over a sliding window with a minimum device count and publishes the speeds, which routers apply as new edge weights every minute or two.

> **New words**
> - **Map matching:** inferring which road a vehicle was on from a sequence of noisy GPS points.
> - **Sliding window:** a time window that moves forward in steps smaller than its length, so consecutive windows overlap.

### Check yourself

**1. A segment has speed observations of 0, 31, 33, 35 and 36 km/h. Why use the median?**
The median is 33, which reflects traffic. The mean is 27, pulled down by one stopped vehicle.

**2. Why match a sequence of points to roads instead of snapping each point to its nearest road?**
With GPS error, the nearest road to a single point is often wrong, for example below a flyover. The sequence has to form a drivable path, which rules out most wrong answers.

## 6
### "58 min"

The last number on the screen is the one people judge the product by. **You tell your family you will be home at 7:40. Was it true?**

### The obvious way

Once you have a route, it is a list of road segments. You know the length of each and its current speed. **Add up the times.**

```
segment          length   speed now   time
home → ORR        2 km     20 km/h     6 min
ORR              14 km     42 km/h    20 min
NH44 to airport  22 km     66 km/h    20 min
airport road      4 km     40 km/h     6 min
                                      ──────
                                      52 min
```

It is a reasonable first answer, **and it will be wrong in a systematic way.**

### Problem 1: you will not be there now

Look at the third row. It uses the speed on NH44 **now, at 5:30 pm.** But you will not reach NH44 until **5:56**, and by then the evening rush will have started there.

**The speed that matters for a road is its speed at the time you arrive at it.** So walk the route forward in time, and ask for each segment's speed at the predicted moment of entry.

```python
def travel_time(route, depart):
    t = depart
    for seg in route:
        speed = predict_speed(seg, at=t)
        t += seg.length / speed
    return t - depart
```

Where does `predict_speed` come from? **A blend of two sources:**

- **For the next few minutes, the live speed** is the best predictor
- **Further out, history**: *NH44, northbound, Thursdays at 6 pm* has been measured a thousand times
- In between, a weighted mix that shifts from the first to the second

```
entering in     live   historical
    2 min        95%        5%
   15 min        60%       40%
   60 min        15%       85%
```

With that, NH44 at 5:56 is predicted at 48 km/h and takes 27 minutes. **The total becomes 59.**

### Problem 2: a route is more than its roads

Even with perfect speeds, the sum is off, because time is spent **between** segments and at the ends:

- Waiting to turn right across traffic
- A long red light at a particular junction
- The toll plaza
- **Finding parking**, or the queue at the airport's departure ramp
- Rain

Nobody can enumerate these by hand. **But we have millions of completed trips, and for each we know what we predicted and how long it really took.** That is a supervised learning problem.

So a **model corrects the sum.** It is given the base estimate and features of the trip, and it predicts the residual.

```python
features = {
    "base_seconds":   3540,
    "right_turns":    4,
    "signals":        11,
    "tolls":          1,
    "hour":           17,
    "weekday":        3,
    "raining":        True,
    "destination":    "airport",
}
eta = base_seconds + model.predict(features)   # +4 min
```

A gradient-boosted tree model does this well and answers in under a millisecond.

### Keep the two questions apart

This is the callout, and it is the most valuable sentence in the step:

> **Separate finding the route from estimating its time.**

They feel like one problem and they have different needs:

| | **Finding the route** | **Estimating its time** |
|---|---|---|
| Method | Graph search with precomputed shortcuts | Forward simulation, plus a learned model |
| Runs over | **Millions of possible paths** | **Two or three finished candidates** |
| Time available per path | Microseconds | Milliseconds. **Plenty** |
| Features | Edge weights only | Weather, hour, turns, history, anything |
| Changes | Rarely | **A new model every week, safely** |

If you put the model **inside** the search, it would be called millions of times per request, and the shortcuts would stop working, since the cost of an edge would depend on the whole path. **So the router proposes a few good routes with simple weights, and the ETA service scores them** with the expensive model and picks which to show first.

It is the same two-stage shape as recommendations: **cheap over everything, then expensive over a few.**

### How do you know it is any good?

Measure predicted against actual, on completed trips, continuously. And choose the metric with the user in mind, **because the two directions of error are not equal**: arriving five minutes early is pleasant, and arriving five minutes late can mean a missed flight.

```
ETA quality, last 7 days, trips over 30 min

within ±10% of actual             84%
late by more than 10 min         3.1%    ◀── the number to drive down
median absolute error            3 min
```

Break it down by city, hour and trip length. **An excellent global average can hide a city where the estimate is useless.** And for trips such as to an airport, showing a range, *55 to 70 min*, is more honest than one number.

### Reading the diagram

A new box: **ETA model**, after the router. Note the direction of the arrow. **Routes go from the router into the model, and the model does not sit inside the router.** Ask for directions to the airport at 5:30 and narrate: which box decides that you take NH44, and which decides that it says 59?

### What an interviewer will push on

*"How do you compute the ETA?"* Walk the chosen route forward in time using predicted speeds at the moment each segment is entered, blending live and historical data, then correct the total with a model trained on completed trips for turns, signals, weather and similar. Keep it separate from route search, and measure error against actual arrivals.

> **New words**
> - **Time-dependent travel time:** the time to traverse a road as a function of when you start traversing it.
> - **Residual:** the difference between a base prediction and the actual value, which a second model can learn to predict.

### Check yourself

**1. A 30 km motorway stretch runs at 90 km/h now and typically at 45 km/h at 6 pm. You will enter it at 6 pm. What is the difference between the naive and the time-dependent estimate?**
20 minutes against 40 minutes.

**2. Why not use the ML model as the edge cost inside the route search?**
The search evaluates a very large number of partial paths and relies on precomputed edge and shortcut costs. A model call per edge, depending on path-wide features, would be far too slow and would break the precomputation.

## 7
### 6:15 pm, Friday, and the traffic data stops

A bad deploy takes out the map matching job. **No speeds have been published for 25 minutes.** It is the worst hour of the week to lose traffic data.

What should the product do?

### The dangerous answer is to do nothing

If nobody thought about this, here is what happens. **The routers keep the last weights they received**, from 5:50 pm, and go on using them as though they were current.

At 5:50, the flyover was clear. At 6:15 there is a two-kilometre tailback on it. **The app confidently sends thousands of people into it, shows the road in green and promises 31 minutes.**

Nothing has errored. Every request returns 200. **Stale data presented as live data is worse than no data**, because people trust it.

### Know how old it is

So the first requirement is small: **every speed carries a timestamp, and consumers check it.**

```python
def speed_for(seg, at, now):
    live = edge_speeds.get(seg)
    if live and now - live.measured_at < MAX_AGE:
        w = live_weight(now - live.measured_at)
        return (w * live.speed
                + (1 - w) * historical(seg, at))
    return historical(seg, at)
```

Read what it does as the outage develops:

```
6:15   data is 25 min old    weight on live falls
6:20   data is 30 min old    past MAX_AGE → historical only
7:40   pipeline is fixed     fresh data → live again, by itself
```

**It fades from live to history as the data ages, with no human involved and no switch to flip.**

### History is a very good fallback

This is what makes the degraded mode acceptable. *Fridays at 6:15 pm on the Outer Ring Road* is extremely predictable. **A router using historical speeds will know that the road is slow.** What it will miss is the unusual: today's accident, today's protest march.

So the product becomes **somewhat worse, in a way that is easy to describe**, and keeps working.

### And say so

The second half of the step's summary. **Tell the user.** The coloured traffic overlay is hidden, since it would be a claim we cannot support, and a line appears:

```
┌──────────────────────────────────┐
│  58 min   via Outer Ring Road    │
│  Live traffic unavailable.       │
│  Estimate based on typical times │
└──────────────────────────────────┘
```

A person with a flight to catch will now leave twenty minutes earlier. **That is a good outcome which only honesty produces.**

### A ladder

It generalises into a list to have ready, from best to worst:

| What has failed | What the user gets |
|---|---|
| Nothing | Live routes, live ETA |
| **The traffic pipeline** | Routes and ETA from **typical speeds**, labelled |
| The ETA model | The plain sum of segment times. Slightly worse |
| **The routers in a region** | Routers in another region, **with higher latency** |
| All routing | **The map and search still work.** An already-started trip continues on the phone, which has its route |
| Our servers entirely | **Cached tiles and downloaded offline maps** |

Each of the four systems from step 1 fails separately. **That was the reward for separating them.**

### Find out before the users do

And an operational line: **alert on freshness, and not only on errors.** The broken job above was not serving errors. It was serving nothing.

```python
lag = now - max(s.measured_at for s in edge_speeds.sample())
if lag > minutes(5):
    page(f"traffic data for {city} is {lag} old")
```

*"How old is the newest data?"* is the single most useful health check for any pipeline.

### The privacy rule

The callout for this last step is about something else, and it is important enough that you should raise it yourself. **The traffic system is built from people's location traces.** That is about as sensitive as data gets.

Consider what a published speed can reveal. It is 3 am, and a lane leading to one farmhouse shows **"current speed: 34 km/h".** **That says that somebody has just driven to that house.** With one car on a road, the aggregate is that car.

> **Publish a road's speed only with enough distinct devices.**

That is the `devices >= MIN_DEVICES` filter from step 5, and it is a form of **k-anonymity**: no published number may describe fewer than *k* people. Distinct devices, note, since one car sending a hundred points is still one person.

Alongside it:

- **Trip ids are random and rotate**, and are not linked to accounts in the traffic pipeline
- **The first and last few hundred metres of every trip are dropped**, because that is where people live
- **Raw traces are deleted after a short period.** Only aggregates are kept

### The whole answer, in one minute

> "I'd split it into four systems. Tiles are a versioned pyramid of immutable files on a CDN, and place search is a geospatial index. Routing runs on servers holding the road graph in memory, with precomputed shortcuts so a query touches hundreds of nodes and shortcut weights recomputed as traffic changes. Traffic comes from map-matching phone traces and taking a median speed per segment, published only with enough distinct devices. ETA walks the route with predicted speeds and corrects it with a learned model. If live data goes stale we fall back to historical speeds and tell the user."

### Reading the diagram

The complete system. **Cross out the *map matching* box** and follow the consequences to the right: which box stops receiving, which box must notice and what does the phone display? **Then cross out the router instead, and list what on the screen still works.**

### What an interviewer will push on

*"What happens if the traffic pipeline goes down?"* Speeds are timestamped, so routers decay toward historical speeds as the data ages and the app labels the estimate as based on typical traffic. I'd alert on data freshness, since a stalled pipeline produces no errors. And I'd mention that published speeds need a minimum device count for privacy.

> **New words**
> - **Graceful degradation:** continuing to provide a reduced but useful service when a dependency fails.
> - **k-anonymity:** releasing data only when each published value is derived from at least k individuals.

### Check yourself

**1. A traffic pipeline stalls but returns no errors. Which alert would catch it?**
An alert on the age of the newest published speed.

**2. Why should a road with a single navigating vehicle show no live speed?**
The "aggregate" would be that one person's movement, which could reveal where they are or where they live.

**3. Why is falling back to historical speeds better than continuing to use the last live values?**
The last live values describe a moment that has passed and become more wrong over time while looking current. Historical values for this hour and weekday are a sound estimate.
