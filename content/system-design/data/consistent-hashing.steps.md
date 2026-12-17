## 1
### The setup

You have three cache servers, A, B and C, sitting in front of a database. Millions of user profiles are cached across them. Each profile should live on one server, so you need a rule that says which.

The first rule everybody writes is this:

```python
def server_for(key):
    return servers[stable_hash(key) % len(servers)]
```

Read it from the inside out. `stable_hash(key)` turns `"user:42"` into a large number, say 8,394. `% 3` takes the remainder after dividing by 3, which is 0, 1 or 2. That picks A, B or C.

It is fast, it needs no coordination, every app server computes the same answer, and keys spread evenly. It works perfectly. **Until the day the number of servers changes.**

### The day it changes

Black Friday is coming and you add a fourth cache server, D, to be safe. `len(servers)` becomes 4. Nothing else changed. Compute where a few keys live now:

| Key | Hash | `% 3` (yesterday) | `% 4` (today) | Still there? |
|---|---|---|---|---|
| user:42 | 8,394 | 0 → A | 2 → C | **No** |
| user:43 | 5,117 | 2 → C | 1 → B | **No** |
| user:44 | 3,612 | 0 → A | 0 → A | Yes |
| user:45 | 9,940 | 1 → B | 0 → A | **No** |
| user:46 | 7,231 | 1 → B | 3 → D | **No** |
| user:47 | 2,498 | 2 → C | 2 → C | Yes |
| user:48 | 6,775 | 1 → B | 3 → D | **No** |
| user:49 | 4,043 | 2 → C | 3 → D | **No** |

Look at the last column. You added one server, and **about three quarters of all keys now point at the wrong place.** Not a quarter, which is D's fair share. Three quarters.

Notice the particularly silly rows: user:42 moved from A to C. Both of those servers existed yesterday and both exist today. The move achieved nothing at all.

### Why that is an outage

"Points at the wrong place" sounds mild. Play it forward with real numbers.

- Traffic: 100,000 reads a second
- Hit rate yesterday: 95%, so the database saw **5,000 reads a second**
- You add D. 75% of keys are looked up on a server that does not have them
- Hit rate drops to roughly 25%, so the database sees about **75,000 reads a second**

A database sized for 5,000 just received fifteen times its normal load, in the second you deployed a change **that was meant to add capacity.** It falls over. Because it falls over, the cache cannot refill. The site is down.

Removing a server is exactly as bad. So a single cache server crashing at 3 am, the event you have several servers to survive, would do the same thing.

### State the problem precisely

When we go from 3 servers to 4, the new server should end up with about a quarter of the keys. So **a quarter of the keys must move.** That is unavoidable. What is avoidable is all the other movement.

> We want a rule where, when a server is added or removed, **only the keys that have to move do move.**

That is the entire problem, and consistent hashing is the answer to it. The modulo fails because the *number of servers* is part of the formula, so changing that number changes the answer for almost every key. We need a formula that does not contain it.

### Reading the diagram

One key, `user:42`, its hash, and three cache servers. Hold on to that key. We will follow it for the rest of the lesson and watch what happens to it when servers come and go.

### What an interviewer will push on

*"Why not just do the resize at night, when traffic is low?"* It helps for a planned resize. It does nothing for an unplanned one, and servers fail when they like. Autoscaling also changes the count without asking you. The mapping itself has to tolerate change.

> **New words**
> - **Hash:** a function that turns a key into a number that looks random but is always the same for the same key.
> - **Modulo (`%`):** the remainder after division.
> - **Hit rate:** the share of requests answered from the cache.
> - **Cold cache:** a cache that does not yet hold the data being asked for.

### Check yourself

**1. You go from 9 cache servers to 10 using `hash % N`. Roughly what share of keys changes server?**
About 90%. A key stays only if the remainder happens to be the same for both divisors, which is about one in ten.

**2. What is the minimum share of keys that must move when going from 9 servers to 10?**
About a tenth: the new server's fair share.

## 2
### Stop counting servers. Give everything a position.

Here is the idea, first without computers.

Imagine a round dinner table with three waiters standing at different points around it. Guests sit down anywhere around the table. The rule for who serves you is: **look clockwise from your seat. The first waiter you come to is yours.**

