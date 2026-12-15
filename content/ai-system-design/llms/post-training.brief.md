### What this is about
After pretraining, models are tuned on human **preferences**: given two answers, which is better? You learn a scoring model from such pairs, then clean contradictory preference data.

### What you need to know
- Each answer is described by numbers (here: helpful, verbose, polite). A weight vector `w` scores it.
- **Bradley-Terry** model: the chance A is preferred is `sigmoid((A - B) @ w)`.
- Gradient descent: `w -= lr * D.T @ (p - prefer_a) / len(D)`, where `D = A - B`.

### What you'll do
Run the first cell. It makes 500 pairs using hidden weights that your model must rediscover. Then do both tasks.

## Task 1
Write `fit(A, B, prefer_a, lr=0.5, steps=300)`. Start `w` at zeros and improve it with the update above. `prefer_a` is 1 where A was chosen.

**Return** `w`. **Check expects** over 90% of pairs predicted correctly, a positive weight on "helpful" and a negative one on "verbose".

## Task 2
Write `clean(pairs)`, where each pair is `(prompt, winner, loser)`.

- Drop pairs whose winner and loser are the same answer.
- If, for one prompt, two answers were ranked **both ways** (A over B and B over A), drop all of those pairs: the data contradicts itself.
- Keep only one copy of exact duplicates, in the order first seen.
