## 1
### Four minutes away

Imran finishes work at 9:30 pm in Bengaluru, opens an app and taps **Book.** Within a few seconds it says: *Suresh, white Dzire, 4 minutes away.*

In those seconds, the system had to find the drivers near him out of **hundreds of thousands moving around the country**, decide which of them could reach him soonest, ask one and make sure nobody else was being promised the same car. This lesson builds that.

### Scope

- Drivers' phones report their location while they are online
- A rider requests a ride and is **matched with a nearby driver**
- A driver gets an **offer**, and accepts or declines
- Out of scope unless asked: payments, ratings, drawing the map and pooling

### Numbers, and the surprise in them

```
drivers online at peak       5 million
each reports its location    every 4 seconds

location updates
  5,000,000 / 4              = 1.25 million writes per second

rides requested
  20 million a day           ≈ 230 per second
  peak                       ≈ 1,000 per second
```

Put the last two numbers next to each other. **Location updates outnumber ride requests by more than a thousand to one.**

That one comparison splits the system into two problems with opposite characters:

| | Location tracking | Matching and trips |
|---|---|---|
| Volume | **1.25 million writes a second** | ~1,000 requests a second |
| If one item is lost | **Nothing.** Another arrives in 4 seconds | A rider is stranded, or two riders get one car |
| How long the data matters | Seconds | Years |
| So it wants | **Memory, speed, no transactions** | **A database, transactions, care** |

Saying this in the first five minutes is most of a good answer. **A candidate who puts location updates into Postgres has lost the problem**, and so has one who puts trip state into an in-memory map.

### Why not a database for locations?

Spell it out once. 1.25 million `UPDATE drivers SET lat, lng` a second would mean:

- Each write is logged to disk and replicated, **for a value that will be worthless in 4 seconds**
- Spatial indexes must be rewritten on every move
- We would need hundreds of database machines to durably store something **nobody will ever read from disk**

The current position of a driver is **ephemeral state.** If the server holding it restarted, the correct recovery procedure would be: wait 4 seconds.

### What one update looks like

```json
{
  "driver": "d_8812",
  "lat": 12.97160,
  "lng": 77.59460,
  "heading": 214,
  "status": "available",
  "ts": 1797523802
}
```

About 100 bytes, over a connection that the driver app keeps open, so there is no handshake per update. Total: 1.25M × 100 bytes ≈ **125 MB a second.** The bandwidth is unremarkable. The operation count is the challenge, and it is handled by spreading drivers over many location servers.

And the current state of everybody is tiny: **5 million drivers × 100 bytes = 500 MB.** The whole fleet's positions would fit in one machine's memory. Hold on to that.

### Reading the diagram

Three boxes: **drivers, every 4 s**, a **location service, 1.25M updates/s**, and a **rider** who is not connected to anything yet. The missing piece is the question the rider will ask, *who is near me?*, and a structure that can answer it.

### What an interviewer will push on

*"Design Uber."* Do the arithmetic first and use it to split the problem: a very high volume of disposable location writes served from memory, and a low volume of matches and trips that need transactional correctness. Then go into the geospatial index.

> **New words**
> - **Ephemeral state:** data that is only useful briefly and can be rebuilt from new input if lost.
> - **Dispatch:** choosing a driver for a ride request and offering it to them.

### Check yourself

**1. 2 million drivers report every 5 seconds. How many writes a second is that?**
400,000.

**2. A location server crashes and loses all the positions it held. How serious is it?**
Not very. Drivers report again within seconds and the state rebuilds itself. Losing trip records would be serious.

## 2
### "Who is near me?" is harder than it sounds

Imran is at latitude 12.9716, longitude 77.5946. Which drivers are within 2 km?

### The obvious query

```sql
SELECT id FROM drivers
WHERE distance(lat, lng, 12.9716, 77.5946) < 2000;
```

To answer it, the machine must **compute a distance to every driver there is**, 5 million calculations, including for drivers in Guwahati. A thousand times a second.