Notice what the rule does not mention: **how many waiters there are.** That is the whole trick.

### Now with hashes

Take the range of numbers a hash function can produce, 0 up to about 4.29 billion, and imagine it bent into a circle, so that the largest value is next to zero. This is the **ring**.

Then place two kinds of things on it, **using the same hash function for both**:

1. **Each server**, by hashing its name
2. **Each key**, by hashing the key

To keep the numbers readable, pretend the ring runs from 0 to 100:

```
                        0
                        │
              C (85)    │    A (15)
                   ●    │   ●
                        │
                        │
                        │
           user:42 (71) ◆
                        
                             ● B (48)
```

Server A hashed to 15, B to 48, C to 85. And `user:42` hashed to 71.

### The lookup rule

> A key belongs to **the first server at or after its position, going clockwise.**

So for `user:42` at 71: walk clockwise. 72, 73, ... nothing, nothing ... 85. **That is C.** `user:42` lives on C.

Each server therefore owns the stretch of ring behind it, back to the previous server:

| Server | Position | Owns keys that hash into |
|---|---|---|
| A | 15 | 86 to 100, and 0 to 15 |
| B | 48 | 16 to 48 |
| C | 85 | 49 to 85 |

Look at A's row. It wraps around past the top. A key at 92 walks clockwise, passes 100, continues from 0, and reaches A at 15. **That wrapping is the only reason it is a circle** and not a line.

### In code, it is very short

There is no actual circle in memory. It is a sorted list and a binary search:

```python
import bisect

ring = [(15, "A"), (48, "B"), (85, "C")]
points = [p for p, _ in ring]

def server_for(key):
    h = position(key)                # 0..100
    i = bisect.bisect_left(points, h)
    return ring[i % len(ring)][1]    # wrap around
```

`bisect_left` finds the first server position that is at least `h`. If there is none, because `h` is past the last server, `i` equals the length of the list and `% len(ring)` turns it into 0: the wrap.

A lookup is O(log n) in the number of servers, which for a few hundred servers is nothing.

### Compare it with the modulo

| | `hash % N` | Ring |
|---|---|---|
| Depends on | The key and **how many servers exist** | The key and **where the servers are** |
| Add a server | Nearly every answer changes | Only answers near the new server change |
| Lookup cost | O(1) | O(log N) |
| State needed | The server count | The list of server positions |

We gave up a trivial amount of speed and a few bytes of memory. In the next step we see what we bought.

### One requirement people forget

Every client must compute **the same ring.** If one app server thinks there are three cache nodes and another thinks there are four, they will send the same key to different places, and you get misses and, worse, two different cached values for one user. So the membership list comes from one shared source: a configuration service, or the cluster itself.

### Reading the diagram

The ring, three cache servers placed on it, and `user:42` with an arrow to its owner. Before moving on, answer this from the picture: if B disappeared, would `user:42` be affected? It should be obvious that it would not. That intuition is the lesson.

### What an interviewer will push on

*"Walk me through a lookup."* Do it concretely, in three sentences: "Hash the key to a point on the ring. Binary search the sorted list of node positions for the first one at or after that point. If we run off the end, wrap to the first node." Being able to say the implementation shows you understand it and did not memorise a picture.

> **New words**
> - **Ring:** the range of hash values treated as a circle.
> - **Owner:** the server responsible for a given key, here the first one clockwise from the key.
> - **Binary search:** finding a position in a sorted list by repeatedly halving the search range.

### Check yourself

**1. Servers are at 10, 40 and 70. A key hashes to 55. Which server owns it? What about a key at 83?**
55 goes to the server at 70. 83 is past the last server, so it wraps round to the server at 10.

**2. Why must servers and keys be hashed into the same range?**
Because ownership is defined by comparing their positions. They have to be points on the same ring.

## 3
### Now add a server, and watch how little happens

Same ring as before. A at 15, B at 48, C at 85. We add a new server, E, and its name happens to hash to **65**.

Before:

```
0 ────── A(15) ────── B(48) ─────────────── C(85) ── 100
  owned by A   owned by B      owned by C        A
```

