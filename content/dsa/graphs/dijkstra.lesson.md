---
title: Always the nearest first
level: advanced
minutes: 12
summary: "The direct road takes four hours, the detour via C only three. As soon as roads take different lengths of time, breadth-first is wrong. Swap the queue for a heap, and it's right again."
outcomes:
  - Find shortest paths with different edge costs
  - Explain why a settled distance is final
  - Skip outdated entries in the heap
  - Say when Dijkstra is wrong, and what helps then
key_points:
  - Always take the node with the smallest known distance. It's final then.
  - Out-of-date entries stay in the heap, and are skipped.
  - No negative edges. Otherwise something final wouldn't be final.
  - O((V + E) log V) with a heap.
  - It also works for "smallest largest step" and "greatest probability".
references:
  - {kind: article, title: "Introduction to the A* Algorithm", url: "https://www.redblobgames.com/pathfinding/a-star/introduction.html", source: Red Blob Games, minutes: 25, why: "From breadth-first via Dijkstra to A*, everything to click. The best page on the subject."}
  - {kind: article, title: "Dijkstra Algorithm", url: "https://cp-algorithms.com/graph/dijkstra.html", source: CP-Algorithms, minutes: 15, why: "With proof and rebuilding the path."}
  - {kind: article, title: "Bellman-Ford Algorithm", url: "https://cp-algorithms.com/graph/bellman_ford.html", source: CP-Algorithms, minutes: 12, why: "For negative edges, and for finding negative circles."}
  - {kind: paper, title: "Algorithms, chapter 8: Shortest Paths", url: "https://jeffe.cs.illinois.edu/teaching/algorithms/book/08-sssp.pdf", source: Jeff Erickson, minutes: 50, why: "Shows that all these methods are one, with a different order."}
interview:
  - q: Why doesn't Dijkstra work with negative edges?
    level: intermediate
    a: "It relies on a path never getting shorter by going on. So the smallest tentative distance is final, every other way there would start with a larger number. With a negative edge, a longer detour could later turn out cheaper, and I've already ticked the node off. Then I take Bellman-Ford, V minus 1 rounds over all edges, O(V times E). If something improves in the V-th round, there's a negative cycle, and no shortest path exists."
  - q: Cheapest flight with at most k stops. Is Dijkstra enough?
    level: advanced
    a: "Not in its basic form. A more expensive way with fewer stops can be better later, but Dijkstra has thrown it away. So the state is more than the city, it's city and number of flights. Or simpler, Bellman-Ford with exactly k plus 1 rounds. After round i, the cheapest price with at most i flights is known. I have to calculate from a copy of the previous round, otherwise I use two flights in one round."
---
From A to B it's **4 hours** directly. Via C it's 1 + 2 = **3**. Breadth-first would say "one road, that's the shortest", and be wrong. It counts roads, not hours.

What do you have to change? Breadth-first works because the ripple reaches everyone in the order of their distance. So make sure of that here as well: **always take the nearest one next.** And who always knows the nearest? A heap.

:::slides
title: From A to F
frames:
  - {title: "A: 0", step: 2, text: "B gets 4 for now, C gets 1."}
  - {title: "C is the nearest: 1", step: 3, text: "**Final.** Via C, B improves from 4 to 3. E gets 8."}
  - {title: "B: 3", step: 4, text: "D gets 4."}
  - {title: "D: 4", step: 5, text: "E improves from 8 to 6."}
  - {title: "E: 6", step: 6, text: "F gets 7."}
  - {title: "F: 7", step: 7, text: "Arrived."}
:::

```python
import heapq

def dijkstra(graph, start):                   # graph[u] = [(v, cost), ...]
    dist, heap = {start: 0}, [(0, start)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist[u]:
            continue                          # out of date
        for v, cost in graph[u]:
            new = d + cost
            if new < dist.get(v, float("inf")):
                dist[v] = new
                heapq.heappush(heap, (new, v))
    return dist
```

Compared with breadth-first, three things have changed: heap instead of queue, a comparison "is it better?" instead of "is it new?", and the line with `continue`.

## Why is it final?

If C with 1 is the nearest: could there be an even shorter way to C? It would have to go via someone else. But all the others are **at least 1** away already, and going on never makes it shorter.

This argument needs one thing: **no edge is negative.**

:::slides
title: With a negative edge
frames:
  - title: "B is the nearest: 2"
    text: "Dijkstra ticks it off."
    viz:
      - type: graph
        directed: true
        nodes: {A: {x: 0, y: 1}, B: {x: 4, y: 0}, C: {x: 4, y: 2}}
        edges: [{from: A, to: B, w: 2, tone: active}, {from: A, to: C, w: 5}, {from: C, to: B, w: -4}]
        tones: {B: done}
        notes: {A: "0", B: "2", C: "5"}
  - title: "But via C it's 5 − 4 = 1"
    text: "The longer way was the shorter one. **\"Final\" was a lie.**"
    viz:
      - type: graph
        directed: true
        nodes: {A: {x: 0, y: 1}, B: {x: 4, y: 0}, C: {x: 4, y: 2}}
        edges: [{from: A, to: B, w: 2}, {from: A, to: C, w: 5, tone: active}, {from: C, to: B, w: -4, tone: active}]
        tones: {B: bad}
        notes: {A: "0", B: "1", C: "5"}