An index on latitude helps less than you would hope: it narrows the search to **a horizontal strip around the whole planet.** Adding one on longitude gives a second, separate strip. The difficulty is that ordinary indexes sort by one dimension, and nearness is two-dimensional.

### Cut the map into cells

The idea that solves it is what a paper street atlas does. **Divide the map into a grid, and give each square a name.** Then file every driver under the name of the square they are in.

```
        ┌────────┬────────┬────────┐
        │  A1    │  A2    │  A3    │
        │    🚗  │        │ 🚗     │
        ├────────┼────────┼────────┤
        │  B1    │  B2    │  B3    │
        │        │ 🚗 📍  │   🚗   │
        ├────────┼────────┼────────┤
        │  C1    │  C2    │  C3    │
        │  🚗    │        │        │
        └────────┴────────┴────────┘
                   📍 Imran, in B2
```

Imran is in B2. **To find drivers near him, look in B2.** No distances computed, no other drivers touched. It is a hash map lookup:

```python
drivers_in = {
    "B2": {"d_8812"},
    "A1": {"d_1201"},
    "B3": {"d_4471"},
}
```

### The edge problem

Before feeling pleased, look at where Imran could be standing. **If he is at the right-hand edge of B2, a driver 30 metres away may be in B3.** Searching only his own cell would miss the best car in the city.

So the rule is: **search his cell and the eight around it.** Then compute real distances for that handful of candidates and sort.

```python
def nearby(lat, lng, k=10):
    home = cell_of(lat, lng)
    candidates = set()
    for c in [home, *neighbours(home)]:
        candidates |= drivers_in.get(c, set())
    return sorted(candidates,
                  key=lambda d: distance(d, lat, lng))[:k]
```

From 5 million distance calculations to perhaps **40.** That is the whole trick: **use the grid to get a small candidate set cheaply, then be precise on the candidates.**

If nine cells contain too few drivers, at 4 am in a suburb, widen by another ring.

### Where the cell names come from

You do not invent the grid. Two systems are worth knowing by name.

**Geohash** turns a latitude and longitude into a short string, by repeatedly halving the world. Its useful property is that **a longer string is a smaller cell, and nearby places usually share a prefix.**

| Geohash | Cell size, roughly |
|---|---|
| `tdr1` | 39 km × 20 km. A city |
| `tdr1v` | 5 km × 5 km |
| `tdr1v9` | **1.2 km × 600 m. Good for finding cars** |
| `tdr1v9q` | 150 m × 150 m |

("Usually", because two points on opposite sides of a cell boundary can have quite different strings. That is the edge problem again, and the neighbours search handles it.)

**H3**, which Uber built and open-sourced, uses **hexagons.** Their advantage is that all six neighbours of a hexagon are at the same distance from it, whereas a square's diagonal neighbours are farther than its side ones. For "expand outwards by one ring" that is cleaner.

Either is a fine answer. A **quadtree**, which subdivides only where there are many points, is the third one you may be asked about.

### Keeping it up to date

When a location update arrives:

```python
def on_update(driver, lat, lng):
    new = cell_of(lat, lng)
    old = cell_for_driver.get(driver)
    if new != old:
        if old:
            drivers_in[old].discard(driver)
        drivers_in.setdefault(new, set()).add(driver)
        cell_for_driver[driver] = new
    position[driver] = (lat, lng, now())
```

Notice the `if`. A car takes a minute or more to cross a 1 km cell, so **most updates do not change the cell at all** and are just an overwrite of two numbers. That is what makes 1.25 million a second comfortable in memory.

One more line in any real version: **drivers who have not reported for 30 seconds are removed.** A phone that died must not be offered rides.

### Reading the diagram

A new box: **geo index, in memory**, fed by the location service. Now you can say what is inside it: a map from cell to drivers, and a map from driver to position. Narrate Suresh driving across a cell boundary, and then Imran pressing Book.

### What an interviewer will push on

