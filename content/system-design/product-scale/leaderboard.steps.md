## 1
### The screen at the end of the match

You finish a game of carrom on your phone against somebody in Kochi. You won. This appears:

```
┌──────────────────────────────┐
│  THIS WEEK                   │
│                              │
│   1.  Aarav_K       48,210   │
│   2.  meera.plays   47,985   │
│   3.  TheBoss       47,102   │
│   ⋮                          │
│ ─────────────────────────    │
│  41,207.  sana      12,480   │
│  41,208.  YOU  ▲    12,465   │
│  41,209.  dev_99    12,455   │
└──────────────────────────────┘
```

A leaderboard. It looks like a sorted list, and in a way the whole lesson is about **how hard it is to keep a list sorted when it has ten million entries and changes a thousand times a second.**

### Three questions

Read the screen again. It is asking the system three different things, and it is worth naming them separately, **because they will turn out to have very different costs.**

| | Question | In the picture |
|---|---|---|
| **1. Top N** | Who are the best 100? | The top of the screen |
| **2. My rank** | **How many people are ahead of me?** | *41,208* |
| **3. My neighbours** | Who is just above and just below me? | *sana* and *dev_99* |

The first is the same for everybody, and can be cached. **The second is different for every single player, and is the hard one.** The third is easy once you know the second.

### Numbers

```
players                         10,000,000
matches finishing               2,000 per second, peak 10,000
score updates                   ~2 per match  →  20,000 /s at peak
leaderboard views               50,000 per second
```

And how fresh it must be: **within a few seconds.** A player who has just won wants to see themselves move up. Nobody would notice a delay of two seconds, and everybody would notice ten minutes.

### How big is the data?

Do this sum, because the answer is surprising and it unlocks the design:

```
per player:  id (8 bytes) + score (8 bytes) + overhead  ≈  100 bytes
× 10 million players                                    ≈  1 GB
```

**One gigabyte.** The entire leaderboard of a very successful game **fits in the memory of one ordinary server.** Many candidates reach for sharding in the first five minutes. Computing this first is what stops you.

### Questions to ask the interviewer

A handful change the design, and asking them is part of the answer:

- **Which periods?** All-time only, or also daily and weekly? (Each is a separate board)
- **Which scopes?** Global, per country, among friends? (Friends is a different problem: a few hundred scores, sorted on demand)
- **Can a score go down?** A rating can. Total points cannot
- **How are ties broken?** *Two players have 12,465. Who is 41,208?*
- **Is there money on it?** **If the top ten win prizes, correctness and cheating move to the centre of the design**

### Ties, briefly

The fourth deserves a decision now, since it affects storage. The usual rule: **whoever reached the score first ranks higher.** It can be folded into the number that is sorted on, so that no second comparison is needed:

```python
def sort_value(points, reached_at_s, season_end_s):
    # points dominate. earlier time = larger bonus
    return points * 10_000_000 + (season_end_s - reached_at_s)
```

Sana and you both have 12,480 points. Sana got there on Tuesday and you on Thursday, **so Sana's combined value is larger.** (One care point: the result must fit exactly in the number type used for scores. Redis scores are doubles, exact up to 2⁵³, about 9 × 10¹⁵.)

### The problems, in order

| Problem | Step |
|---|---|
| Why a normal database struggles | 2 |
| **A data structure that answers all three questions quickly** | 3 |
| Getting scores in safely | 4 |
| When one server really is not enough | 5 |
| Whether exact rank is needed at all | 6 |
| Losing the server | 7 |

### Reading the diagram

Two boxes: a **game server** and a **player**, with no arrows yet. **Note that they are different boxes.** Scores will come *from* the game server and views will go *to* the player. A design where the player's phone reports its own score has already lost, for a reason step 4 makes clear.

### What an interviewer will push on

*"Design a leaderboard for 10 million players."* Name the three queries, top N, my rank and my neighbours, and point out that rank is the expensive one. Estimate that the whole board is about a gigabyte. Ask about periods, ties and prizes, then propose an in-memory sorted set fed by server-reported results.

> **New words**
> - **Rank:** a player's position in the ordering, equal to one plus the number of players ahead.
> - **Top N:** the N highest-scoring entries.

### Check yourself

**1. Of top 100, my rank and my neighbours, which is hardest to cache?**
My rank. The top 100 is identical for everyone, while the rank is different for each player and changes as others play.

**2. A game has 40 million players at about 100 bytes per entry. How much memory does one board need?**
About 4 GB.

