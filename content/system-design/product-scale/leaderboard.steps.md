## 1
Ten million players, frequent score changes and three queries. Reading the top and one's own rank must be fast; a few seconds of delay is fine. Also ask whether boards are global, per region or among friends.

## 2
`SELECT COUNT(*) WHERE score > mine` for someone in the middle scans half the table, and thousands ask at once. An index helps order rows but the count still visits each one above.

## 3
A Redis sorted set updates and finds rank in O(log n). Ten million entries fit in a few gigabytes on one node. Ties need a rule, such as who reached the score first.

## 4
Clients can lie, so the game server reports results. The unique match ID stops a retry adding the points twice. Record the match and the score change together so neither can be lost.

## 5
Splitting by player ID balances load but needs every shard to compute a rank. Do not shard until one node truly cannot cope. A common sorted set fits far more players than people expect.

## 6
For most players “top 12%” is enough and can be computed from score buckets, far cheaper than an exact position. Show it as approximate, so nobody disputes the exact figure.

## 7
The database holds results; the sorted set is derived. Replaying recreates it, and also builds new boards such as weekly ones. Test this rebuild and time it, since it is your recovery plan.