*"How do you find the nearest drivers efficiently?"* Index drivers by geospatial cell, geohash or H3, in memory. Query the rider's cell and its neighbours, then compute exact distance or ETA on the few candidates. Mention the boundary case, because it is the standard follow-up.

> **New words**
> - **Geospatial index:** a structure for finding items by location without examining all of them.
> - **Geohash:** an encoding of a location as a string, where longer strings denote smaller cells.
> - **H3:** a geospatial grid system made of hexagonal cells.
> - **Quadtree:** a tree that recursively divides space into four, going deeper where there are more points.

### Check yourself

**1. Why search the neighbouring cells as well as the rider's own?**
A rider near a cell boundary may have the closest drivers just across it.

**2. Why is a separate index on latitude and on longitude a poor answer?**
Each narrows the search to a long strip, and most points in either strip are far away. The query needs both dimensions indexed together, which cells provide.

## 3
### Data that is useless in four seconds, and valuable in a year

We said that a location update is disposable. That is true **for matching.** Then three colleagues come by.

- **The pricing team** wants to know where demand exceeded supply last Friday evening
- **The ETA team** wants to know how long it *actually* takes to drive from Koramangala to Indiranagar at 7 pm, and the best source imaginable is millions of cars that just did it
- **Safety** has a complaint from a passenger who says the driver took a long detour down an empty road at midnight, and **needs to know what route the car took**

All three need the history. And the geo index holds only *now*: every update overwrites the previous one.

### The wrong fix

Make the location service also write each update to a database. That puts 1.25 million durable writes a second back into the hot path, **and ties the speed of matching to the health of an analytics database.** On the day that database is slow, riders cannot get cars.

### Split the stream

The update has two consumers with different needs, so give it two paths.

```
                          ┌──▶ geo index (memory)       "where is d_8812 now?"
drivers ──▶ location ─────┤     synchronous, µs
            service       │
                          └──▶ location stream (log)    "where has d_8812 been?"
                                asynchronous
                                    │
                                    ├──▶ ETA models
                                    ├──▶ pricing, heatmaps
                                    └──▶ trip history, audits
```

The service **updates memory and appends to a log** such as Kafka. The append is asynchronous and batched, and matching never waits for it. Each downstream team reads the log at its own pace.

This is the same shape as analytics in the URL shortener and search logs in typeahead: **serve from a fast structure, record to a log, derive everything else from the log.**

### How to partition it

Kafka preserves order within a partition, so the key matters. **Key by driver id.** All of Suresh's points then arrive in order on one partition, which is what you need to reconstruct a route.

Keying by city sounds natural and gives you one enormous partition for Bengaluru and a tiny one for Shillong.

### Make it smaller

125 MB a second is about **10 TB a day.** Most of it is redundant, and a few cheap decisions cut it a great deal:

- **Do not record idle drivers at full rate.** A car parked at a chai stall for 40 minutes needs one point and not 600
- **Batch and compress.** Consecutive points from one car are nearly identical, so they compress extremely well
- **Downsample with age.** Full resolution for trips for a few months, coarse aggregates after that
- **Keep on-trip points at full resolution**, since they are the ones that settle fare disputes and safety cases

### Who is allowed to read it

This deserves a sentence in an interview and a great deal more in real life. **A history of where a person has been is among the most sensitive data a company can hold.** It reveals homes, hospitals, places of worship and relationships.

So: encryption, short retention for anything identifiable, **access that is logged and granted per case** and aggregates for analysts in place of raw traces. Uber had a well-known scandal over employees looking up riders' movements. Raising this unprompted is a staff-level signal.

### GPS lies

One practical note for whoever consumes the stream. In a city, GPS readings jump by 50 metres off buildings, put cars in lakes and place them on a flyover when they are under it. Consumers that compute distance or routes run **map matching** first: snapping the sequence of noisy points to the most plausible path along real roads. A fare computed by naively summing raw points will be too high.

### Reading the diagram

A new box: **location stream**, with its own arrow from the location service. The service now has two outputs. Ask of each: what happens to a rider pressing Book if this box is down for ten minutes? The answers should be very different.