## 2
### Try the database first

It is always worth asking whether the boring thing works. We have a database, and the scores are in it.

```sql
CREATE TABLE scores (
  player_id  bigint  PRIMARY KEY,
  points     bigint  NOT NULL
);
CREATE INDEX ON scores (points DESC);
```

Now write the three queries.

### Top 100: excellent

```sql
SELECT player_id, points
FROM   scores
ORDER  BY points DESC
LIMIT  100;
```

The index is already in this order. **The database reads the first 100 entries and stops.** Under a millisecond, whether there are a thousand players or ten million. No complaints.

### My rank: a problem

How do you ask a database what position a row is in? **You count the rows ahead of it.**

```sql
SELECT count(*) + 1 AS rank
FROM   scores
WHERE  points > 12465;
```

It looks as innocent as the previous one. **It is completely different.**

### Why

Think about what the database must physically do. The index is a B-tree. It can find the first entry with 12,465 points very quickly, in a few steps. **But a B-tree does not know how many entries lie to one side of that point.** It keeps them in order. It does not keep them numbered.

So to count the players above you, **it walks past every one of them.**

```
index on points, highest first

  48,210  ┐
  47,985  │
  47,102  │
    ⋮     │   41,207 entries.
    ⋮     │   each one visited, to add 1 to a counter
  12,480  ┘
  12,465  ◀── you
  12,455
    ⋮         (the rest are not touched)
```

The cost is proportional to **your rank.** So:

| Player | Rank | Index entries read | Time |
|---|---:|---:|---:|
| Aarav_K | 1 | 0 | instant |
| You | 41,208 | 41,207 | ~10 ms |
| A casual player | 5,000,000 | **5,000,000** | **~1 second** |

**The query is fast for the few people at the top and slow for the millions in the middle.** Which is a trap, because when you test it with your own excellent score, it looks fine.

### Multiply by the traffic

The median player has about five million people ahead of them.

```
rank views                 50,000 per second
rows counted, on average   5,000,000
                           ─────────────────
index entries per second   250,000,000,000
```

A quarter of a trillion index reads a second. **No database does that.** And meanwhile 20,000 score updates a second are moving rows around in the same index.

### The obvious rescues

Each of these will be suggested. Each has a clear answer:

**"Store the rank in a column."** Then reading it is instant. **But when you jump from 41,208 to 30,000, eleven thousand other players have all moved down by one.** One match result has become eleven thousand row updates. You have moved the cost from reads to writes and made it worse.

**"Recompute all ranks every minute with a window function."**

```sql
SELECT player_id,
       rank() OVER (ORDER BY points DESC)
FROM   scores;
```

It sorts ten million rows each time, and the answer is up to a minute old. **For a leaderboard that updates daily, this is genuinely a good answer.** For "within seconds", it is not.

**"Cache the rank."** It is different per player, and it is invalidated by *other people's* matches. The hit rate would be poor and the numbers would contradict each other.

**"Add read replicas."** Each replica still has to count five million rows per query.

### Name what is missing

This is the useful part, because it tells you what to look for. We want a structure that:

1. **Keeps entries in order** (the B-tree does this)
2. **Lets one entry move cheaply** (the B-tree does this)
3. **Knows how many entries are before any given entry, without counting them** (**the B-tree does not**)

It is the third property, and only the third. **A sorted structure that also maintains counts is called an order-statistic structure**, and there is one sitting in Redis, ready to use. That is the next step.

### When SQL is the right answer

For balance, and it is worth saying: with **50,000 players**, the count takes a few milliseconds and this entire lesson is unnecessary. A leaderboard for an office fitness challenge should be a table and an `ORDER BY`. **The requirement that changes the design is scale combined with live rank.**

### Reading the diagram

One new box: **match results.** Imagine the rank query running against it for a player in the middle of the table, **and picture how much of the box lights up.** Then imagine fifty thousand of those a second.

### What an interviewer will push on

*"Why not just use Postgres with an index on score?"* Top N is fine. But a player's rank is a count of rows with a higher score, and a B-tree doesn't keep counts, so it costs time proportional to the rank: millions of index entries for a mid-table player. Storing the rank instead makes each update rewrite many rows.

> **New words**
> - **B-tree:** the standard ordered index structure in databases. It supports fast lookup and range scans.
> - **Order-statistic structure:** an ordered structure that can also return the position of an element efficiently.

### Check yourself

