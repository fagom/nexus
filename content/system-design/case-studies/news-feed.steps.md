## 1
With 200 million daily users reading ten times a day and posting once every few days, reads outnumber writes by about a hundred to one. That ratio justifies doing work at write time.

## 2
Following 500 accounts means 500 lookups and a merge for every page load, repeated millions of times. It is simple and always fresh, and works only at small scale.

## 3
A post by someone with 300 followers means 300 small appends, done by background workers from a queue. Each feed keeps only the newest few hundred IDs, in memory.

## 4
Writing 50 million feed entries takes minutes and wastes space on people who never open the app. It also delays everyone else's posts waiting in the same queue. Instead, merge that account's recent posts into each follower's feed when they read it.

## 5
A user follows perhaps a few very large accounts, so reading their latest posts at view time is cheap. The threshold, say 100,000 followers, is a tunable setting.

## 6
The ranker considers affinity, recency and engagement over a few hundred candidates. A cursor marks the last item seen, so new posts at the top do not repeat or skip entries.

## 7
Feeds store IDs; the text and permissions are fetched when shown. An edit or deletion then takes effect everywhere at once, at the cost of a lookup that caches well.

## 8
A plain time-ordered list from the followed accounts is a perfectly usable fallback. Decide it in advance and switch automatically when the ranker exceeds its time budget. Users notice a slightly worse order far less than an empty screen or a spinner.
