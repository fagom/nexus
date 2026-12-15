### What this is about
A GPU generates tokens for many requests at once. How you group them decides how much hardware you pay for. You simulate the old way and the modern way and compare.

### What you need to know
- One **step** produces one token for every request in the batch; `slots` is the batch size.
- **Static batching**: take a group, wait for the longest to finish, then take the next group.
- **Continuous batching**: the moment a request finishes, another takes its slot.
- A very long prompt is processed in **chunks** so it does not block everyone behind it.

### What you'll do
Run the first cell: 40 requests whose lengths are mostly short with a few long ones. Then do both tasks.

## Task 1
`lengths` lists the output length of each request, in arrival order.

Write `static(lengths, slots)`: groups of `slots` in order, each costing as many steps as its longest member.

Write `continuous(lengths, slots)`: fill free slots before every step, then each running request loses one token.

**Return** the total number of steps from both. **Example:** `[5, 1, 1, 1]` with 2 slots takes 6 static, 5 continuous.

## Task 2
Write `schedule(prompts, chunk)`, where `prompts` are prompt sizes in tokens. Work in rounds: in each round every unfinished prompt gets up to `chunk` tokens.

**Return** the round, starting at 1, in which each prompt finishes. Raise `ValueError` if `chunk < 1`.

**Example:** `[10000, 100, 512, 513]` with chunk 512 gives `[20, 1, 1, 2]`.
