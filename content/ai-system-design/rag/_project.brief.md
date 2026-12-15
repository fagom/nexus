### What this is about
A complete question-answering service over four small policy files, the kind asked for in interviews: split and index, retrieve, answer with **citations**, and refuse when the documents don't say.

### What you need to know
- `emb.embed_documents(list)` and `emb.embed_query(text)` return vectors; their dot product is the similarity.
- **Hybrid retrieval** adds keyword overlap to vector similarity.
- A citation such as `[1]` points at a numbered passage in the prompt, so users can check the answer.
- Models sometimes cite passages that do not exist: verify.

### What you'll do
Run the first cell for `FILES` and the embedder. Tasks 1 to 3 build on each other; task 4 stands alone.

## Task 1
Write `index(files)` returning one entry per **sentence**: `{"source": file name, "text": sentence, "vector": ...}`.

## Task 2
Write `retrieve(idx, query, k=2)`. Each entry's score is its vector similarity to the query **plus** the share of the query's words that appear in its text (compare lower-case words, ignoring punctuation). Return the best `k` entries.

## Task 3
Write `ask(model, idx, question)`.
1. Retrieve passages and number them `[1]`, `[2]` in a system message, followed by the question.
2. Read which numbers the reply cites, ignoring numbers with no passage.
3. **Return** `{"answer": reply, "sources": sorted file names of the cited passages}`.

With no valid citation, return `{"answer": "I don't know.", "sources": []}`.

## Task 4
Write `grounded(question_words, passages, answer)`, with `passages` as plain strings.

Return `answer` only if **all** of these hold: some passage shares at least two words with the question (ignoring case); the answer has at least one `[n]`; and every `[n]` points at a real passage. Otherwise return `"I don't know."`.