After:

```
0 ────── A(15) ────── B(48) ──── E(65) ──── C(85) ── 100
  owned by A   owned by B   owned by E  owned by C  A
```

Compare the two lines. **Exactly one stretch changed hands:** keys between 49 and 65 used to walk clockwise to C, and now they meet E first.

### Check some keys

| Key at | Owner before | Owner after | Moved? |
|---|---|---|---|
| 8 | A | A | No |
| 33 | B | B | No |
| **57** | C | **E** | **Yes** |
| 71 (user:42) | C | C | No |
| 92 | A | A | No |

A's keys did not move. B's keys did not move. Even most of C's keys did not move. And look at what never happens: **no key moves from one old server to another old server.** Every key that moves, moves *to the newcomer*. That is precisely the property we asked for at the end of step 1.

### How much moves, on average?

With N servers placed randomly, the newcomer takes over, on average, **about 1/N of the keys.**

| Going from | Modulo moves | Ring moves (on average) |
|---|---|---|
| 3 to 4 servers | 75% | 25% |
| 9 to 10 | 90% | 10% |
| 99 to 100 | 99% | **1%** |

Read the last row. The larger the cluster, the worse modulo gets and the better the ring gets.

Replay Black Friday from step 1. Going from 3 to 4, hit rate drops from 95% to roughly 71% and not to 25%. At a hundred servers, adding one would hardly show on a graph.

### Removing a server is the same, in reverse

Say E crashes. Take its point off the ring. Keys between 49 and 65 walk clockwise, no longer meet E, and continue to C. **Only E's keys are affected.** Everyone else's cache stays warm.

Nothing needs to be announced to the keys or rewritten. Clients learn the new membership list and their lookups simply come out differently for that one stretch.

### What "move" means depends on what the servers hold

This distinction matters in an interview:

- **In a cache**, nothing is copied. The moved keys miss once on E, are fetched from the database, and fill in naturally. The old copies on C expire.
- **In a database**, the data is the only copy that matters, so **it must actually be transferred** from C to E before E can answer for it. Stores like Cassandra stream the affected range to the new node first and hand over ownership afterwards.

The ring tells you *which* keys move. It does not move them for you.

### Easing the newcomer in

Even 25% of keys going cold at once can be a meaningful spike on the database. Common softeners:

- Add servers one at a time and let each warm up
- Pre-fill the new server with its range before putting it on the ring
- On a miss at the new owner, try the previous owner before going to the database

### Reading the diagram

The new node E on the ring, with the arc it takes over highlighted, about 1/N of the circle. The other arcs are exactly as they were in the previous step.

### What an interviewer will push on

*"A node goes down for 30 seconds and comes back. What happens to its keys?"* While it is out, its keys go to its clockwise neighbour, which fills them from the database. When it returns, they go back to it, and **it may hold stale values** for anything written during those 30 seconds. So for a cache, have a rejoining node start empty or rely on short TTLs. For a database, this is what hinted handoff and repair exist for.

> **New words**
> - **Membership:** the current set of servers that are part of the ring.
> - **Predecessor / successor:** the previous and next server around the ring.
> - **Hinted handoff:** another node temporarily accepting writes on behalf of a node that is down, and passing them on when it returns.

### Check yourself

**1. Servers are at 10, 40 and 70. You add one at 50. Which keys move, and from whom?**
Keys from 41 to 50, from the server at 70 to the new server.

**2. One server out of 20 crashes. Roughly what share of cached keys is lost?**
About 5%, its share of the ring. With modulo hashing, about 95% of keys would have been remapped.

## 4
### The picture was flattering

So far the three servers sat at 15, 48 and 85, nicely spread out. But we do not choose those positions. **A hash function does, and it has no idea we want them evenly spaced.**

Hash three real server names and you might get this:

```
0 ── A(12) ─ B(19) ───────────────────────── C(91) ── 100
```

Now work out who owns what:

| Server | Stretch it owns | Share of the ring |
|---|---|---|
| A | 92 to 12, wrapping | 21% |
| B | 13 to 19 | **7%** |
| C | 20 to 91 | **72%** |