**1. With an index on score, roughly how many index entries does `count(*) WHERE points > x` read for a player ranked 2 millionth?**
About 2 million.

**2. Why is storing each player's rank in a column a poor solution?**
When one player moves up many places, every player they pass changes rank, so a single score change causes a very large number of writes.

## 3
### A structure that knows its own positions

Redis has a data type called a **sorted set**, and it answers all three questions from step 1, directly, as built-in commands.

It holds members, here player ids, each with a numeric score, kept in score order.

```
> ZADD weekly 48210 aarav  47985 meera  12465 you  12480 sana  12455 dev
(integer) 5

> ZREVRANGE weekly 0 2 WITHSCORES          # top 3
1) "aarav"  2) "48210"
3) "meera"  4) "47985"
5) "sana"   6) "12480"

> ZREVRANK weekly you                      # how many are ahead of me?
(integer) 3

> ZREVRANGE weekly 2 4                     # me and my neighbours
1) "sana"
2) "you"
3) "dev"
```

The whole feature, in four commands. **And each one takes about the same time with ten million members as with five.**

### The API, in full

| Question | Command | Cost |
|---|---|---|
| Set a score | `ZADD board score id` | O(log N) |
| Add to a score | `ZINCRBY board 25 id` | O(log N) |
| **Top 100** | `ZREVRANGE board 0 99` | O(log N + 100) |
| **My rank** | `ZREVRANK board id` | **O(log N)** |
| **My neighbours** | `ZREVRANGE board r-2 r+2` | O(log N + 5) |

For ten million players, **log₂ N is about 23.** The rank query that needed five million steps now needs a couple of dozen.

### How does it do that?

You should be able to explain this, because it is the obvious follow-up. Underneath is a **skip list**, and the idea fits in a picture.

Start with a sorted linked list. Finding anything means walking it, one by one. **So add express lanes**: a second level that links only some of the nodes, and a third that links fewer.

```
level 3   48k ═══════════════════════════════▶ 12k
                        (6 nodes)

level 2   48k ═════════▶ 31k ════════════════▶ 12k
              (3 nodes)         (3 nodes)

level 1   48k ──▶ 47k ──▶ 40k ──▶ 31k ──▶ 25k ──▶ 19k ──▶ 12k
             (1)     (1)     (1)     (1)     (1)     (1)
```

To find a score, start on the top lane, go along until the next hop would overshoot, drop down a level and continue. **Like taking the motorway, then a main road, then your street.** It takes about log N steps.

### And the trick for rank

Look at the numbers in brackets in the picture. **Every express link records how many nodes it jumps over.**

So while searching for a player, **you add up the brackets of the links you take, and when you arrive, the sum is their position.** Find 19k above:

```
take  48k ═▶ 31k     on level 2, jumps 3     total 3
next hop would overshoot → drop to level 1
take  31k ─▶ 25k     jumps 1                 total 4
take  25k ─▶ 19k     jumps 1                 total 5

five nodes are ahead. rank 6.
```

**The rank was computed in three hops, without counting anybody.** That is exactly the third property that the B-tree was missing.

Redis also keeps a hash table from member to score, so that *"what is Sana's score?"* is O(1).

### One set per board and period

Each leaderboard the product shows is its own sorted set, with a key that says which:

```
lb:global:alltime
lb:global:2026-W51          this week
lb:global:2026-12-17        today
lb:IN:2026-W51              India, this week
```

A finished match updates all the boards it belongs to, in one round trip:

```python
def record(player, points, now, country):
    pipe = redis.pipeline()
    for key in boards_for(now, country):    # 4 keys
        pipe.zincrby(key, points, player)
    pipe.execute()
```

And **resetting the weekly board on Monday requires no job at all.** Monday's writes go to `2026-W52`, which starts empty. Last week's key gets a TTL and disappears in a month.

### Does it handle the load?

```
memory     10M members × ~100 bytes          ≈  1 GB per board
writes     20,000 /s × 4 boards              ≈  80,000 ops/s
reads      50,000 /s                         ≈  50,000 ops/s
one Redis node                               ≈  100,000+ ops/s
```

It is within reach of one primary, **with read replicas taking the views.** And the top 100 is identical for everybody, so it can be cached in the application for a second, **which removes a large share of the reads at once.**

### Friends

One scope deserves a different answer. *"Where am I among my friends?"* **Do not build a sorted set per user.** A player has perhaps 200 friends. Fetch their 200 scores with one `ZMSCORE` and sort them in the application. It takes a millisecond.

