---
title: Consistent hashing
level: intermediate
minutes: 12
summary: Ten servers become eleven, and nearly every key moves. A simple ring makes sure that only a tenth does.
outcomes:
  - Explain why "modulo the number of servers" is a trap
  - Draw the ring and say who gets which key
  - Give reasons for virtual nodes
key_points:
  - With modulo, one more server moves nearly all the keys. With a cache, that means that it's empty.
  - "On the ring, each key belongs to the next server clockwise. If one joins, only its neighbour gives something up."
  - Each server gets many places on the ring, so that the shares are even.
  - A ring spreads keys, not load. One very popular key stays a problem.
references:
  - {kind: article, title: Hashing, url: "https://samwho.dev/hashing/", source: samwho, minutes: 20, why: "What makes a good hash function, with interactive pictures. The basis for this lesson."}
  - {kind: paper, title: "Dynamo: Amazon's highly available key-value store", url: "https://www.allthingsdistributed.com/files/amazon-dynamo-sosp2007.pdf", source: Amazon, minutes: 60, why: "Section 4.2 explains the ring, and section 6.2 why Amazon later improved the division."}
  - {kind: video, title: "What is CONSISTENT HASHING and Where is it used?", url: "https://www.youtube.com/watch?v=zaRkONvyGr8", source: Gaurav Sen, minutes: 10, why: "The same idea drawn on a board, at a leisurely pace."}
interview:
  - q: Why not simply hash(key) modulo N?
    level: intermediate
    a: It works as long as N stays the same. If one of ten servers is added or fails, the result changes for about nine out of ten keys. With a cache nearly every request misses at that moment, and the database gets everything. With a store, nearly all the data would have to be moved. With consistent hashing, only about one key in N moves, which is the least possible if the new server is to get its fair share.
  - q: What are virtual nodes for?
    level: advanced
    a: With one place per server, the sections of the ring are of very different lengths, so the load is uneven. And if a server fails, its entire load falls on a single neighbour. If each server has, say, a hundred places, the sections even out, and a failing server's load is spread over all the others. A stronger machine can also simply be given more places. The price is a larger table and more work in rebuilding copies.
---
Ten cache servers hold a million entries. How does the shop know which server product 42 is on, without asking all ten?

It calculates: turn "42" into a number, divide by 10, take the remainder. The remainder is 3, so server 3. Everybody who calculates arrives at the same result. No directory, no question. **Perfect.**

On Friday an eleventh server is added.

## The day everything moves

Now you divide by 11 instead of 10. And the remainder is a different one, for nearly every key.

:::bars
title: How many keys end up on a different server when one is added?
unit: "%"
caption: "Going from 10 to 11 servers. With modulo, about 10 out of 11 change; on the ring, about 1 out of 11."
items:
  - {label: "Modulo", value: 91}
  - {label: "Ring", value: 9}
:::

With a cache it means: 91% of all requests look in the wrong place, find nothing, and go to the database. All at the same moment. You wanted *more* capacity and have triggered an outage. The same happens if a server **fails**.

## The ring

The idea that helps is from 1997. Imagine a clock face. Servers and keys are both given a place on it by the same calculation. And the rule is:

> **Every key belongs to the next server clockwise.**

:::slides
title: Four servers on the clock face
nodes:
  a: server 5.4,0 A | at 12 o'clock
  b: server 9.6,1.7 B | at 3 o'clock
  c: server 5.4,3.4 C | at 6 o'clock
  d: server 1.2,1.7 D | at 9 o'clock
  n: server 8.6,3.6 New | at 5 o'clock
frames:
  - title: "The rule"
    text: "A key at 1 o'clock belongs to B. One at 4 o'clock belongs to C. One at 10 o'clock belongs to A."
    links: ["a -> b", "b -> c", "c -> d", "d -> a"]
  - title: "B fails"
    text: Its keys now go to the next one clockwise, C. Everything on A, C and D stays where it is.
    links: ["a ~> c: B's share", "c -> d", "d -> a"]
    hot: [b]
  - title: "A new one joins"
    text: "It takes its place at 5 o'clock. It gets the keys between 3 and 5, which used to belong to C. Nobody else notices anything."
    links: ["c ~> n: keys from 3 to 5"]
:::

