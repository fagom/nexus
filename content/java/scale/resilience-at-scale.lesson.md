---
title: The temple queue on a festival day
level: advanced
minutes: 11
summary: "It goes slowly, so people push, call friends to hold places, queue twice. The queue grows because it's long. That's how services die too: not of the load, but of the reaction to it. What Google and Amazon do against it."
outcomes:
  - Explain why overload feeds itself
  - Implement throttling at the client
  - Sort requests by importance
  - Drop load early and cheaply
key_points:
  - Beyond the limit, a system without protection gets less done, not the same amount.
  - Rejecting must be cheaper than serving.
  - A client that sees many rejections stops asking by itself.
  - The unimportant goes first.
  - Whoever has long gone needn't be served. Look at the deadline.
references:
  - {kind: article, title: "Handling Overload", url: "https://sre.google/sre-book/handling-overload/", source: Google, minutes: 20, why: "Contains the formula for throttling at the client and the four levels of importance."}
  - {kind: article, title: "Using load shedding to avoid overload", url: "https://aws.amazon.com/builders-library/using-load-shedding-to-avoid-overload/", source: "David Yanacek, AWS", minutes: 20, why: "How Amazon measures useful throughput, and why it must not collapse."}
  - {kind: code, title: "concurrency-limits", url: "https://github.com/Netflix/concurrency-limits", source: Netflix, minutes: 8, why: "A Java library that finds the right limit by itself, like TCP does."}
interview:
  - q: What's goodput, and what happens to it under overload?
    level: advanced
    a: "Goodput is the throughput of answers that arrive within the client's time limit. Total throughput may stay high under overload, but if each answer comes after the timeout, the goodput is zero, all work is thrown away. The retries then add to it. That's why I limit concurrency and reject the rest early, then the goodput stays near the maximum even at three times the load."
  - q: How does client-side throttling work?
    level: advanced
    a: "The client counts its requests and those accepted over, say, two minutes. If requests exceed K times the accepts, usually K is 2, it rejects new ones locally with a probability of (requests minus K times accepts) over (requests plus 1). So with a healthy backend nothing happens, and with an overloaded one the clients take the load away by themselves, without a central coordination."
---
Festival day at the temple. The queue's moving slowly. So people push. Some ring friends: "Come and hold a second place for me." Others leave and queue up again at the back. After an hour the queue's twice as long, the doors are blocked, and **fewer** people get in than on a normal day.

The festival wasn't the problem. The reaction to the waiting was.

:::slides
title: The circle
nodes:
  l: crowd 0,1.6 A bit too much load
  s: server 5,0 Slower
  t: clock 10,1.6 Timeouts
  r: client 5,3.2 Retries
frames:
  - title: "A bit too much"
    text: "110% load. Answers take longer."
    links: ["l ~> s"]
    hot: [s]
  - title: "Time limits are exceeded"
    text: "The client gives up. The server doesn't know this, and **finishes the calculation all the same**. For nothing."
    links: ["l -> s", "s ~> t"]
    hot: [t]
  - title: "Try again"
    text: "110% becomes 200%."
    links: ["t ~> r", "r ~> s: again"]
    hot: [r]
  - title: "And round again"
    text: "Even when the original peak has long gone, the circle keeps the system down. It no longer gets up by itself."
    links: ["s ~> t", "t ~> r", "r ~> s"]
    hot: [s, t, r]
:::

## What counts is what arrives in time

:::bars
title: "Useful answers at three times the load"
unit: per second
caption: "A model: capacity 1,000 per second, 3,000 come in, the client's limit is 1 s. Without a limit the queue gets so long that every answer's too late."
items:
  - {label: "Normal load (800)", value: 800}
  - {label: "3,000, no protection", value: 40}
  - {label: "3,000, rejecting early", value: 950}
:::

The server's busy both times. But without protection it only works for people who've already left.

:::quiz
questions:
  - q: "Rejecting costs 2 ms (check the login, read the JSON), serving 10 ms. 6,000 requests come for a capacity of 1,000. What happens?"
    options: ["1,000 get served", "Rejecting 5,000 alone takes 10 s of computing time per second: nothing's left for serving", "Everything's rejected", "2,000 get served"]
    answer: 2
    why: "Capacity 1,000 × 10 ms = 10 s of computing time per second (about 10 cores). Rejecting must be cheap: as far forward as possible, before anything's calculated. And it mustn't be the only protection."
  - q: "The queue in your server holds 10,000 requests. Good for peaks?"
    options: ["No: at 1,000 per second, the last one waits 10 s, and is gone by then. Short queue, or newest first", "Yes, nobody's turned away", "Doesn't matter", "Yes, with more memory"]
    answer: 1
    why: "A long queue turns a short peak into a long disturbance."
