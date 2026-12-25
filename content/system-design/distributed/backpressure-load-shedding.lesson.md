---
title: Backpressure and load shedding
level: staff
minutes: 15
summary: More is coming in than you can manage. If you accept everything, in the end nobody gets anything. How to say no early, and to the right people.
outcomes:
  - Explain why an overloaded system achieves less than a fully loaded one
  - Choose between slowing down, queuing and rejecting
  - Decide who's served first in an emergency
key_points:
  - Without protection, throughput collapses under overload, because work is done for people who have already gone.
  - Every queue needs an upper limit. An endless one only hides the problem.
  - Reject early and cheaply. A quick "no" is a kindness.
  - Not every request is equally important. Decide on the order beforehand.
references:
  - {kind: article, title: Using load shedding to avoid overload, url: "https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/", source: Amazon Builders' Library, minutes: 25, why: "The practical guide, with the subtleties you only learn from outages."}
  - {kind: article, title: Handling overload, url: "https://sre.google/sre-book/handling-overload/", source: Google SRE Book, minutes: 25, why: "Four levels of importance, and how callers throttle themselves."}
  - {kind: article, title: Queueing, url: "https://samwho.dev/queueing/", source: samwho, minutes: 15, why: "See with your own eyes what a long queue does to waiting time."}
interview:
  - q: How does a service recognise that it's overloaded?
    level: staff
    a: Best by how long requests wait before anybody starts on them. If this time rises, more is arriving than is being processed, whatever the cause. CPU is a poor sign, because a service can be waiting for a database and be bored at the same time. The number of requests in progress is good too. I'd set the limit for it not as a fixed number but adaptively, so that it falls when response times rise and grows cautiously when there's room.
  - q: Why might a last-in-first-out queue be better under overload?
    level: staff
    a: With first in, first out, under overload everybody waits until just before their timeout, and many have given up by the time it's their turn. We're then working entirely for people who have gone. If I take the newest first, at least a part gets a quick answer, and the oldest ones, which are hopeless anyway, expire. That seems unfair, but it serves more people. In normal operation the queue is empty and the order makes no difference.
---
A restaurant with 50 seats. On a Saturday 200 people come.

A nice landlord lets everybody in. People stand between the tables. The waiters can't get through. The kitchen is cooking dishes for guests who left long ago in anger. **In the end, not even the 50 with seats get anything.**

An experienced landlord stands at the door and says: "Sorry, we're full. Try again at nine." 50 people eat well, and 150 know where they stand.

The second is the better host. Software usually behaves like the first.

## The collapse

You'd think that a service that manages 1,000 requests a second would also manage 1,000 when 2,000 arrive. The rest would be out of luck.

That isn't how it is:

:::bars
title: Useful answers per second under growing load (an example)
unit: per second
caption: "Illustration. Capacity 1,000. Without protection, more and more work is done for requests that have already been given up."
items:
  - {label: "800 arrive", value: 800}
  - {label: "1,000 arrive", value: 1000}
  - {label: "1,500, unprotected", value: 350}
  - {label: "2,000, unprotected", value: 80}
  - {label: "2,000, with protection", value: 950}
:::

How does that happen? The queue grows. Each request waits 5 seconds until its turn comes. But the caller **gave up** after 2. The service works on, produces a perfect answer, and nobody takes it. Meanwhile the caller has tried again, and that request is now in the queue too.

It's working flat out and achieving nothing.

:::quiz
questions:
  - q: "A service has a queue with room for 100,000 requests and manages 1,000 a second. Callers wait 2 seconds at most. What's wrong with it?"
    options: ["It's too short", "Nothing, a long queue is safe", "A full queue means a 100-second wait. From place 2,000 on, everything's pointless", "It uses too much memory"]
    answer: 3
    why: "The queue mustn't be longer than what you can process within the caller's patience. Here that's about 2,000, and better 500."
:::

## Three ways of dealing with it

:::compare
title: Too much is coming in. What now?
tabs:
  - label: Slow down
    text: |
      "Not so fast, please." The sender waits until you can take more.

      It's called **backpressure**. Perfect if you can influence the sender: your own services, a file being read in, a data stream.
  - label: Park it
    text: |
      A queue takes the excess and it's processed later.

      Good for **peaks** and for work that has time. Against permanent overload it doesn't help, it only postpones.
  - label: Send away
    text: |
      "Sorry, we're full." At once and politely.

      It's called **load shedding**. Often the only thing left when people are waiting outside whom you can't slow down.
:::

:::sort
prompt: What fits?
buckets: [Slow down, Park it, Send away]
items:
  - {text: "Your own job reads ten million rows and sends them to a service", into: Slow down, why: "The job can simply read more slowly."}
  - {text: "Emails after an order", into: Park it, why: "Five minutes later is all right."}
  - {text: "Ten times as many visitors as usual on the start page", into: Send away, why: "Or give them a simplified version. You can't make people click more slowly."}
  - {text: "A video player that's receiving faster than it's playing", into: Slow down, why: "TCP does this by itself: the receiver says how much room it still has."}
:::

Backpressure has to go through the **whole chain**. If C slows down but B goes on accepting and collecting, the pile is in B's memory, until B crashes. Everyone who's slowed down has to pass it on to the one in front. At the front of the chain, somebody has to say "no" to the world.

## Saying no properly

:::slides
title: Where the "no" is said
nodes:
  c: crowd 0,1.5 Requests
  g: gateway 4.2,1.5 Entrance
  s: server 8,1.5 Service
  d: db 11.6,1.5 Database
frames:
  - title: "Too late"
    text: The request goes through everything, the database calculates, and only then does somebody notice that time is up. The "no" cost as much as a "yes".
    links: ["c ~> g", "g ~> s", "s ~> d", "s -> c: no"]
    hot: [d]
  - title: "At the door"
    text: The entrance knows how many requests are in progress. If the limit's reached, it says "503, try again in 5 seconds". That costs a fraction of a millisecond.
    links: ["c ~> g", "g -> c: 503"]
  - title: "Expired ones"
    text: Every request carries its deadline. Before anybody starts, they look. If it has passed, it goes straight into the bin.
    links: ["g ~> s: 0 ms left", "s -> g: expired"]
:::

And how high is the limit? Fixed numbers become outdated with every new version. It's better to have it regulate itself, as TCP does: as long as answers are quick, the limit rises slowly. As soon as they get slower, it falls sharply. Netflix, among others, has published a library for this.

## Who first?

If you have to turn away 30%, don't throw dice. On the *Titanic* people at least tried to have an order.

:::order
prompt: "A shop has to shed load. Who's served first, who last?"
items:
  - "Payment for a full basket"
  - "Adding something to the basket"
  - "Showing product pages"
  - "Showing recommendations"
  - "Loading in advance what the user might click on next"
  - "Search engine robots"
why: "By the damage done if it's missing. The last two you can stop without a single person noticing."
:::

Every request should bring its importance along, assigned **at the entrance** and passed on through all the services. Otherwise a service deep down can't know whether it's about a payment or a recommendation. Google uses four levels for it, and Netflix describes sorting requests by whether someone's waiting for them to play right now or whether they're only loading ahead.

:::cards
title: Subtleties that people find out the hard way
items:
  - {front: "Overload, and the health check is also turned away.", back: "The load balancer takes the server for dead and removes it. The others get even more. **Health checks always go through.**"}
  - {front: "Everyone who's turned away tries again at once.", back: "Then nothing has been gained. Say when, and make sure your own clients keep to it."}
  - {front: "A page needs 10 calls, and each is turned away 10% of the time.", back: "Then only 35% of pages succeed. Better to turn away 10% of the **users** completely and serve the others completely."}
  - {front: "Automatic scaling doesn't start anything new, although everything's overloaded.", back: "Because you're shedding, the CPU stays at 60%. Tell the scaling how much was **turned away**."}
:::

:::note
kind: insight
title: Serve less instead of nobody
text: "Between \"everything\" and \"nothing\" there are stages. Search without spelling correction. Feed from the cache. Pictures in lower quality. Such modes often save half of the work, and most people don't even notice. But they have to be built in beforehand, with a switch that somebody dares to press."
:::

:::think
prompt: |
  A tax portal expects ten times the load on the last day for submission. Last year it was down for six hours. More servers don't help, because an old calculation system behind it manages at most 200 submissions a minute. What do you plan?
answer: |
  The bottleneck is fixed, so accept that and build around it.

  **Separate accepting from calculating.** On submission, the declaration is checked for completeness, saved and confirmed with a timestamp. It takes milliseconds and can be scaled at will. The calculation comes afterwards, from a queue, at 200 a minute. If 60,000 are waiting, it takes five hours, and that doesn't matter: legally, what counts is when it was submitted.

  **Shed by importance.** On the day itself, submitting comes first. Looking at last year's assessments, downloading guides and changing the address are switched off if necessary, or served from a cache.

  **A waiting room** in front of it, in case even the accepting gets tight. People get a place and an honest estimate. That prevents everybody from reloading every two seconds, which brought down the system last year at least as much as the real load.

  And something that isn't technology: a reminder two weeks beforehand, or deadlines staggered by letter. The cheapest load is the one that comes on a different day.
:::