You bought three identical servers, and **one is doing ten times the work of another.** C will run out of memory while B is nearly empty. This is not bad luck: with a handful of random points on a circle, very unequal gaps are the normal outcome.

### And failure makes it worse

Now C crashes, under all that load. Its keys walk clockwise to the next server, which is A. **All 72% of them, onto one machine.** A goes from 21% to 93% in an instant, and A falls over too. Its keys go to B, which is now holding everything, and B falls over.

That is a **cascading failure**, and the naive ring is an excellent way to build one.

### The fix: let each server stand in many places

Instead of putting each server on the ring once, put it on **many times**, under slightly different names:

```python
for server in servers:
    for i in range(150):
        point = stable_hash(f"{server}#{i}")
        ring.append((point, server))
ring.sort()
```

`A#0` hashes to one place, `A#1` to a completely different one, and so on. Each of these points is called a **virtual node**. The lookup code does not change at all: find the first point clockwise, and see which real server it belongs to.

The ring now looks like confetti:

```
0 ─A─C─B─B─A─C─A─B─C─C─A─B─A─C─B─A─C─B─A─B─C─ 100
```

### Why this evens things out

It is the same reason that flipping a coin 3 times can easily give all heads, and flipping it 3,000 times gives very close to half. **One random arc per server can be any size. The sum of 150 random arcs is very close to average.**

Roughly, for how far the unluckiest server strays from its fair share:

| Virtual nodes per server | Typical imbalance |
|---|---|
| 1 | Often 2× or more |
| 10 | Around ±30% |
| 100 | Around ±10% |
| 1,000 | Around ±3% |

### It fixes the failure case too

This is the less obvious benefit, and the better one. C's 150 points are scattered all round the ring, so **the point after each of them belongs to a different server.** When C dies, its keys are divided among all the survivors.

In a cluster of 10 servers:

- **One point each:** the dead server's neighbour doubles its load
- **150 points each:** each of the 9 survivors takes on about 11% more

The first is a second outage. The second is a normal afternoon.

### And unequal machines

One more thing falls out for free. Suppose D has twice the memory of the others. **Give it twice as many virtual nodes** and it receives about twice the keys. Weighting needs no new mechanism.

### What it costs

The ring gets bigger. 100 servers × 150 points is 15,000 entries: a few hundred kilobytes, and a binary search of about 14 comparisons. Effectively free. In systems that move real data, very large numbers of virtual nodes make rebalancing and repair more fiddly, which is why databases tend to use fewer, tens to a couple of hundred.

### Reading the diagram

Picture the ring now with each server appearing all around it. The servers are the same machines as before. The only change is how many points on the circle each one claims.

### What an interviewer will push on

*"Why do virtual nodes matter more for failure than for steady-state balance?"* Because without them, all of a dead node's load lands on a single successor, which is the node most likely to fail next. With them, the load is shared by everyone, so losing one node out of N costs each survivor about 1/(N−1) extra.

> **New words**
> - **Virtual node:** one of many positions on the ring belonging to the same physical server.
> - **Cascading failure:** a failure that shifts load onto other components and causes them to fail in turn.
> - **Weighting:** giving some servers a larger share of the keys, here by giving them more virtual nodes.

### Check yourself

**1. A 5-node ring has one point per node. One node dies. Who absorbs its keys?**
Only its clockwise successor. With many virtual nodes, all four survivors would share them.

**2. One of your cache servers has 64 GB and the others have 32 GB. How do you use the extra memory?**
Give the 64 GB server twice as many virtual nodes, so it owns about twice the keys.

## 5
### What it solves, and what it does not

Consistent hashing gives you two things:

1. Keys are spread roughly evenly over servers
2. Adding or removing a server moves only about 1/N of them

It is important to notice what those sentences are about. **They are about keys. They say nothing about traffic.**

### The celebrity problem

Ten cache servers, a perfect ring, each holding very close to 10% of the keys. Then a footballer with 200 million fans posts that they are retiring. The key `post:99812` is requested **400,000 times a second.**

That is one key. It hashes to one point. It has one owner. So:

| | Keys held | Requests received |
|---|---|---|
| Server 7 | 10% | **400,000/s, and it is down** |
| The other nine | 10% each | almost idle |

By the measure consistent hashing cares about, the cluster is **perfectly balanced** while one machine melts. Adding servers will not help. Adding virtual nodes will not help. The key still has one owner.

### What does help

The solutions all have the same shape: **stop letting one machine be the only one that can answer for this key.**

**Cache it in the app servers.** Keep the hottest few hundred keys in each app server's own memory for a second or two. With 50 app servers and a 1-second TTL, server 7 goes from 400,000 requests a second to about 50. This is usually the first thing to do.

**Replicate the key.** Store it under several names and have readers pick one at random:

```python
def read_hot(key):
    copy = random.randrange(8)
    return cache.get(f"{key}#{copy}")
```

Eight copies land on up to eight different servers. The price is that a write or an invalidation must touch all eight.

**Split it, if it is written a lot.** A like counter being incremented 50,000 times a second can be kept as 16 counters that are summed when read.

**Merge duplicate requests.** If 5,000 requests for the same missing key arrive together, let one fetch it and have the others wait for that answer. This is request coalescing.

### Where you will meet consistent hashing

Naming real uses is worth doing in an interview, and these are safe:

| System | What the keys are | What the servers are |
|---|---|---|
| Memcached client libraries | Cache keys | Cache servers |
| Amazon's Dynamo design, Cassandra, Riak | Row partition keys | Database nodes |
| Load balancers, such as Envoy's ring hash | User or session ids | Backend instances |
| CDNs | URLs | Cache machines inside one location |

### And where you will not

It is just as useful to know the alternatives, because not everything that shards uses a ring.

- **Redis Cluster** uses 16,384 fixed **hash slots** and an explicit map from slot to node. It achieves the same goal, limited movement, with a lookup table in place of a ring.
- **Many sharded SQL setups** do the same: a fixed number of logical partitions and a partition map. It gives operators direct control over what moves when.
- **Rendezvous hashing** scores every server for a given key and picks the highest. It has the same minimal-movement property, needs no ring or virtual nodes, and is very simple for small numbers of servers.

```python
def owner(key, servers):
    return max(servers,
               key=lambda s: stable_hash(f"{s}:{key}"))
```

### When to reach for it

- You are spreading keys over a set of servers, **and**
- that set changes, by scaling or by failure, **and**
- moving a key is expensive, because it means a cache miss or a data transfer

If the servers are stateless, you need none of this. Any load balancing will do, since no server holds anything in particular.

### How to say it in an interview

> "The cache tier is partitioned with consistent hashing and about 150 virtual nodes per server, so losing or adding a node remaps roughly 1/N of keys and spreads them over the survivors. That balances keys, not traffic, so for very hot keys I'd add a short-TTL local cache on the app servers."

The last sentence is the one that separates a candidate who has read about it from one who has run it.

### Reading the diagram

The same ring, at the end of its journey: servers, a newcomer, `user:42` still finding its owner. Look at it and imagine every arrow in the system pointing at that one key. Nothing about the picture would rebalance it.

### What an interviewer will push on

*"Design the hot-key detection. How do you know which keys to cache locally?"* You cannot keep an exact counter for every key, so sample requests or use an approximate top-K structure on each app server, promote keys that cross a rate threshold into the local cache, and let them fall out when they cool down.

> **New words**
> - **Hot key:** a single key receiving a very large share of requests.
> - **TTL:** time to live. How long a cached value is kept before it expires.
> - **Hash slot:** one of a fixed number of buckets that keys hash into, assigned to nodes by an explicit map.
> - **Rendezvous hashing:** choosing the owner of a key as the server with the highest hash of the server and key combined.

### Check yourself

**1. Your ring has perfect balance of keys and one server is at 100% CPU. What do you suspect?**
A hot key. Consistent hashing balances how many keys each server has, not how often each key is requested.

**2. You replicate a hot key to 8 copies. What operation just became more expensive?**
Writes and invalidations, which now have to update or delete all eight copies.

**3. Do stateless web servers behind a load balancer need consistent hashing?**
Usually not. They hold nothing specific to a key, so any server can take any request.