### What an interviewer will push on

*"Where do location updates get stored?"* Current positions in memory for matching. History goes asynchronously to a log partitioned by driver, feeding ETA, pricing and audit consumers, with downsampling and tight access controls. The matching path never waits for the durable write.

> **New words**
> - **Downsampling:** keeping fewer data points, for example one per minute in place of one every four seconds.
> - **Map matching:** aligning noisy GPS points to the most likely path on the road network.

### Check yourself

**1. Why key the location stream by driver id?**
Order is preserved within a partition, so one driver's points stay in sequence, which is needed to reconstruct their route.

**2. The Kafka cluster is unavailable for five minutes. Should riders still be able to book?**
Yes. Matching reads the in-memory index. The history path is separate and can buffer or lose some points without affecting it.

## 4
### The nearest car is often the wrong car

Imran presses Book. The geo index returns three candidates within a kilometre:

```
d_8812  Suresh   600 m away
d_4471  Farida   450 m away
d_1201  John     900 m away
```

Send Farida, obviously. She is closest.

**Farida is on the other side of a railway line.** The nearest crossing is 2 km north. She is 450 metres away and **14 minutes** away. Suresh, at 600 metres on Imran's side of the road, is **4 minutes** away.

### Distance finds candidates. Time chooses

What the rider experiences is waiting, so rank by **estimated time of arrival by road**: one-way streets, U-turns, traffic right now and railway lines included.

That calculation is expensive compared with a distance, tens of milliseconds against microseconds, and it cannot be run for every driver in the city. So dispatch works as a **funnel**:

| Stage | Candidates left | Cost each | Uses |
|---|---:|---|---|
| All online drivers in the city | 60,000 | | |
| **Geo index**: cell + neighbours | ~40 | Microseconds | Step 2 |
| **Filters**: available, right vehicle type, fresh location | ~15 | Microseconds | In memory |
| **Straight-line distance**, keep the closest | 8 | Microseconds | Arithmetic |
| **Road ETA**, in one batched call | **8** | Milliseconds | Routing service |
| **Pick the best** | **1** | | |

Each stage is more accurate and more expensive than the one before, and **runs on fewer items.** This cheap-to-expensive funnel is the same shape as search and recommendation systems, and naming that is useful.

```python
def candidates(req):
    near = geo.nearby(req.lat, req.lng, k=40)
    ok = [d for d in near
          if d.available
          and d.vehicle == req.vehicle
          and now() - d.seen < 15]
    shortlist = ok[:8]
    etas = routing.eta_many(shortlist, req.pickup,
                            timeout=0.3)
    return sorted(shortlist, key=lambda d: etas[d])
```

Note the `timeout`. **If the routing service is slow, fall back to straight-line distance.** A slightly worse match now beats a perfect match after ten seconds.

### Then ask the driver

Having chosen Suresh, dispatch sends an **offer**: *pickup 4 minutes away, accept?* He has about 15 seconds. So a ride moves through states:

```
requested ──▶ offered ──▶ accepted ──▶ arrived ──▶ on_trip ──▶ completed
                 │
                 └── declined or timed out ──▶ offer to the next candidate
```

This is a **state machine**, and it is the part of the system that lives in a real database. Every transition is a durable write. Ten minutes from now, when Suresh's phone and Imran's phone both lose signal in a basement, **the database is what knows that they are on a trip together.**

### Greedy is not always best

A refinement that makes a good discussion. Two riders request at nearly the same moment, and there are two drivers.

```
            to rider A    to rider B
driver 1       3 min         4 min
driver 2       4 min        15 min
```

Serve A first, greedily: A takes driver 1 at 3 minutes, **and B is left with driver 2 at 15.** Total waiting: 18 minutes.

Look at both at once: **A gets driver 2 at 4 and B gets driver 1 at 4.** Total: 8 minutes.

So large platforms collect requests in an area for **a second or two and solve the assignment together.** This is batched matching. It costs a little latency and improves waiting times noticeably when demand is high. Offer it as an improvement after the simple version works.