### Reading the diagram

A new box: **sorted set**, marked *score → player*, with an arrow to the player. The change reads **+ in-memory sorted set per board and period.** For each of the three things on the screen from step 1, **say which command produces it.**

### What an interviewer will push on

*"How do you get a player's rank quickly?"* A Redis sorted set. It's a skip list whose links record how many elements they span, so rank is computed by summing spans along an O(log N) search. Top N and neighbours are range queries on the same structure. One set per board and period, with resets handled by the key name.

> **New words**
> - **Sorted set:** a collection of unique members ordered by a numeric score, supporting rank and range queries.
> - **Skip list:** a layered linked list in which higher levels skip over many elements, giving logarithmic search.

### Check yourself

**1. Which Redis command gives the number of players ahead of player 812 on a board sorted highest first?**
`ZREVRANK board 812`, which is zero-based and so equals the number of players ahead.

**2. How can a daily leaderboard reset at midnight without a job that clears it?**
Put the date in the key. After midnight, writes go to a new empty sorted set, and the old one expires by TTL.

## 4
### Who says what the score is?

We have a fast structure. Now, how do scores get into it? **There is a wrong way that is very tempting, and it deserves to be first.**

### Never from the phone

The player's phone knows the result. It could simply tell us:

```http
POST /scores
{ "player": "you", "points": 12465 }
```

Now open a terminal:

```bash
curl -X POST https://api.example.com/scores \
     -d '{"player": "me", "points": 999999999}'
```

**You are number one in the world**, in eight seconds, without having installed the game. Obfuscating the request, signing it with a key inside the app or checking a checksum only changes how long it takes, **because the phone belongs to the attacker.**

> **Never accept a score from the client.**

The client sends **moves.** The **game server**, which is ours, runs the match, knows the rules and decides who won. **Only the game server may report a result**, over an authenticated internal connection.

```
player's phone  ── "I flick at 32°" ──▶  game server  ── "match m_77: you won, +25" ──▶  score API
   untrusted                              trusted
```

(For a single-player game that runs entirely on the device, this is much harder. Then you replay the recorded inputs on the server, or accept that the board is for fun.)

### Exactly once

The second problem is one you have met in payments and in ad clicks. The game server reports the win. **The response is lost, so it retries.**

```python
redis.zincrby("lb:week", 25, "you")     # attempt 1
redis.zincrby("lb:week", 25, "you")     # attempt 2: +50 for one win
```

An increment is not safe to repeat. **So every match has an id, and the result is recorded under it first, in a database, with a unique constraint.**

```sql
CREATE TABLE match_results (
  match_id     uuid        PRIMARY KEY,
  winner_id    bigint      NOT NULL,
  points       int         NOT NULL,
  finished_at  timestamptz NOT NULL
);
```

```python
def report(match_id, winner, points, at):
    with db.transaction() as tx:
        row = tx.execute("""
            INSERT INTO match_results VALUES (%s, %s, %s, %s)
            ON CONFLICT (match_id) DO NOTHING
            RETURNING match_id
        """, (match_id, winner, points, at)).fetchone()
        if row is None:
            return "already recorded"
        tx.execute("INSERT INTO outbox (match_id) VALUES (%s)",
                   (match_id,))
    return "ok"
```

The second attempt conflicts on the primary key, inserts nothing and returns. **One win, one row.**

### Then the boards

The last line of the transaction wrote to an **outbox**: a note saying *this result needs to be applied.* A worker publishes those as events, and a consumer updates the sorted sets.

```
game server ──▶ score API ──▶ match_results   (the truth, in the database)
                                   │ outbox
                                   ▼
                                events        (Kafka)
                                   │
                                   ▼
                              board updater ──▶ sorted sets  (for reading)
```

Why not write to the database and to Redis directly, one after the other? **Because one of the two can fail.** Database succeeded and Redis timed out, and the win is recorded and never appears on the board. Through the outbox, **an update that fails is retried until it succeeds.** This is the dual-write problem and its standard answer.

### The event can also arrive twice

A queue delivers at least once, so the board updater must itself be safe to repeat. Two good ways:

- **Remember applied match ids** in Redis, checking and applying in one atomic script
- **Or write absolute totals**: compute the player's new total in the database and `ZADD` that value. Setting 12,465 twice is harmless

```lua
-- atomic: apply the match only if not seen
if redis.call('SADD', KEYS[1], ARGV[1]) == 1 then
  redis.call('ZINCRBY', KEYS[2], ARGV[2], ARGV[3])
end
```

