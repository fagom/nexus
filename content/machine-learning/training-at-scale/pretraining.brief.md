### What this is about
Pretraining teaches a model one thing: predict the next token. You build the smallest version, which looks only at the previous word, score it, and then clean a training corpus of near-copies.

### What you need to know
- A **bigram** model estimates `p(word | previous word)` from counts.
- **Smoothing** adds `k` to every count so unseen pairs are not impossible: `(pair count + k) / (previous-word count + k × vocabulary size)`.
- **Jaccard similarity** of two sets is shared items divided by all items.
- A word **n-gram** is `n` consecutive words.

### What you'll do
Run the first cell for a tiny training and test text, then do both tasks.

## Task 1
Write `bigram(tokens, k=0.1)`, which counts pairs and **returns a function** `p(prev, word)`. The vocabulary is the set of words in `tokens`.

Write `perplexity(p, tokens)`: `exp` of the average of `-log p(previous, current)` along the tokens. Lower means less surprised.

**Check expects** probabilities after a word to add to 1, and natural word order to score better than reversed.

## Task 2
Duplicated documents waste training and leak into tests. Write `near_duplicates(docs, threshold=0.8, n=3)`.

- Lower-case each document and take its set of word `n`-grams.
- Go through the documents in order. **Keep** one only if its similarity to every already kept document is below `threshold`.
- Drop documents shorter than `n` words.

**Return** the positions (indexes) of the kept documents.
