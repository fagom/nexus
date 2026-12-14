## 1
A post should appear in results within a few seconds, which rules out rebuilding an index in batches. Writes and reads happen on the same structures.

## 2
The log buffers bursts during big events and lets an indexer be rebuilt. Documents are assigned to shards by ID. A post's text is tokenised once here, so queries never scan raw posts.

## 3
A segment in memory only appends, so readers need few locks. Once frozen it is compacted and never changes, which makes caching easy.

## 4
Each shard holds part of the documents, so all must be asked. The router combines their top results with a final ranking pass. Ask each for more than you need, so merging still yields enough after duplicates and filters.

## 5
Newest-first search stops as soon as it has enough results, often within recent segments. Old data can live on cheaper storage. Rare queries do reach old data and may be slower, which users accept.

## 6
Likes change constantly, so rewriting index entries is wasteful. Keep them in a separate fast store read while ranking. Ranking reads these values for only the few hundred candidates, which keeps it cheap.

## 7
During a major event millions search the same words. A one second cache turns them into one query a second. Hedging sends a second request to a replica when a shard is late, trimming the slowest responses.

## 8
A replica takes over immediately. A new copy is built by replaying the log from the last saved segment. Keep two or three copies in different zones so that queries continue during the rebuild.