### Which store is the truth?

It is worth stating outright, since the rest of the lesson depends on it:

| | `match_results` | The sorted sets |
|---|---|---|
| Role | **The record of what happened** | **A view, derived from it** |
| Storage | Database, durable | Memory |
| If lost | Disaster | **Rebuild it**, step 7 |
| If it disagrees | It is right | It is wrong |

### How late is the board?

The path has several hops, so check it against the requirement. Commit, outbox, queue and update take **perhaps 200 ms to a second.** The target was a few seconds. Fine.

One product touch hides even that: **on the end-of-match screen, the client can show the player their new total immediately**, from the game server's response, while the rank catches up a moment later.

### Cheating that is not a fake request

Server-reported results stop forged scores. They do not stop **two accounts owned by one person playing each other, with one losing on purpose, a thousand times.** That is caught by looking at the results: the same pair repeatedly, matches that end in four seconds, win rates that are impossible. Flagged players are held off the public board pending review. Name it and move on.

### Reading the diagram

The write path has appeared: **game server → score API → match results**, then **events → sorted set.** Trace a win. Then trace it again with the response to the game server lost, and **point to the box where the retry stops having any effect.**

### What an interviewer will push on

*"How does a score get onto the leaderboard?"* Only the game server reports results, never the client. The score API records the match under its unique id in the database, so retries are no-ops, and publishes through an outbox. A consumer applies it idempotently to the sorted sets, which are a derived view.

> **New words**
> - **Idempotent:** safe to perform more than once, with the same effect as performing it once.
> - **Outbox:** a table written in the same transaction as the data, holding messages to be published afterwards.

### Check yourself

**1. A game server times out waiting for the score API and resends the result for match m_90. What prevents double points?**
The match id is the primary key of the results table. The second insert conflicts and nothing further happens.

**2. Why not have the API write to the database and then to Redis in the same request handler?**
The second write can fail after the first has committed, leaving the board permanently missing a result. An outbox makes the update retryable.

## 5
### "Now shard it"

At some point the interviewer says it: **"Now we have 500 million players. It doesn't fit on one machine."**

This is a good question, because **both obvious ways of sharding break something**, and seeing why is the answer.

### First, check that it is needed

Before agreeing, one sentence of arithmetic: 500 million × 100 bytes is **50 GB**, and Redis instances with 128 GB exist. It may be reasonable not to shard at all. Also, **most of those players did not play this week**, so the weekly board may have 30 million entries.

*"I'd first check whether it's needed: the active weekly board is a few GB. But let's say it is."* That is a strong way to begin.

### Option 1: shard by player

The default move. Hash the player id, and put each player on one of ten shards.

```
shard 0   players whose id % 10 == 0    50M players, sorted among themselves
shard 1   players whose id % 10 == 1    50M players, sorted among themselves
  ⋮
shard 9   players whose id % 10 == 9    50M players, sorted among themselves
```

Writes are perfect: one shard per update, evenly spread. **Now ask the three questions.**

**Top 100.** The best player might be on any shard. So ask all ten for their top 100 and merge 1,000 entries. **Workable.**

**My rank.** You have 12,465 points. How many people are ahead of you? **Some on every shard.** So ask all ten *"how many of yours are above 12,465?"* and add the answers.

```python
def rank(score):
    counts = parallel(
        shard.zcount("board", f"({score}", "+inf")
        for shard in shards)
    return sum(counts) + 1
```

It is correct. But look at the cost: **every rank view is now a request to every shard.**

```
50,000 rank views a second  ×  10 shards  =  500,000 operations a second
```

and each shard receives **all 50,000.** Doubling the shards does not reduce the read load on any of them at all. And each view is as slow as the slowest of the ten.

**My neighbours**: also a scatter to all shards, and a merge.

### Option 2: shard by score

So split the other way: **by where you are on the board.**

```
shard A   scores 40,000 and above
shard B   scores 20,000 – 39,999
shard C   scores 10,000 – 19,999       ◀── you, at 12,465
shard D   scores below 10,000
```

Now the queries are lovely:

- **Top 100**: ask shard A
- **My neighbours**: ask shard C
- **My rank**: my rank within C, **plus the sizes of A and B**, which are two counters

**And then somebody wins a match.** You go from 19,990 to 20,015. **You now belong on shard B.** You must be deleted from C and inserted into B, on two different machines, and for a moment you are on both or on neither.

And then look at how scores are really distributed. **Most players have very few points.**

