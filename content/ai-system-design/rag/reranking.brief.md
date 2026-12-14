### What this is about
Fast retrieval is rough. A common design fetches many candidates cheaply, then has a slower, smarter **reranker** judge each against the question and keeps the best few.

### What you need to know
- **Retrieve wide, rerank narrow**: the reranker can only promote what retrieval found.
- A model's reply is text: converting with `float` can fail.
- The reranker is often the slowest step, so decide what happens when it times out.
- `list(dict.fromkeys(items))` removes duplicates and keeps order.

### What you'll do
Run the first cell to see what plain retrieval returns for a question about Python's new REPL. Then do both tasks.

## Task 1
Write `rerank(judge, query, candidates, top=2)`. For each passage call `judge.invoke(...)` once; its `.content` is a score from 0 to 10. The prompt must **end with** `Passage: <the passage>`, as the simulated judge reads it from there.

**Return** the `top` passages by score. A reply that is not a number counts as 0.

## Task 2
A new version with `scorer(text) -> number`. Write `rerank(candidates, scorer, k)`.
- Remove duplicate texts first and score each only once.
- Return the `k` highest scoring.
- If `scorer` raises `TimeoutError` at any point, return the first `k` of the deduplicated list in its original order.
