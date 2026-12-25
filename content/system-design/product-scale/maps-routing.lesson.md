---
title: Maps, routes and arrival times
level: staff
minutes: 15
summary: The shortest way through a continent in a few milliseconds, although there are a hundred million junctions. The trick is to do the long thinking beforehand.
outcomes:
  - Explain why the map is made of finished tiles
  - Say how preparation makes route finding a thousand times faster
  - Combine traffic from very many phones into one speed
key_points:
  - The map consists of small tiles, finished beforehand and delivered by a CDN.
  - Long journeys use major roads. Whoever knows the shortcuts beforehand only has to look at a few hundred junctions.
  - Roads rarely change, traffic constantly. Prepare the two separately.
  - The arrival time is a prediction. What counts isn't the traffic now, but when you get there.
references:
  - {kind: docs, title: Project OSRM, url: "https://project-osrm.org/", source: OSRM, minutes: 10, why: "Open routing with free map data. In the demo you can feel how fast preparation makes it."}
  - {kind: docs, title: Valhalla, url: "https://valhalla.github.io/valhalla/", source: Valhalla, minutes: 15, why: "Another open solution with a different approach, tiles for the road network as well. More flexible, a little slower."}
  - {kind: docs, title: H3, url: "https://h3geo.org/docs/", source: H3, minutes: 15, why: "Hexagonal tiles for summarising traffic and demand by area."}
interview:
  - q: How do prepared shortcuts and constantly changing traffic go together?
    level: staff
    a: By separating the preparation into two parts. The first depends only on the road network, that is, how the country is divided into areas and where the border points are. That takes a long time, but only has to be done when roads change. The second calculates the travel times between the border points of each area, and with new traffic data that can be done anew in seconds, in parallel for all areas. The query then uses both. The method is known as customizable route planning.
  - q: How do you calculate the speed on a road from phone data?
    level: staff
    a: First I match the inaccurate positions to a road, using the sequence of points and not just the nearest road. From two matched points and the time I get a speed. Per road section and few minutes, I take the median, because there are pedestrians and parked cars among them. I only publish it from a minimum number of different devices upwards, for quality as well as for privacy. If there are too few, the usual value for this weekday and time is used.
---
You're driving from Lisbon to Warsaw. How do you plan that?

You certainly don't look at every side street in Spain. You think: from home to the motorway. Then a long time on motorways. Then from the motorway to the destination. **The complicated part is only at the two ends.**

Whoever makes a computer think like this makes it a thousand times faster.

## The picture first

The map on your phone consists of **tiles**, small squares. At the outermost zoom level, the world is one tile. With each level, four come out of one. At level 15 there are a billion.

They're calculated beforehand, and delivered by a CDN. Nobody draws a map while you're looking at it.

:::compare
title: What's in a tile?
tabs:
  - label: Pictures
    text: |
      Finished images. Simple, but they're large, and rotating makes the writing stand on its head.
  - label: Vectors
    text: |
      "Here's a line, it's a motorway, it's called A2."

      Your phone draws it. Smaller, turnable, in dark mode and in any language. **The standard today.**
  - label: Changes
    text: |
      When a road's added, only the affected tiles are calculated anew, under a new version number. The old ones stay valid until then.
:::

And because the parts of the world that people look at are extremely unevenly distributed (many look at Paris, few at the middle of the Pacific), a CDN has nearly everything ready. Tiles without anything on them are saved only once.

## The shortest way

A road network is a graph: junctions and the roads between them, with a travel time each. The classic method, **Dijkstra**, spreads out from the start like water until it reaches the destination. Guaranteed correct. For Lisbon–Warsaw, it looks at tens of millions of junctions, and takes seconds.

:::slides
title: Planning in advance
nodes:
  a: user 0,1.5 Lisbon
  p: zone 3.8,1.5 Area around Lisbon
  m: zone 7.8,1.5 Half of Europe
  w: zone 11.8,1.5 Area around Warsaw
  z: user 15.4,1.5 Warsaw
frames:
  - title: "Without preparation"
    text: The search floods all of Spain, France and Germany, down to every farm track.
    links: ["a ~> p", "p ~> m", "m ~> w", "w ~> z"]
    hot: [m]
  - title: "Calculate shortcuts"
    text: "Beforehand, once: divide the country into areas. For each area, how long does it take from each border point to every other? Write it down."
    links: ["p <-> m: border points", "m <-> w: border points"]
  - title: "When someone asks"
    text: Look precisely only at the start and destination. In between, **jump** from border to border, with the times you've written down.
    links: ["a ~> p", "p ~> w: jump", "w ~> z"]
  - title: "Unfold"
    text: Only for the display are the jumps turned back into real roads. All together, a few milliseconds.
    links: ["a -> z: 3,300 km"]
