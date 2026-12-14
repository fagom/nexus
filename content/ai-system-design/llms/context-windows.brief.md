### What this is about
A model can only read a limited amount per call. A long chat must be cut to fit, without losing the instructions or the question just asked.

### What you need to know
- A conversation is a list of `(role, text)` pairs; the first is the **system** message with the instructions.
- Here `count(text)` counts words, standing in for tokens.
- Recent messages usually matter more than old ones.
- Keep history **contiguous**: skipping one old message but keeping an even older one confuses the model.

### What you'll do
Run the first cell to see a sample conversation and its sizes, then do both tasks.

## Task 1
Write `trim(history, budget)`.
- Always keep the first (system) message and the last message.
- Then add earlier messages from **newest to oldest** while the total word count stays within `budget`; stop at the first that does not fit.
- Return them in the original order.
- If the two required messages alone exceed the budget, raise `ValueError`.

## Task 2
The same idea with plain strings. Write `fit(system, history, question, limit, count)`, where `history` is a list of strings and `count(text)` gives a size.

**Return** `[system, ...newest history that fits..., question]`. Stop at the first message (going backwards) that does not fit, even if an older, shorter one would. Raise `ValueError` if system plus question do not fit.
