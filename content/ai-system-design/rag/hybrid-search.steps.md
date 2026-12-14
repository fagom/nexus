## 1
A user searching “ERR_4012” needs that exact string; one asking “why was I logged out” needs a page titled “session expiry”. Real traffic has both. A system using only one of them fails a predictable share of queries.

## 2
Embeddings treat rare identifiers as noise, and word matching cannot know that “invoice” and “bill” mean the same. Using both covers the gaps. Evaluate each method alone first to see what it contributes.

## 3
With k = 60, ranks 1 and 3 give 1/61 + 1/63. A passage good in both lists beats one that is excellent in only one. The constant stops one top rank from dominating the total.

## 4
It reads the question and passage jointly, so it notices “not” and which entity is meant. Too slow for millions, fine for fifty. Measure whether it improves your results before paying the latency.

## 5
Five good passages usually beat twenty. If none scores well, say so instead of passing weak text to the model. Put the strongest passage where the model attends best, first or last. Include each passage's source so the answer can cite it.
