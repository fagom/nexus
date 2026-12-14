### What this is about
One way to get better answers from a model is to ask it several times and take the majority. It costs more calls. You measure the gain, then stop early when the result is already decided.

### What you need to know
- This idea is called **self-consistency**: sample many answers, keep the commonest.
- The `solver` here is simulated: right (42) 60% of the time, with wrong answers spread over several values. Right answers agree; wrong ones scatter.
- `Counter(values).most_common(1)[0][0]` gives the commonest value.

### What you'll do
Run the first cell to see ten noisy answers. Then measure voting, look at the plot, and do the early stop.

## Task 1
Write `answer(rng, n)`: call `solver(rng)` `n` times and return the most common result.

Write `accuracy(n, trials=2000, seed=1)`: with `random.Random(seed)`, repeat `answer(rng, n)` `trials` times and return the share equal to 42.

**Check expects** about 0.6 for one sample, clearly more for 5, more again for 15.

## Task 2
Write `vote(sample, n)`: call `sample()` at most `n` times and return `(answer, calls_made)`.

**Stop as soon as** the leader has more votes than the runner-up could reach with all remaining calls.

A sample of `None` (an unreadable reply) uses up a call but gives no vote. If there are no votes at all, return `(None, n)`.

**Example:** answers 7, 7, 7 out of 5 calls: stop after 3, since nothing can overtake 7.