When one server is added to ten, about an eleventh of the keys moves. It can't be less, because the new one has to get its share from somewhere.

:::quiz
questions:
  - q: "Servers are at 12, 3, 6 and 9 o'clock. Which one does a key at 7 o'clock belong to?"
    options: ["The one at 6", "The one at 12", "The one at 9", "All of them"]
    answer: 3
    why: "Always onwards clockwise to the next server. From 7 o'clock that's 9."
  - q: "In the first picture, D fails too (at 9 o'clock). Who has to take over its load?"
    options: ["All the others in equal parts", "Only A, at 12 o'clock", "Only C, at 6 o'clock", "Nobody"]
    answer: 2
    why: "And that's a problem: A suddenly has twice the load. The next section shows the remedy."
:::

## Many places for each

With only four points on the ring, there are two weaknesses. The sections come out unevenly, because places are assigned as if at random. And if a server fails, **a single neighbour** gets everything and may fail as well.

The remedy is simple. Every server is given not one place but a hundred, scattered all over the ring. These are called **virtual nodes**.

:::compare
title: What it improves
tabs:
  - label: Evenness
    text: |
      A hundred random sections even each other out, like a hundred throws of a die. Nobody gets twice as much as the others any more.
  - label: Failure
    text: |
      The hundred sections of the failed server have different neighbours. Its load is spread over **everybody**.
  - label: Unequal machines
    text: |
      The new machine is twice as strong? It gets 200 places.
:::

## In twenty lines

```python
import bisect, hashlib

def place(text):
    return int(hashlib.md5(text.encode()).hexdigest(), 16)

class Ring:
    def __init__(self, servers, places=100):
        self.ring = sorted((place(f"{s}#{i}"), s) for s in servers for i in range(places))
        self.points = [p for p, _ in self.ring]

    def server_for(self, key):
        i = bisect.bisect(self.points, place(key)) % len(self.ring)
        return self.ring[i][1]
```

`bisect` finds the next point clockwise, and the `% len` takes care of the leap from the end back to the beginning. That's the whole secret.

## Where you'll meet it

Cache clients, distributed databases such as Cassandra, CDNs and load balancers use it in various forms. But it isn't always the best choice.

:::sort
prompt: Is a ring worth it?
buckets: [A ring helps, Something simpler is better]
items:
  - {text: "20 cache servers, sometimes one is added or fails", into: A ring helps, why: "Precisely the case for which it was invented."}
  - {text: "Splitting up a database that you want to move under control", into: Something simpler is better, why: "Fixed logical parts and a table show who's where. You can move them deliberately."}
  - {text: "Three servers that never change", into: Something simpler is better, why: "Modulo is enough. The trap only shuts when the number changes."}
  - {text: "Directing requests to the server that already has the right data in memory", into: A ring helps, why: "Even without a central directory, everybody gets to the same place."}
:::

There's an even simpler relative: **rendezvous hashing**. For each key you calculate a score for every server, and the highest wins. If a server is missing, the second-best simply moves up. With a few dozen servers, it's the prettier solution, because you don't have to maintain a ring.

:::note
kind: warning
title: Even keys aren't even load
text: "The ring gives every server the same number of **keys**. But if one key belongs to a pop star and is requested a million times a second, the ring faithfully sends the entire million to one server. Against that, only other remedies help: an additional small cache in every application server, or several copies of this one key."
:::

:::think
prompt: |
  You're running 8 cache servers with a ring. Each is at 70% of its capacity, and the database could bear at most a third of the traffic at present being absorbed. One cache server fails. Work out what happens to the remaining caches and to the database.
answer: |
  **The caches.** The failed one had an eighth of the keys. With virtual nodes, it's spread over seven. Each now has 70% × 8/7 = 80% load. That's fine. *Without* virtual nodes, one neighbour would get the lot, 140%, and would fail too.

  **The database.** An eighth of the keys, 12.5%, is empty at first. These requests go to the database until the entries are loaded again. A third would be bearable, so 12.5% is no problem. And because popular entries are back within seconds, it's soon over.

  With modulo, 7 out of 8 keys would have looked in the wrong place. 87.5% of the traffic would have hit the database, which can bear 33%. The failure of one cache server would have become a complete outage. That's the whole value of this lesson in two numbers.
:::
