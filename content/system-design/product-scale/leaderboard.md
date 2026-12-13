## Questions to ask first

How many players and updates, is exact rank needed for everyone, how often do seasons reset and how much can clients be trusted?

## Requirements

"Design a game leaderboard": top players, my rank, players around me. Small, and excellent for probing data structures and sharding.

**Functional:** update a score; top N; a player's rank; neighbours; daily, weekly and all-time boards; friends board.

**Non-functional:** updates visible in seconds; reads in milliseconds; tens of millions of players; scores are trustworthy.

## Numbers

50M players, 10k score updates/s, 100k reads/s. A sorted set entry costs on the order of 100 bytes, so 50M players is about 5 GB: **one board fits in memory on one node**. Say that first; sharding is for throughput or growth, not automatically.

## Why not SQL alone

`SELECT COUNT(*) FROM scores WHERE score > ?` walks the index over everyone above you. For a mid-table player that is 25M entries per request.

A **sorted set** (skip list plus hash map, as in Redis) gives O(log n) update and rank, and range reads for the top or neighbours.

## API and data model

```
POST /scores        {match_id, player, delta}
GET  /boards/{id}/top?n=100
GET  /boards/{id}/players/{p}/neighbours?k=5
matches(match_id PK, result)          — source of truth
zset board:{game}:{period}  member=player  score=packed(score, time)
```

Keys per period make "reset weekly" a new key; old ones expire or are archived.

## Deep dive 1: ties and ordering

Equal scores need a rule, usually earliest wins. Pack it into one number: `score × 2^k + (MAX_TIME − time)`, watching floating-point precision (doubles are exact only up to 2^53). Or keep the tiebreak in the member name.

## Deep dive 2: sharding

- **By player:** writes spread; top N asks every shard for its top N and merges. Rank needs a count from every shard.
- **By score range:** rank is "players in higher ranges plus rank within mine"; players move between shards as scores change, and ranges skew.

For exact rank at huge scale, keep counts per score bucket in a tree; rank is the sum of higher buckets plus position inside one bucket.

## Deep dive 3: approximation

Nobody needs to know they are exactly 18,402,117th. Show exact ranks for the top few thousand and a **percentile** for everyone else, computed from a histogram refreshed each minute. This removes almost all the hard work. Offering this shows product judgement.

## Deep dive 4: integrity

Never accept a score from the client. The game server reports results, keyed by match id so retries don't double count. Flag impossible jumps, delay prize boards until verification, and keep the history to recompute after a cheat is banned.

## Friends board

A few hundred friends: fetch their scores by id and sort in the application. Don't build a board per user.

## A score update, end to end

1. The game server posts the match result.
2. It is written to the database (unique match id) and published.
3. A consumer applies the increment to each affected board.
4. Reads hit the sorted sets; the top 100 is cached for a second.

If the in-memory store is lost, rebuild from the database or replay the stream.

## Failure modes, rollout and cost

| Failure | Effect | Response |
|---|---|---|
| Cache node lost | board missing | replica; rebuild |
| Duplicate event | inflated score | idempotency by match id |
| Season rollover spike | heavy writes | pre-create keys |
| Lagging consumer | stale ranks | alert, scale |

Change scoring rules only at a season boundary. Cost is small; the risk is correctness when money or prizes are involved, so reconcile boards against the database.

## Going deeper: rank at very large scale

For exact rank over a billion players, maintain counts of players per score bucket in a Fenwick tree: updating a score decrements one bucket and increments another, and "how many are above me" is a logarithmic prefix sum. Add the position within your own bucket from a small sorted set. Memory is proportional to the number of buckets, not players, for the counting part.

Sharding by score range can then follow bucket boundaries, with boundaries moved as the distribution shifts; players crossing a boundary are moved with an add to the new shard before removal from the old, and readers tolerate a brief duplicate.

## Seasons and history

At season end, freeze the board, snapshot it to storage, grant rewards from the snapshot by an idempotent job and start the next key. Running rewards from a live board invites disputes.

## Availability

Replicate the in-memory store and accept a few seconds of staleness on failover, since the stream can reapply recent results. State the recovery procedure and roughly how long a rebuild of 50M entries takes (minutes), because that is the real question behind "what if the cache dies?".

## Debugging a rank that looks wrong

A player insists they should be higher. Check the chain: was the score event received, was it rejected by validation, was the leaderboard updated (the best-score rule may have kept an earlier, higher value), which season or board are they looking at, and is the view cached? Keep the event log of score submissions with their outcome, so that any rank can be explained and the whole board rebuilt. The sorted structure in memory is an index over that log, not the record.

## Rebuilding and resizing

Losing the in-memory store must not lose results. Persist events first, replicate the sorted sets, and know how long a rebuild from the log takes for your largest board; if it is hours, keep periodic snapshots and replay only what came after. Changing the number of shards moves members between them, so plan it for the season boundary when boards are empty anyway, or dual-write to the new layout and switch reads after verifying.

## The season boundary

Resets are where bugs live. At midnight a late score for the old season arrives, clients still show the old board, and rewards must be computed from a frozen result. Put the season id in the key, assign events to a season by the time the game finished with a short grace period, freeze the old board, compute rewards from the frozen copy idempotently, and only then announce them. Time zones must be defined once, not per client.

## Cheating

Client-submitted scores cannot be trusted. Validate on the server: the score is possible given the duration and level, inputs or a replay can be checked for high ranks, and submissions are signed and rate limited. Hold suspicious top entries for review before they appear publicly, since removing a cheater after everyone has seen them hurts more. Keep the ability to remove a player and recompute ranks.

## Arguing the alternatives

A relational table with an index answers top-N easily and struggles with "what is my rank" at tens of millions, because counting rows above a score is linear. A sorted set gives logarithmic rank at the price of memory and a second system. Approximate rank from score histograms is cheap and unbounded in size, and fine when "top 8%" is what the player needs. Offer exact ranks to the top few thousand and estimates below, and say why nobody notices.

## Harder follow-ups, answered

**Show a player the ten people around them out of 100 million.** With a sorted set, look up the rank then read the range around it, both logarithmic plus the size returned. If the board is sharded by score range, find the player's shard, add the counts of all higher shards for the rank, and fetch neighbours, crossing into the next shard at a boundary. If sharded by user id, every shard must be asked how many scores are higher, which is why range sharding suits this query.

**Scores must update rankings within a second during a tournament.** Write path: validate, append to the log, update the in-memory set synchronously for the tournament board, and push changes to viewers of the top ranks. Everything else (friends boards, history, analytics) consumes the log afterwards. Batch updates for viewers so that a busy board sends a few messages a second, not one per score.

**One game becomes a hundred times more popular than the rest.** Give it its own shards and capacity, split its board by score range, and keep the others shared. Watch that score clustering does not put most players in one range; choose boundaries from the distribution and move them between seasons.

**What if the in-memory store fails mid-season?** Fail over to a replica; anything not yet replicated is replayed from the log, which is why the log is written first. Show ranks as temporarily approximate instead of showing an error.

**How would you support boards per country and per friend group?** Country boards are additional sets updated by the same event. Friend boards are computed at read time from each friend's score, because precomputing for every user multiplies writes by the number of friends.

## The two-minute answer

"Validated score events go to a log and a sorted set per board and season, sharded by score range when large, with approximate ranks for the long tail, frozen boards for rewards and anti-cheat review for the top."

## Follow-up questions

**All-time board with 1B players?** Shard by score range or serve percentiles.

**Real-time push of rank changes?** Push only to players currently viewing, and throttle.

**Multi-region?** Regional boards in region; a global board merged asynchronously.