### Who owns the decision

The dispatch service is **stateless**: it reads the index, calls routing and writes to the trips database. Any instance can handle any request. That is convenient, **and it creates an obvious danger**: two instances, handling two riders, can both look at the index in the same second and both decide that Suresh is the best available driver.

They will both be right. That is the next step.

### Reading the diagram

The diagram has grown: **dispatch, rank by ETA**, with three arrows out, to the index for *nearby cells*, to **routing / ETA** and to **trips.** Follow Imran's request along them in order. Read the label on trips too, `CAS driver: available → offered`, and hold it for the next step.

### What an interviewer will push on

*"How do you pick which driver to send?"* A funnel: geospatial index for candidates, cheap filters, then road ETA on a small shortlist, then an offer with a timeout. Mention that nearest by distance can be far by road, and batched matching if they want to go deeper.

> **New words**
> - **ETA:** estimated time of arrival.
> - **State machine:** a model in which an entity is in one of a set of states and moves between them by defined transitions.
> - **Batched matching:** assigning several pending requests to drivers together and not one at a time.

### Check yourself

**1. Why not compute road ETA for every driver in the city?**
It is thousands of times more expensive than a cell lookup. Narrow to a handful of nearby candidates first and compute ETA only for those.

**2. The routing service is timing out. What should dispatch do?**
Fall back to ranking by straight-line distance so that rides can still be matched.

## 5
### Two riders, one Suresh

9:30:04.120 pm. **Imran** presses Book. Dispatch server 3 looks at the index and picks Suresh.

9:30:04.135. **Anita**, one street away, presses Book. Dispatch server 11 looks at the index and picks Suresh.

Both decisions were correct when they were made. If nothing intervenes, **both riders see "Suresh is 4 minutes away", and one of them is going to stand on a pavement at night waiting for a car that is not coming.**

### Why the index cannot prevent it

The index says Suresh is available. It is an in-memory view that is updated asynchronously and read by many servers at once. **It is a good place to find candidates and a bad place to make a promise.**

The promise needs one authority, and a check and a change that happen as a single action.

### Reserve the driver first

Before sending an offer, dispatch must **claim** the driver in the trips database, conditionally:

```sql
UPDATE drivers
SET    status = 'offered',
       trip_id = 'trip_imran'
WHERE  id = 'd_8812'
AND    status = 'available';
```

Read the last line. It only matches if he is **still** available. Replay the race:

| Time | Server 3, for Imran | Server 11, for Anita | Suresh's row |
|---|---|---|---|
| .120 | chooses Suresh | | `available` |
| .135 | | chooses Suresh | `available` |
| .140 | runs the update. **1 row changed** | | `offered` to Imran |
| .141 | | runs the update. **0 rows changed** | `offered` to Imran |
| .150 | sends Suresh the offer | **moves on to Farida** | |

The database applies the two updates one after the other. **Exactly one can find `available`.** The loser learns that from the row count and tries its next candidate. Nobody is double-promised.

```python
def offer_first_free(trip, candidates):
    for d in candidates:
        if trips.claim(d.id, trip.id):   # the UPDATE above
            notify(d, trip, expires_in=15)
            return d
    return None                          # widen the search
```

This is a **compare-and-set**: change the value only if it is still what I expect. You could also take a lock with `SELECT ... FOR UPDATE`. The conditional update is shorter and holds nothing while we talk to a phone.

### The claim needs a timeout

Suresh's phone is in his pocket and he does not see the offer. Or it has no signal. **Without care, he stays `offered` for ever**, invisible to every other rider, earning nothing.

So the claim carries an expiry, and it is honoured in the condition itself:

```sql
UPDATE drivers
SET    status = 'offered',
       trip_id = :trip,
       offer_expires = now() + interval '15 seconds'
WHERE  id = :driver
AND   (status = 'available'
   OR (status = 'offered' AND offer_expires < now()));
```

An expired offer is as good as no offer. This does not depend on a cleanup job having run.

### And accepting is conditional too

