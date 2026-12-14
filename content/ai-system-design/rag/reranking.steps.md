## 1
Vector and keyword search compare precomputed representations, which is fast and approximate. The right passage is often in the hundred but not in the top five. Reranking can only reorder what retrieval returned, so check recall first.

## 2
A bi-encoder turns each text into a vector alone; a cross-encoder attends across both texts at once, so it cannot be precomputed.

## 3
A threshold matters when there is no answer: an empty result lets the model say so, instead of improvising from the least bad passages. Set the threshold from labelled examples, since scores differ between models.

## 4
At 2 ms a pair, 50 candidates take 100 ms if scored one at a time. Batched on a GPU it is far less. Set a time limit and fall back to the original order if it is exceeded.
