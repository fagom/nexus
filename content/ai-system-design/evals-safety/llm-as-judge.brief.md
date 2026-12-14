### What this is about
Some outputs can't be checked by code, so another model judges them. Judges have habits: preferring the first answer, or the longer one. You reduce one bias and measure whether the judge agrees with people.

### What you need to know
- **Position bias**: a judge favours whichever answer it sees first. Asking in both orders exposes it.
- The judge replies `A` or `B`.
- **Cohen's kappa** measures agreement beyond chance: `(observed - expected) / (1 - expected)`, where `expected` is, summed over labels, the share the human gave it × the share the model gave it.

### What you'll do
Run the first cell: a simulated judge that likes long answers. Then do both tasks.

## Task 1
Write `judge_pair(judge, q, x, y)`. Invoke with the prompt `Q: ...\\nA: ...\\nB: ...` twice, once with `x` as A and once with `y` as A. Return `"x"` or `"y"` only if both times the same answer wins, else `"tie"`.

Write `kappa(human, model)` for two label lists of equal length (1.0 if `expected` is 1).

**Check expects** a judge that always says "A" to give a tie, and always saying yes to score 0.

## Task 2
Write `compare(judge, a, b)`, where `judge(first, second)` returns `"first"`, `"second"` or something else.

Ask in both orders. **Return** `"a"` or `"b"` only if both verdicts name the same answer; otherwise `"tie"`.
