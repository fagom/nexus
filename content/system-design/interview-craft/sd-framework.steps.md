## 1
Ask who the users are, which two or three features matter and what numbers to assume. Write them where both can see. Fifty-five minutes spent designing the wrong feature cannot be recovered.

## 2
Compute a figure only if it changes a choice: writes a second decides sharding, stored bytes decides the storage type, egress decides a CDN. Then say the conclusion in one sentence and move on.

## 3
Sketch calls such as `POST /posts` and `GET /feed?cursor=`, then tables with their keys. Listing “find posts by user, newest first” tells you the partition key and index before any boxes are drawn.

## 4
Start with the simplest thing that works: client, service, store, queue where needed. Narrate one request through it. A design you can walk through beats a crowded diagram of components you cannot justify.

## 5
Choose a hot key, a failover or an ordering problem and reason about it in detail with numbers. Saying “the risk here is fan-out for large accounts, let me go deep” shows you know where difficulty lives.

## 6
Two minutes at the end: what you chose and why, the weakest point, how you would monitor it and what changes at ten times the load. Volunteering a flaw is stronger than being caught with it.