There is one more race, at the other end of the 15 seconds. At second 14.8, Suresh taps **Accept.** His connection is slow and the request arrives at second 16.3, **by which time the offer expired and he has been offered Anita's ride.**

So accept names the trip it is accepting:

```sql
UPDATE drivers
SET    status = 'on_trip'
WHERE  id = 'd_8812'
AND    status = 'offered'
AND    trip_id = 'trip_imran'
AND    offer_expires > now();
```

Zero rows: he is told the ride is no longer available. **Every transition in the state machine is guarded by the state it expects to leave.**

### Partition by city

The callout. The trips database sounds like a global bottleneck and is not, because of a property of the domain: **a rider in Bengaluru is never matched with a driver in Pune.**

So shard everything, index, dispatch and trips, **by city or region.** Each shard handles perhaps a hundred matches a second, which is nothing. Transactions stay local to one shard. And failures are contained: **a bad deploy or a database incident in one region leaves the other cities running.**

Few problems shard this cleanly, and it is worth saying why this one does.

### Reading the diagram

No new boxes. It is the arrow from dispatch to **trips**, and the label that has been sitting on that box: **CAS driver: available → offered.** Narrate 9:30:04 on the diagram, with two riders, and say which arrow decides the outcome.

### What an interviewer will push on

*"Two riders request at the same time and the same driver is nearest to both. What happens?"* Both dispatchers may select them, but only one can claim them: a conditional update from available to offered. The other gets zero rows and tries the next candidate. Add the offer timeout and the guard on accept.

> **New words**
> - **Compare-and-set (CAS):** an atomic operation that changes a value only if it currently equals an expected value.
> - **Claim:** a temporary, exclusive reservation of a resource.

### Check yourself

**1. A dispatcher reads that a driver is available, then separately writes that the driver is offered. What is wrong?**
Another dispatcher can do the same between the read and the write. The condition must be part of the update itself.

**2. Why does partitioning by city work so well here?**
Matches only happen between riders and drivers in the same area, so almost no operation needs data from two partitions.

## 6
### The life of one offer

The previous step found the race and the tool. This one slows down and walks a single offer through every way it can end, because **in an interview, the follow-up questions about this system are almost all of the form "and what if the phone does X?"**

### The states of a driver

```
                  claim (CAS)
      available ──────────────▶ offered
          ▲                        │
          │   decline              │ accept, in time
          │   timeout              ▼
          │◀───────────────────  on_trip
          │                        │
          └────────────────────────┘
                trip completed
                or cancelled
```

Three states and a handful of arrows. Now break it.

### Seven things that can happen

| What happens | Driver's row before | Outcome |
|---|---|---|
| He accepts in 6 seconds | `offered`, Imran | **`on_trip`.** Imran is told |
| He declines | `offered`, Imran | **`available`.** Dispatch claims the next candidate |
| **He does nothing** | `offered`, expired | **Claimable by anyone.** Imran's dispatcher moves on at 15 s |
| He accepts at second 16, late | `offered`, **Anita** | Guard on `trip_id` fails. **"This ride is no longer available"** |
| He taps Accept twice | `on_trip`, Imran | Second tap matches no row. **Treated as already done** |
| **Imran cancels** while the offer is out | `offered`, Imran | **`available`**, and Suresh's offer card disappears |
| Imran cancels **as** Suresh accepts | either | **One of the two updates commits first.** The other sees the new state and responds accordingly |

The last row is the one interviewers like. You do not need special code for it. **Both operations are conditional updates on the same row, so the database picks an order**, and each handler deals with "my expected state was not there".

### In code

```python
def accept(driver_id, trip_id, op_id):
    n = db.execute("""
        UPDATE drivers
        SET status = 'on_trip'
        WHERE id = %s AND trip_id = %s
          AND status = 'offered'
          AND offer_expires > now()""",
        driver_id, trip_id)

    if n == 1:
        events.emit("trip.accepted", trip_id, op_id)
        return Accepted()

    row = db.get_driver(driver_id)
    if row.status == "on_trip" and row.trip_id == trip_id:
        return Accepted()            # a retry. Same answer
    return Gone()
```