```
shard A   █                                2 million players
shard B   ███                             20 million
shard C   ████████                        78 million
shard D   ████████████████████████████   400 million   ◀── 80% of everything
```

Shard D has 80% of the players, and nearly all the writes, since that is where new players are. **The ranges must be chosen by percentile, and rechosen as the distribution moves**, which means migrating millions of entries.

### Side by side

| | **By player** | **By score range** |
|---|---|---|
| A score update | **One shard** | One shard, **or a move between two** |
| Top 100 | Ask all, merge | **One shard** |
| **My rank** | **Ask all shards, every time** | **One shard plus counters** |
| Neighbours | Ask all, merge | **One shard** |
| Balance | **Even, automatically** | **Badly skewed. Needs rebalancing** |

**Each is good at what the other is bad at.** That sentence is the answer to the question. Then you choose.

### A practical combination

What tends to work, and it falls out of noticing that **different parts of the board have different requirements**:

- **A small exact board for the top**, say the best 100,000 players, **in one sorted set.** It answers top 100, and exact rank and neighbours for everyone who really cares about them
- **For everybody else, a histogram of scores**: how many players have 0–99 points, how many have 100–199 and so on. **It is a few thousand counters**, and rank is approximated by adding the buckets above you

```python
def approx_rank(score):
    b = bucket_of(score)
    above = sum(hist[b + 1:])              # whole buckets above me
    within = hist[b] * fraction_above(score, b)
    return int(above + within) + 1
```

No scatter, no migration and a few kilobytes of memory. **It gives up exactness for most players**, and whether that is acceptable is the next step.

### Reading the diagram

A new box: **score histogram**, fed from the same events as the sorted set. Ask it *"how many players are above 12,465?"* and then ask the sorted set. **One answers from a few thousand numbers and one from ten million entries.**

### What an interviewer will push on

*"How do you shard the leaderboard?"* First check whether it's needed. Then: by player, writes are easy but every rank query fans out to all shards. By score range, rank is cheap but players move between shards and the ranges are badly skewed. I'd keep an exact set for the top players and a score histogram for approximate rank below that.

> **New words**
> - **Scatter-gather:** sending a query to every shard and combining the responses.
> - **Histogram:** counts of values falling into each of a series of ranges.

### Check yourself

**1. A leaderboard is sharded by player id over 20 shards and serves 30,000 rank queries a second. How many queries does each shard receive?**
30,000. Every rank query goes to every shard.

**2. What is the main operational problem with sharding by score range?**
Scores are very unevenly distributed, so ranges are skewed and need rebalancing, and players have to be moved between shards as their scores change.

## 6
### What is 18,402,117 for?

Here is the screen for a casual player, rendered with all the engineering of the previous steps:

```
┌──────────────────────────────┐
│  Your rank: 18,402,117       │
└──────────────────────────────┘
```

Look at it as that player. **What do you feel?** What will you do differently? You win a good match and refresh:

```
┌──────────────────────────────┐
│  Your rank: 18,371,880       │
└──────────────────────────────┘
```

You passed thirty thousand people and **you cannot tell that anything happened.** Now this:

```
┌──────────────────────────────┐
│  You're in the top 37% 🎯    │
│  120 points to reach top 35% │
└──────────────────────────────┘
```

**That is a better product.** It means something, and it gives you a reason to play another game. **It is also about a thousand times cheaper to compute.**

This step is short on technology and long on a particular interview skill: **noticing that a requirement can be changed.**

### Split by who is looking

The right answer depends on where the player stands.

| Player | What they care about | What to show | How it is computed |
|---|---|---|---|
| **Top 1,000** | **Every single place.** They are competing with named people | Exact rank and neighbours | **Sorted set** |
| Top 100,000 | Roughly where they are | Exact, or rounded | Sorted set |
| **Everyone else**, the 99% | **How am I doing, and am I improving?** | **A percentile and a next goal** | **Histogram** |

### Computing a percentile

A histogram with a bucket per 100 points, over scores up to 100,000, is **1,000 counters. About 8 KB.** Maintaining it is two increments per score change:

```python
def on_score_change(old, new):
    hist[old // 100] -= 1
    hist[new // 100] += 1
```

And reading it:

```python
def percentile(score):
    b = score // 100
    above = sum(hist[b + 1:])
    above += hist[b] * (100 - score % 100) / 100
    return 100 * above / total_players
```

Work one through, with a tiny board of 1,000 players:

```
bucket        players
  0 –  99       400
100 – 199       300
200 – 299       200
300 – 399       100

your score: 250

above bucket 2:        100 players
within bucket 2:       200 × 50/100  =  100 players   (assume even spread)
                       ───
estimated ahead:       200  →  you are in the top 20%
```

### How wrong can it be?

The only assumption was that players are spread evenly **inside one bucket.** So the error is at most the share of players in that one bucket. With a thousand buckets, **that is typically a fraction of a percent.** *"Top 37%"* when the truth is 36.8% is not an error that anyone can experience.

And the histogram can be **recomputed once a minute and cached in every application server**, so reading a percentile involves no network call at all.

### The next goal

The second line on the good screen, *120 points to reach top 35%*, comes from the same counters: walk up the buckets until the cumulative count crosses 35%. **It costs nothing and it is probably the most valuable thing on the screen.**

Other framings that are cheap and work well:

- **Leagues.** Put players in groups of 50 of similar skill, each with its own tiny board. *"You're 7th in your league. Top 10 are promoted."* Fifty rows. **This is what Duolingo does**, and it turns a ten-million-row problem into a fifty-row one
- **Among friends.** Two hundred scores, sorted on demand
- **Personal best.** No ranking at all

### Why this belongs in an interview

The callout says that proposing this shows product judgement, and it is worth understanding why it scores so well.

A mid-level answer takes "show every player their exact global rank, live" as fixed and builds heroic infrastructure for it. **A senior answer asks what the number is for**, discovers that the expensive part serves nobody and proposes something cheaper that users will like more.

How to say it without sounding as though you are avoiding the problem, in three moves:

1. **Show that you can do the hard version**: *"Exact rank for everyone is possible with a sharded sorted set, at this cost."*
2. **Offer the alternative, with its trade-off**: *"For players outside the top 100k, I don't think exact rank has value. A percentile is within a fraction of a percent and needs 8 KB."*
3. **Hand the decision back**: *"Is exact rank for everyone a hard requirement?"*

If they say yes, it is, then you build it. **You have lost nothing and shown the judgement.**

### Where not to propose it

The same judgement in reverse. **If there is a cash prize for finishing in the top 10,000, the boundary must be exact**, and *"approximately eligible for ₹5,000"* is not a sentence. Approximation belongs where an error is invisible and has no consequences.

### Reading the diagram

The same boxes as the previous step. Draw a line across the leaderboard at rank 100,000. **Above it, write the name of the box that answers. Below it, write the other.**

### What an interviewer will push on

*"Do we really need exact rank for all 500 million players?"* Probably not. Exact rank matters to the top players, so I'd keep a sorted set for them. For everyone else, a percentile from a score histogram is accurate to a fraction of a percent, costs kilobytes and is a more motivating thing to show. The exception would be anything tied to prizes.

> **New words**
> - **Percentile:** a player's position expressed as the share of all players above or below them.

### Check yourself

**1. A board has 2,000 players. 300 are in buckets above yours, and your bucket holds 200 players with you exactly in its middle. Roughly what "top X%" are you?**
About 400 ahead out of 2,000, so roughly the top 20%.

**2. When should a percentile not replace an exact rank?**
When something depends on the exact position, such as a prize cut-off or a promotion rule.

## 7
### The box in the middle is memory

At 9:14 on a Saturday evening, **the Redis primary dies.** And the leaderboard lives in RAM.

### First line of defence: a replica

The routine case. A replica has been receiving every write and is promoted within seconds. **Players see the board pause briefly and continue.** Turn on Redis's append-only file as well, so that a restart reloads from disk.

That handles a dead machine. It does not handle:

- **A bug** that wrote garbage to the board, **which was faithfully replicated**
- An operator who ran `FLUSHALL` on the wrong terminal, **also replicated**
- A failover that lost the last second of writes, since replication is asynchronous

For those, the answer comes from a decision made back in step 4.

### It is only a view

**The sorted set was never the truth.** Every finished match is a row in `match_results`, in a durable database. **The board is something computed from those rows. So compute it again.**

```python
def rebuild(week):
    tmp = f"lb:global:{week}:rebuild"
    redis.delete(tmp)

    rows = db.execute("""
        SELECT winner_id, sum(points) AS total
        FROM   match_results
        WHERE  finished_at >= %(start)s
        AND    finished_at <  %(end)s
        GROUP  BY winner_id
    """, bounds_of(week))

    for batch in chunked(rows, 10_000):
        redis.zadd(tmp, {r.winner_id: r.total for r in batch})

    redis.rename(tmp, f"lb:global:{week}")   # atomic swap
```

