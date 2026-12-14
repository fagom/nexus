## 1
A feed item needs the author, the likes and whether you liked it: many small lookups, served mostly from cache. Running these as SQL joins on every view would overwhelm the database, so the store is built around cached lists.

## 2
“Latest 50 comments” reads the head of one list, and “how many likes” reads the stored count without counting rows.

## 3
A miss goes to the leader tier, not straight to the database, which protects it from many tiers refilling at once. Each follower tier holds its own copy, trading memory for read capacity and closeness to the web servers.

## 4
Serialising writes per shard keeps the list and count consistent and gives one place to coalesce refills. Concurrent writes to one list are ordered here, so the cached copy never misses one of them.

## 5
You see your own comment at once. A friend served by another tier may see it a second later. This gives read-your-own-writes where people notice it, without making every tier consistent at once.

## 6
A like from a distant region waits for one long round trip, while the far more frequent reads do not. If the primary region fails, another is promoted, accepting that the last few writes may lag.

## 7
To ask whether you follow a star, search your own short list rather than their enormous one.

## 8
A repair job finds edges written in one direction only, since the two directions can live on different shards. The substitute must still refresh the follower tiers, or they keep serving old lists.
