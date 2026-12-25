---
title: "Design: ride hailing"
level: advanced
minutes: 17
summary: "\"Who's nearby?\" sounds like a simple question. With a million cars reporting a new position every four seconds, it becomes an interesting one."
outcomes:
  - Divide the earth into cells and search in them
  - Process a stream of positions without overloading a database
  - Prevent two passengers from getting the same car
key_points:
  - An ordinary index can sort by one number. A place has two, so you turn the map into tiles.
  - Always look at the neighbouring tiles as well, or you'll miss the car across the road.
  - Current positions belong in memory. They're out of date after a few seconds anyway.
  - Finding may be approximate. Assigning must be exact.
references:
  - {kind: docs, title: "H3: a hexagonal hierarchical geospatial index", url: "https://h3geo.org/docs/", source: H3, minutes: 15, why: "The tiles that Uber developed and gave away. With good pictures of why hexagons."}
  - {kind: docs, title: Redis geospatial, url: "https://redis.io/docs/latest/develop/data-types/geospatial/", source: Redis, minutes: 8, why: "Radius search in two commands. Enough for a surprisingly long time."}
  - {kind: docs, title: Project OSRM, url: "https://project-osrm.org/", source: OSRM, minutes: 10, why: "Travel times on real roads with open map data, to try out."}
interview:
  - q: How do you prevent two passengers from getting the same car?
    level: advanced
    a: Searching and assigning are two different steps. The search may be out of date. For the assignment there's exactly one place per car with a state, and the change from "free" to "offered to ride 7" only succeeds if it's still free, that is, as a conditional write. Whoever comes second gets nothing and takes the next candidate. The offer has an expiry time, after which the car is free again if the driver doesn't answer.
  - q: Why hexagons and not squares?
    level: advanced
    a: With a square, the neighbours over the corner are further away than those over the edge. With a hexagon, all six neighbours are the same distance from the centre. That makes rings around a point nearly circular, and things that move between cells are easier to calculate, such as demand flowing into the neighbourhood. Squares, on the other hand, can be divided exactly into smaller ones, and hexagons only approximately. For a simple search, both work, and I'd take whatever my database can do.
---
You're standing in the rain and press "order a ride". Within a few seconds, the app should know which cars are nearby.

Now imagine there were a million cars, and you went through the list: *Car 1, how far? 4,200 km. Car 2? 780 km …* Calculating the distance to a million cars, for a hundred people a second. **And all of them are moving.**

## Why an ordinary index isn't enough

A phone book is sorted by surname. If you're looking for everybody with first names between "Mia" and "Mona" **and** surnames between "K" and "M", the sorting only helps with one of the two.

It's just the same with latitude and longitude. An index on the latitude finds everything on a strip right around the earth.

The solution is old: **put a grid over the map.**

:::slides
title: The world in tiles
nodes:
  m: user 5.4,1.5 Mia | tile 55
  a: zone 0,0 Tile 44
  b: zone 0,3 Tile 64 | 2 cars
  c: zone 10.8,0 Tile 46
  d: zone 10.8,3 Tile 66 | 1 car
frames:
  - title: "Every place has a number"
    text: From latitude and longitude, you calculate the number of the tile. Now it's an ordinary value, and any index can find it.
    links: ["m -> m: → 55"]
  - title: "Look in your own"
    text: "\"Who's in 55?\" A few cars, not a million. For those you calculate the exact distance."
    links: ["m ~> m: who's in 55?"]
  - title: "And in the neighbours"
    text: Mia is standing at the edge. The nearest car may be 20 metres away but in tile 64. So always look at the ring around it too.
    links: ["m ~> a", "m ~> b", "m ~> c", "m ~> d"]
  - title: "Nobody there?"
    text: Then extend the ring until there are enough. In the city one ring is enough, and in the country it takes several.
    links: ["m ~> b", "m ~> d"]
    hot: [b, d]
:::

:::compare
title: Three kinds of grid
tabs:
  - label: Geohash
    text: |
      Squares, written as text: `u1hc3`. The longer it is, the smaller the tile.

      Nice: things starting the same way are usually close together. An ordinary text index is enough.
  - label: Quadtree
    text: |
      Divides a tile into four as soon as there's too much in it.

      **Small tiles in the city, huge ones in the desert.** But it has to be rebuilt when things move.
  - label: H3
    text: |
      Hexagons in 16 sizes. All six neighbours are equally far away.

      Good for rings, for heat maps and for statistics.
:::

How large should a tile be? If it's too large, there are thousands of cars in it. If it's too small, you have to look at hundreds of tiles. Take one that roughly corresponds to your search radius.

:::quiz
questions:
  - q: "What happens if you only search in Mia's own tile?"
    options: ["Nothing bad", "You miss cars that are just across the border, perhaps the very nearest", "It gets slower", "You find too many"]
    answer: 2
    why: "The borders of the grid mean nothing in the real world. This mistake is popular because it's hardly noticeable in tests."
:::

## A million positions every four seconds

