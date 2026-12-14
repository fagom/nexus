### What this is about
A model can state something its source never said, in the same confident tone as the facts. Simple checks catch much of it: invented numbers and sentences with little to do with the source.

### What you need to know
- An answer is **grounded** when the source supports it.
- Numbers are easy to verify and costly to get wrong.
- Word overlap is a rough signal: it misses paraphrases, so treat it as a flag for review.
- Compare whole numbers, not substrings: "4" is inside "4.5".

### What you'll do
Run the first cell for a source and an answer containing two inventions. Then do both tasks.

## Task 1
Write `unsupported(answer, source)`. Split the answer into sentences and return those where either:
- some number does not appear in the source, or
- fewer than half of its words of 4 or more letters (lower-cased) appear in the source

## Task 2
Write `unsupported_numbers(answer, sources)`: the numbers in the answer found in none of the sources, in the order they appear.
- `1,200` and `1200` are the same.
- Decimals such as `4.5` are one number.
- Citation markers such as `[2]` are not numbers.
