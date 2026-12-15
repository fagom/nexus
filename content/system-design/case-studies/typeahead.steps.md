## 1
People type several characters a second, so results slower than about 100 ms arrive too late to matter. Ask about languages, personalisation and freshness. A common design answers from a precomputed tree of popular queries, rather than searching on each keystroke.

## 2
The node for `ca` already stores its ten best completions, so no subtree is searched at query time. Memory is spent to make reads a few steps.

## 3
Waiting 100 ms after the last keystroke removes many requests, and the one-letter and two-letter prefixes can be served from caches near users for minutes. Cancel the earlier request too, or a slow old answer can overwrite a newer one on screen.

## 4
Count queries over a period with recent ones weighted more, drop rare ones which may contain personal data, build a new trie and swap it in atomically.

## 5
A batch rebuilt daily misses today's event. Counting queries over the last few minutes and blending the fastest risers keeps suggestions current without rebuilding everything.

## 6
Prefixes starting with `s` carry far more traffic than `x`, so split ranges by measured load, for example `sa` to `sm` on one shard. Each shard then holds a tree small enough for memory, rebuilt from query logs on a schedule.

## 7
Matching with one typing error multiplies the candidates to examine. Do it only when exact matching returns fewer than a few results, within the same time budget. Spelling correction belongs mostly to the full search, where the user will wait a little longer.

## 8
Offensive or legally sensitive suggestions must vanish at once. A small list checked at response time does that, and the next build removes them from the data.
