### What this is about
While eight users watch text stream, someone sends a 10,000-token prompt. Read it in one go and all eight freeze. **Chunked prefill** slices it. You model the iterations, then handle priorities without starving anyone.

### What you need to know
- One **iteration** of the model handles a limited number of tokens.
- Each streaming (decoding) request costs 1 token per iteration.
- A shorter iteration means a shorter pause between words.
- **Starvation**: low-priority work that never runs. A maximum wait prevents it.

### What you'll do
Run the first cell, then do both tasks.

## Task 1
Write `schedule(decoders, prompt, budget, chunk)` returning a list with the cost of each iteration until the prompt is read.
- `chunk=False`: one iteration costing `decoders + prompt`.
- `chunk=True`: each iteration costs the decoders plus as much of the remaining prompt as fits in `budget`.

**Check expects** 20 iterations of at most 512 for the sample.

## Task 2
Write `pick(waiting, now, max_wait)`, entries being `(id, priority, arrived)`; a lower number is more important.

**Return** ids in service order: first those that have waited **longer than** `max_wait`, oldest first; then the rest by priority, then arrival.