Read the fallback. A driver's app on a poor connection **will retry**, and the retry must get the same answer as the original. "It is already in the state you asked for" is success.

### Use the server's clock

Notice `now()` inside the SQL. **The expiry is judged by the database's clock.** Suresh's phone shows a countdown for his benefit, and its opinion about whether 15 seconds have passed counts for nothing. Phones have wrong clocks.

### Who moves on when nobody answers?

A timeout needs someone to notice it. Two mechanisms, and it is good to have both:

- **The dispatcher that made the offer** sets a timer and offers to the next candidate when it fires
- **A sweeper** scans every few seconds for trips that have been `requested` for too long with no live offer, and re-dispatches them

The second exists because **the first is a timer in the memory of a process that might be restarted by a deploy.** Without it, a deploy at 9:30 leaves a handful of riders watching a spinner for ever.

### One offer at a time, or several?

A design question with a real trade:

| | Sequential | Broadcast to 5 |
|---|---|---|
| Time to a yes, if drivers often ignore offers | Slow: 15 s per no | **Fast** |
| Driver experience | An offer is theirs | **Four of five tap Accept and are told "too late"** |
| Claims needed | One | Claim on acceptance, first one wins |

Most ride-hailing leans sequential or nearly so, because repeatedly losing offers drives drivers away. **Being able to say what each choice does to the humans involved is a good signal.**

### What it looks like without this

The callout, stated concretely. Without the claim, two riders are promised one car. One of them watches Suresh's icon drive up to **somebody else.** Support gets a call, the rider gets a credit, the driver gets a bad rating for a ride he never knew about. It is a small bug in a diagram and it is very visible on a pavement.

### Reading the diagram

The same boxes. This time, ignore everything except **dispatch** and **trips**, and act out the last row of the table of seven with them: Imran's cancel and Suresh's accept arriving 5 ms apart. Do it twice, once with each arriving first.

### What an interviewer will push on

*"The driver accepts just as the rider cancels. What happens?"* Both are conditional updates on the same row, so one commits first and the other finds its precondition false. If the cancel won, the driver is told the ride is gone. If the accept won, the cancel becomes a cancellation of an accepted trip, with whatever policy that has.

> **New words**
> - **Guard:** a condition that must hold for a state transition to be applied.
> - **Sweeper:** a background job that finds items stuck in an intermediate state and moves them on.

### Check yourself

**1. A driver's app sends Accept, loses the response and sends it again. What should the second request return?**
Success. The trip is already accepted by this driver, so the operation is treated as idempotent.

**2. Why have a sweeper if the dispatcher already sets a timer for each offer?**
The timer lives in one process. If that process crashes or is redeployed, nothing else would notice that the offer expired.

## 7
### 10:40 pm, Chinnaswamy Stadium

An IPL match has just ended on a last-ball six. **38,000 people walk out of the same gates within twelve minutes, and most of them open the app.**

In one square kilometre:

```
                     a normal night    10:40 pm
ride requests / min        40           12,000
available drivers         300              180
```

Demand is up three hundred times, in about four cells of our grid. Everything we built is correct. **Walk through what it does under this.**

### Problem 1: a hot cell

The geo index is partitioned, and a handful of cells now receive a huge share of all queries, and contain thousands of rider phones refreshing "cars near you". **One index server is at 100% and the rest of the city's servers are idle.**

Responses:

- **Split hot cells into smaller ones.** H3 and geohash both subdivide naturally, and smaller cells can go to different servers
- **Replicate the hot cells for reads**
- **Cache the "cars near you" map view** for a second or two per cell. Twelve thousand people in the same place can be shown the same picture

### Problem 2: a claim storm

Twelve thousand dispatch attempts a minute are all looking at **the same 180 drivers.** With one-at-a-time matching, each dispatcher picks the best driver, tries the claim, **loses to someone else**, tries the next, loses again. Most of the database's work is failed conditional updates, and they contend on the same rows.

