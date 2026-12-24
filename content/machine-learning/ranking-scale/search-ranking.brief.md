### What this is about
Search quality is about **order**: the best result first. You write the standard measure, NDCG, and train a ranker from the idea that one result should score above another.

### What you need to know
- **DCG** adds each result's gain `2^label - 1`, discounted by `log2(position + 1)`, position from 1.
- **NDCG** divides by the DCG of the perfect order: 1.0 is ideal.
- **Pairwise** learning: for each pair with different labels, push the better one's score up. With `d` the feature difference, step by `lr × mean(d / (1 + exp(d @ w)))`.

### What you'll do
Run the first cell: 200 queries, 8 results each, with 3 features and labels 0 to 2. Then do both tasks.

## Task 1
Write `ndcg(scores, labels, k=5)` (1.0 if all labels are 0).

Write `fit(queries, labels, lr=0.1, epochs=30)` returning 3 weights.

**Check expects** mean NDCG above 0.95, and text match weighted above freshness above noise.

## Task 2
Write `ndcg(relevance, k)` for plain lists: `relevance` is already in ranked order. **Return** `None` if nothing is relevant or the list is empty.