Each car reports where it is every 4 seconds. That's **250,000 writes a second**. With an ordinary database, that would be a lot of effort for something that's worthless four seconds later.

So ask what you really need:

:::sort
prompt: Where do the positions belong?
buckets: [In memory, Into a stream, In the database]
items:
  - {text: "Where is car 7 now?", into: In memory, why: "Only the latest value counts, and it's replaced immediately."}
  - {text: "Which route did ride 88 take?", into: Into a stream, why: "Collected there and stored in bundles at the end of the ride."}
  - {text: "Ride 88: Mia, driver Tom, 14.20 euros", into: In the database, why: "That's money, so a transaction."}
  - {text: "Is car 7 free or taken?", into: In the database, why: "Everything depends on it. The search may have a copy that's slightly out of date."}
:::

If a machine with positions fails, that's no drama. Four seconds later, all the cars have reported again. **Data that renews itself needn't be backed up.**

Divided up is by region: Berlin is on different machines from Bangkok. That's natural, because nobody in Berlin wants a car from Bangkok.

## Finding is easy, assigning is not

Mia and Ben are standing in the same street, and both order in the same second. For both, the search finds Tom as the nearest.

:::slides
title: Tom exists only once
nodes:
  m: user 0,0 Mia
  b: user 0,3 Ben
  s: service 4.6,1.5 Matching
  d: db 9,1.5 Tom | free
  t: client 12.8,1.5 Tom's phone
frames:
  - title: "Both find Tom"
    text: The search said "free" to both. That was right too, half a second ago.
    links: ["m ~> s", "b ~> s"]
  - title: "Only one gets him"
    text: "\"Set Tom to *offered to Mia*, **if** he's still free.\" That works. Ben's identical request, a moment later, doesn't."
    links: ["s ~> d: for Mia, if free", "d -> s: ok"]
  - title: "Ben gets the next one"
    text: No error, no message. The program simply takes the second candidate from the list.
    links: ["s -> b: Lea is coming"]
  - title: "Tom doesn't answer"
    text: The offer expires after 15 seconds. Tom is free again, and Mia gets the next one.
    links: ["s ~> t: ride for Mia?", "d -> s: expired"]
    hot: [t]
:::

By the way, "the nearest" isn't "the best". 300 metres as the crow flies may be ten minutes if a river lies in between. So take the 20 nearest and calculate the **travel time** on real roads for them. And large services wait a second or two, collect several requests and passengers, and distribute them so that *all together* wait as briefly as possible. If you give everybody their nearest, someone at the end may get a very distant one.

:::cards
title: The ride as a machine with states
items:
  - {front: "Requested → offered → accepted", back: "Each arrow is allowed only from the correct state. \"Accepted\" after \"cancelled\" can't happen."}
  - {front: "Driver arrived → on the way", back: "Taps on two phones, both perhaps without a network. Every message has an ID and may come twice."}
  - {front: "Ended → paid", back: "The payment runs via its own process with an idempotency key. If it fails, Mia can still get out of the car."}
  - {front: "Cancelled, from (nearly) anywhere", back: "The case that everyone forgets. Who bears the costs depends on the state in which it happens."}
:::

## Watching the car

Mia sees the little car moving on the map. Four seconds between positions would jerk. The app draws the path in between itself, along the road. Only the drivers of *her* ride are interesting, so one connection for her phone is enough, and it gets only this one.

:::note
kind: warning
title: Movements are private
text: "The history of a person's rides shows where they live, work, love and are ill. Such data needs a purpose, a deadline and strict access. Internal curiosity has already led to scandals. And remember: a driver's position only concerns people while a ride is running, not before and not after."
:::

## The bad day

At midnight on New Year's Eve, everybody wants a car at the same time. In one tile there are 2,000 requests and 40 cars. Higher prices bring more drivers and persuade some people to wait. Technically, one tile becomes a hot key. Divide it more finely or distribute the searching over several copies. The search may be slightly out of date, after all.

:::think
prompt: |
  A restaurant guide wants "restaurants within 2 km". 300,000 restaurants, 50 searches a second. Someone has read this lesson and suggests H3, streams and regional servers. What do you say?
answer: |
  That the most important difference has been overlooked: **restaurants don't move.** The whole difficulty with 250,000 writes a second is gone. What's left is a search in 300,000 fixed points, and an ordinary Postgres with the extension PostGIS does that in milliseconds. It has a spatial index, calculates real distances and can filter by "open now" and "Italian" at the same time. 50 searches a second are no challenge.

  What's really interesting here lies elsewhere. Sorting purely by distance is bad, since the nearest snack bar isn't the best restaurant. So a mixture of distance, rating and suitability. Then edges: at the border of the 2 km there may be something wonderful at 2.1, so be generous. And in the country, 2 km are empty, so extend the search until there are ten.

  And if speed ever becomes a problem, many people search in the same city centres. Then you can round the location a little and cache the answer for a few minutes. With restaurants, unlike with taxis, that's perfectly all right.
:::