:::

## Out-of-date entries

When B improves from 4 to 3, the old entry `(4, B)` is still in the heap. You can't find it to change it. So leave it there. At some point it comes to the top, and `d > dist[u]` recognises it: 4 > 3, skip.

You know this trick from the heap lesson: **lazy deletion.**

:::quiz
questions:
  - q: "You forget the line `if d > dist[u]: continue`. What happens?"
    options: ["Wrong result", "Endless loop", "Crash", "Right result, but out-of-date entries are processed again, and it can get very slow"]
    answer: 4
    why: "Every out-of-date entry goes through all its neighbours again, without improving anything. Tests with small graphs don't show that."
  - q: "You only want the distance to **one** destination. When may you stop?"
    options: ["When it's discovered for the first time", "Never", "When it's **taken out** of the heap", "When the heap's half empty"]
    answer: 3
    why: "On discovery it's only a proposal. B was discovered with 4, and 3 was right."
:::

:::note
kind: tip
title: The way, not only the length
text: "Remember for every improvement where you came from: `prev[v] = u`. At the end, go back from the destination to the start and turn it round."
:::

## Which method?

:::compare
title: What do the edges look like?
tabs:
  - label: All the same
    text: |
      **Breadth-first.** O(V + E). No heap needed.
  - label: 0 or 1
    text: |
      Breadth-first with a deque: put edges with 0 at the **front**, edges with 1 at the back. O(V + E).

      Example: turn as few arrows round as possible.
  - label: Positive
    text: |
      **Dijkstra.** O((V + E) log V).
  - label: Negative too
    text: |
      **Bellman-Ford:** go over all edges V − 1 times. O(V · E). If there's still something to improve after that, there's a negative circle.
  - label: No circles
    text: |
      In topological order, once. O(V + E). Negative is fine too, and even **longest** paths work.
  - label: Destination known
    text: |
      **A\*:** Dijkstra plus an estimate of the remaining way (as the crow flies, for example). Searches in the right direction, rather than in a circle.
:::

## It's not only about adding up

Dijkstra works with everything that **never gets better by going on**:

:::sort
prompt: Does Dijkstra work (perhaps slightly changed)?
buckets: [Works, Doesn't work]
items:
  - {text: "Hike whose steepest single climb is as small as possible", into: Works, why: "`new = max(d, climb)` instead of `d + cost`. A maximum never gets smaller."}
  - {text: "Most reliable connection, every line has a probability", into: Works, why: "Multiply, and take the largest. Numbers ≤ 1 never make it larger."}
  - {text: "Most expensive route without driving round in circles", into: Doesn't work, why: "Longest paths are one of the really hard problems when there are circles."}
  - {text: "Exchange currencies with profit", into: Doesn't work, why: "Going on can make it better. That's a negative circle, so Bellman-Ford."}
:::

:::order
prompt: "Cheapest flight with **at most 2 stops**. Which thoughts lead there?"
items:
  - "Only the city as the node isn't enough: expensive with few stops may be better later"
  - "So the state is (city, number of flights)"
  - "Or: Bellman-Ford with exactly 3 rounds, one per flight"
  - "In each round calculate from a **copy** of the previous one, so that no two flights fit in one round"
why: "If a side condition is added, ask: are two ways to the same place still comparable? If not, the condition belongs in the state."
:::

:::video
youtube_id: GazC3A4OQTE
title: "Dijkstra's Algorithm - Computerphile"
channel: Computerphile
minutes: 11
why: "Calculated through on paper, slowly and with all the crossings-out."
:::

:::think
prompt: |
  A navigation app for all of India: 50 million junctions. Dijkstra from Delhi to Chennai would visit most of them and take many seconds. The answer has to come in under 100 ms. Which properties of a road network can you use?
answer: |
  **1. You know the destination.** A* with the distance as the crow flies divided by the top speed as an estimate. It must never be too high, otherwise the result is wrong. Helps by a factor of some, but isn't enough for 2,200 km.

  **2. From both sides.** Two half circles are smaller than a large one. Another factor of about 2.

  **3. Roads have a hierarchy.** This is the real trick. On long journeys, nobody drives through residential streets in the middle. You only need the small roads near the start and near the destination.

  And: roads hardly ever change. So **prepare**. For instance with *contraction hierarchies*: unimportant junctions are removed, and shortcuts entered instead ("from motorway junction 12 to 40: 3 h 10"). It takes minutes to hours, once. After that, a query only looks at some hundreds or a few thousand junctions, and takes around a millisecond.

  **The price:** traffic jams change the times, and with them the shortcuts. So the preparation is split: the structure (rarely) and the times (every few minutes, only in the regions affected).

  The pattern behind it goes far beyond roads: *if many questions go to the same, slowly changing data, put the work in before the questions.* You saw the same thing small with prefix sums.
:::