The response is the batched matching from step 4, and here it changes from a refinement into a necessity. **Put the area's requests in a queue and have one matcher assign them in rounds:**

```python
def round_for(zone):
    riders  = queue.take(zone, limit=500)
    drivers = index.available(zone)
    for rider, driver in assign(riders, drivers):
        if trips.claim(driver.id, rider.trip_id):
            notify(driver, rider.trip_id)
        else:
            queue.requeue(rider)
    # once a second, per zone
```

One decision-maker per zone, so **drivers are no longer fought over.** The contention has turned into a queue.

### Problem 3: there are not enough cars

And now the problem that no architecture solves. **There are 180 drivers and 12,000 people.** However the software is built, most of them will wait.

What the system can choose is how to behave:

- **Tell the truth.** "High demand. Current wait about 25 minutes" lets a person choose the metro. A spinner that says *finding your ride* for 25 minutes is much worse
- **Admit requests to a queue with a position**, and stop accepting new ones for the zone past a sensible depth
- **Draw supply in.** Show drivers nearby that demand is high. This is one job of **surge pricing**, the other being to reduce demand
- **Change the product for the event.** A designated pickup point 400 metres away, with riders matched to cars in arrival order, moves far more people than 180 cars trying to reach 12,000 individual pins on a closed road

That last one is a lovely thing to say in an interview, because it shows that you looked at the actual problem.

### Problem 4: the retry amplifier

People whose request is slow **close the app and book again.** Some press Book six times. Left alone, 12,000 requests become 50,000.

So a rider has **at most one active request**, enforced with a unique constraint, and a repeated press returns the existing one. It is idempotency, and in a surge it is worth more than any amount of extra hardware.

### It stays in Bengaluru

The callout: **partitioning by city contains the blast.** While all of this is happening, a woman in Kochi books an auto to the ferry and it arrives in three minutes. Her city's index, dispatchers and database share nothing with the stadium.

If the system had been built as one global dispatch pool with one database, **a cricket match would have been a national outage.**

### Plan for it

Matches, concerts and New Year's Eve are on a calendar. Capacity for those zones can be raised beforehand, hot cells pre-split and the event pickup configuration switched on. **Predictable spikes are an operations task**, and the automatic mechanisms are for the unpredictable ones, such as a cloudburst at 6 pm.

### The whole answer, in one minute

> "I'd split it in two. Driver locations are a million-plus disposable writes a second, so they live in an in-memory geospatial index by cell, with history going asynchronously to a log. Matching is low volume and must be correct: find candidates in neighbouring cells, rank the few by road ETA and claim the driver with a conditional update before offering the ride, with a timeout. Trip state is a state machine in a database, and everything shards by city. For surges I'd split hot cells, batch matching per zone, dedupe retries and show honest wait times."

### Reading the diagram

The complete system. Put 38,000 people on the rider box and go around the diagram clockwise, naming what hurts first at each box and what you do about it. That walk is a very good last five minutes of an interview.

### What an interviewer will push on

*"A concert ends and demand in one area goes up 100×. What breaks?"* Hot cells in the index, contention on the few available drivers and retries. Split or replicate hot cells, switch that zone to batched assignment, dedupe requests per rider and tell users the real wait. City sharding keeps it from spreading.

> **New words**
> - **Hot cell:** a region of the grid receiving far more traffic than others.
> - **Blast radius:** the portion of a system affected when something goes wrong.
> - **Surge pricing:** raising prices when demand exceeds supply, to attract drivers and reduce requests.

### Check yourself

**1. Why does adding more dispatch servers not help much during a stadium surge?**
They would all compete for the same few drivers and fail each other's claims. The scarce resource is drivers, and a single batched matcher for the zone removes the contention.

**2. A rider taps Book five times while waiting. How many active requests should exist?**
One. A second tap should return the existing request.

**3. What limits the effect of this event to one city?**
Index, dispatch and trip storage are partitioned by city, so other cities share no resources with the overloaded one.