:::

## Asking less, by yourself

At Google, each **client** counts: how many did I send in the last two minutes, how many were accepted? If far more were sent than accepted, it doesn't even send some of them:

> P(don't send) = max(0, (requests − 2 × accepted) / (requests + 1))

```java
double rejectLocally(long requests, long accepted) {
    return Math.max(0, (requests - 2.0 * accepted) / (requests + 1));
}
rejectLocally(1000, 990)                   // 0.0, all healthy
Math.round(100 * rejectLocally(1000, 100)) // 80: 80% aren't even sent
```

As when friends ring each other up: "It's hopeless here at the moment, don't even come." No central control, no agreement. Each one behaves reasonably on the basis of what they themselves see. The factor 2 makes sure enough still get through to notice when things improve.

In addition a **budget for retries**: at most 3 attempts per request, and at most 10% on top for the client as a whole.

## Who comes first?

:::sort
prompt: "The service is at 120%. What goes first, what last?"
buckets: [Away first, Then this, As long as possible]
items:
  - {text: "Calculating nightly statistics", into: Away first, why: "Can wait an hour."}
  - {text: "Search suggestions while typing", into: Away first, why: "Nobody misses them."}
  - {text: "Browsing the catalogue", into: Then this, why: "Perhaps show a simpler version."}
  - {text: "Paying", into: As long as possible, why: "That's what everything else is there for."}
  - {text: "The health check of the load balancer", into: As long as possible, why: "If it's rejected, the copy's regarded as sick, taken out, and the others get even more."}
:::

Google knows four levels, from "critical plus" to "sheddable". What's important: the level's set at the **edge** and is **passed on** with every call. Otherwise, five services further back, nobody knows any more that this request was only a search suggestion.

:::compare
title: Where do you reject?
tabs:
  - label: At the edge
    text: |
      Limits per customer (rate limiting). One customer with a faulty script mustn't push the others aside. Cheapest place.
  - label: In the service
    text: |
      A limit on how many are running **at the same time**. Better than "per second", since it adjusts by itself when requests get slower. `concurrency-limits` even finds the number itself.
  - label: In the queue
    text: |
      When taking one out: is it older than the time limit? Throw it away, nobody's waiting any more.
  - label: For the database
    text: |
      A small connection pool with a short waiting time. It's the last wall.
:::

:::order
prompt: "The system's on the ground and doesn't get up. What do you do?"
items:
  - "Take load away: let in only 10%"
  - "Wait until the queues are empty and the answers fast"
  - "Slowly more: 25%, 50%, 100%"
  - "Only then look for the cause"
  - "Later: why couldn't it get up by itself?"
why: "Restarting is no use as long as the full load's waiting outside: with cold caches, it falls over at once. First less load, then up."
:::

:::note
kind: warning
title: Test beyond the limit
text: "Most load tests stop at \"1,000 per second, good\". Go on to 3,000. Does it stay at about 1,000 good answers, or does it fall to 40? And when you take the load back: does it recover **by itself**, and in what time? These two questions tell you more than the highest number."
:::

:::video
youtube_id: xrizarXJgC8
title: "How to avoid cascading failures in a distributed system 💣💥🔥"
channel: Gaurav Sen
minutes: 18
why: "How one failure leads to the next, and which measures help, on the whiteboard."
:::

:::think
prompt: |
  Ticket sale for a cricket final, 10:00. You expect 50 times the normal traffic, the system manages 5 times. Buying more hardware for ten minutes doesn't work, since the bottleneck is the database. What do you build?
answer: |
  50 times for 5 times the capacity: nine in ten can't be served at the same moment. The question is only whether that happens in an orderly way or in chaos.

  1. **A waiting room in front of the shop.** A static page on the CDN, which can cope with any amount. Each gets a random place: "Number 34,120, about 9 minutes." The system lets in as many as it manages, and no more.

     Random rather than by arrival, for everybody who was there by 10:00. Otherwise people press reload from 9:55 on, and bots win.

  2. **The page itself asks**, every 20 to 40 s (with chance), rather than everybody pressing reload. That takes the push out of it, literally.

  3. **Behind the door, everything unimportant switched off**: recommendations, ratings, statistics. Only choosing a seat and paying.

  4. **Reserve seats**: 5 minutes, then free again. So that the database has one short write operation per seat.

  5. **Paying** has its own limited pool and priority over everything else. Whoever has a seat must be able to finish.

  6. **Sold out?** Tell all those waiting **at once**. The most annoying thing is waiting for 40 minutes for nothing.

  And rehearse: a load test with 50 times, two weeks before.

  The temple does it the same way today, by the way: tokens with a time. The crowd's just as large. But it sits in the shade and drinks tea.
:::