Three things about it:

- **It builds under a temporary name.** While it runs, players keep seeing the old board, or a "refreshing" notice. They never see a half-built one with 300 players on it
- **`RENAME` is atomic.** One instant it is the old board and the next it is the new one
- **It is safe to run again** if it fails halfway, because it sets totals and does not increment

### What about matches that finish during the rebuild?

The question a careful interviewer asks. The query takes two minutes, and **20,000 wins a second are still arriving.** If they are applied to the old key, the rename throws them away.

The standard answer uses the event log. **Note the log position before starting, build from data up to that point and replay the events after it before swapping.**

```
events   ────────●───────────────────●──────────▶
                 │                   │
            1. note offset 88,210    3. replay 88,210 → now
                 │                   │     into the temp board
                 └── 2. build from ──┘
                     the database    4. RENAME
```

### How long does it take?

Worth estimating, because it is your recovery time:

```
rows for this week          ~1 billion match results
grouped scan                a few minutes, on a replica
loading 10M members         ~1 minute, pipelined
                            ─────────────
                            roughly 5 minutes
```

To make it faster, **keep a running total per player and week in the database**, updated in the same transaction as the match result. The rebuild then reads 10 million rows and no aggregation is needed.

### Check before you need it

A rebuild path that has never been run probably does not work. And it gives you something else for free: **run it weekly into a scratch key and compare with the live board.**

```
reconciliation, lb:global:2026-W51

players compared     9,880,412
scores that differ           3     ◀── investigate
missing from live            0
```

Three differences out of ten million means three events were lost or applied twice. **You want to learn that from a report, and not from a player.**

### When there is money on it

Now the callout, and it changes the tone. The season ends on Sunday, and **the top ten players win ₹1,00,000 each.**

It would be very unwise to read `ZREVRANGE 0 9` at midnight and send the money. **A live board is allowed to be slightly wrong. A payout is not.** So the end of a season is a separate, slower process:

1. **Close the season.** A cut-off time, by the server's clock. Results after it belong to the next one
2. **Wait for stragglers**, until every match that finished before the cut-off has been recorded
3. **Recompute the final standings from `match_results`**, in the database. Not from Redis
4. **Reconcile** that against the live board, and explain any difference
5. **Run the fraud checks on the winners.** Look at every match the top fifty played. Collusion shows up here
6. **A human approves the list.** Then it is published as *final*
7. **Pay, with an idempotency key per winner and season**, so that a retried job cannot pay ₹1,00,000 twice

And decide **in advance, in the published rules**, what happens with ties at tenth place and when a winner is disqualified. These are much easier to settle before anybody knows who is affected.

### The whole answer, in one minute

> "Only the game server reports results. They're recorded in a database under a unique match id and applied through an outbox to Redis sorted sets, one per board and period, which give top N, rank and neighbours in logarithmic time. Ten million players is about a gigabyte, so I wouldn't shard early. At much larger scale I'd keep an exact set for the top and a histogram percentile for everyone else. The sorted sets are a derived view that can be rebuilt from match results, and anything with prizes is recomputed, reconciled and reviewed before payout."

### Reading the diagram

The complete system. **Cross out the sorted set** and draw the arrows needed to get it back: where does the data come from, and in what order? **Then cross out match results instead, and notice that there is no such drawing.** That asymmetry tells you where the backups go.

### What an interviewer will push on

*"Redis loses all its data. Now what?"* The sorted sets are derived from match results in the database, so I rebuild into a temporary key, replay events that arrived meanwhile and swap it in atomically. I'd exercise that regularly as a reconciliation job. For prize payouts, final standings are recomputed from the database and reviewed, never read off the live board.

> **New words**
> - **Derived view:** data that is computed from another, authoritative dataset and can be rebuilt from it.
> - **Atomic swap:** replacing one version of data with another in a single indivisible operation.

### Check yourself

**1. Why is a Redis replica not sufficient protection for the leaderboard?**
A bad write or an accidental deletion is replicated too. Recovery from those needs the ability to rebuild from the durable match results.

**2. Why rebuild into a temporary key?**
So that readers never see a partially built board. The finished board replaces the old one in one atomic rename.

**3. At the end of a season with cash prizes, from which store are the winners determined?**
From the match results in the database, recomputed after the cut-off, reconciled and checked for fraud before approval.
