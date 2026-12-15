### What this is about
The smallest useful RAG: find passages, answer from them, name the sources, and say "I don't know" when nothing fits, without paying for a model call.

### What you need to know
- `store.similarity_search_with_score(question, k=2)` returns `(Document, score)` pairs, best first.
- `doc.metadata["source"]` and `doc.page_content`.
- A low best score means there is no evidence.
- Permissions filter documents **before** scoring.

### What you'll do
Run the first cell to build the store and search it. Then do both tasks.

## Task 1
Write `ask(model, question)`.
- Retrieve 2 documents. If the best score is below 0.15, return `("I don't know.", [])` without calling the model.
- Otherwise send a system message with each passage as `[source] text`, then the question.

**Return** `(answer, sources)`.

## Task 2
Write `search(docs, query, groups, k=2, floor=1)` without a vector store; `docs` are `(text, group)`.
Only docs whose group is in `groups`; score is the number of distinct query words in the text; drop scores under `floor`; **return** the top `k` texts, ties in original order.
