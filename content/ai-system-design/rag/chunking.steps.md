## 1
The retriever returns chunks, not documents. If the answer is split across two, or buried in one with five unrelated topics, it may never be found.

## 2
A plain text dump of a two column PDF interleaves sentences, and a table loses which number belongs to which header. Check parsed output by eye. Headings are worth keeping because they say what the following text is about.

## 3
Start around 200 to 500 tokens with a small overlap. Cutting every 500 characters splits sentences and separates a rule from its exception. Keep a heading with the paragraph it introduces.

## 4
“Refunds > Enterprise > Time limits” placed with the text tells both the search and the model what “30 days” refers to. This costs a few tokens per chunk and often improves retrieval noticeably.

## 5
Try several sizes on real questions and measure whether the right passage is retrieved. There is no universal best size. Re-chunking means re-embedding everything, so test on a sample first.