:::

:::quiz
questions:
  - q: "Why is the preparation divided into two parts, \"borders of the areas\" and \"times within the areas\"?"
    options: ["For tidiness", "Because of the storage", "The road network hardly ever changes, but traffic every minute. Only the second part has to be calculated again", "It's a historical accident"]
    answer: 3
    why: "The first part takes hours and is done when the map data changes. The second is done in seconds, in parallel for each area. Only like this do shortcuts and live traffic go together."
:::

## Where are people driving slowly?

Traffic jams are reported by nobody. They're **calculated**, from the phones of those standing in them.

:::order
prompt: From phones to the red line on the map
items:
  - "Phones that agree to it send their position every few seconds, without a name"
  - "Match to a road (GPS is out by up to ten metres)"
  - "Calculate the speed per section"
  - "Take the median over several minutes and many devices"
  - "Too few devices? Take the usual value for this time"
  - "New travel times for the routes"
why: "The second step is surprisingly hard. Is the car on the motorway, or on the road next to it? Only the sequence of points tells you, since nobody jumps back and forth between the two."
:::

:::cards
title: Traps in the data
items:
  - {front: "50 phones are standing still on the motorway.", back: "A traffic jam, or a full coach at a service station? Look at the others that are driving past."}
  - {front: "Someone pulls a cart with 99 phones along the street.", back: "It really happened, in Berlin in 2020, as an art project. The map showed a jam. Compare with other signals."}
  - {front: "Only one device on a country road at night", back: "Show nothing. Otherwise anyone could see that somebody is driving home there."}
  - {front: "A closed road", back: "**No** data for an hour, where there's usually plenty, is a signal too."}
:::

## When will I be there?

The obvious way is to add up all the current travel times. It's wrong, because in two hours, when you're near Paris, the traffic there will be **different**.

So for each section, take the time that's expected **when you get there**: at first the live traffic, and the further away, the more the usual pattern, "Friday, 5 p.m., raining".

Then a trained model on top that has learned from millions of real journeys by how much the estimate is typically out: looking for a parking space, traffic lights turning left, the last 200 metres on foot. Such models noticeably improve the arrival time.

:::sort
prompt: "What helps for the prediction in this section?"
buckets: [Live traffic, Usual pattern]
items:
  - {text: "The next 10 km", into: Live traffic, why: "You'll be there in a few minutes. What's true now will be true then."}
  - {text: "Paris, in five hours", into: Usual pattern, why: "Today's jam will have long gone, and a new one will be there."}
  - {text: "An accident 20 minutes away", into: Live traffic, why: "But will it still be there? How long accidents usually last can be learned."}
:::

:::note
kind: warning
title: Whoever gives directions changes the traffic
text: "If you send 10,000 drivers the same way around the jam, you've got a new one, this time in a residential street with a school. So distribute over several routes, take small streets only in moderation, and listen to the towns. A navigation service isn't an observer but a **participant** in the traffic."
:::

## The bad day

While driving there's often no network. So the phone loads the route with the surrounding tiles beforehand, and can recalculate a wrong turn by itself. Only traffic is missing then. That's a good general idea: **what people need in the most awkward moment belongs on their device**.

:::think
prompt: |
  A parcel service with 60 vans wants to calculate its tours itself: 120 stops per van per day, in the best order. Does this lesson help?
answer: |
  Only partly, because that's a **different** problem. This lesson answers "the fastest way from A to B". The parcel service is asking "in which *order* do I visit 120 places, and which van takes which?". This is related to the travelling-salesman problem. There are more possible orders than atoms in the universe. Nobody solves it exactly, but there are very good approximations.

  The two fit together. First you need a table of the travel times between all the stops, 120 × 120 per van. For that, you use a finished router such as OSRM on a server of your own, and it does it in under a second. The table goes into an optimiser, for example the free OR-Tools, which looks for a good order for a few minutes. At 5 in the morning, there's enough time for it.

  Then come the rules that make the real difference: company deliveries before 12, that customer only after 3 p.m., the van holds 900 kg, drivers have breaks, no left turn over the main road. Optimisers can do all of that, if you tell them.

  And listen to the drivers. They know that you can't park in front of number 14 at 8 a.m. If their corrections are recorded and go into the next plan, the tours will be good after three months. If not, the drivers will ignore the plan from day two, and they'll be right.
:::
