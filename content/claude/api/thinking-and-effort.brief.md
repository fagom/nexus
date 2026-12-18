### What this is about
Adaptive thinking and the effort setting control how much the model reasons. You write request parameters that respect each model's rules, split a response into its blocks, and choose an effort level from measured results.

### What you need to know
- `thinking: {"type": "adaptive"}` and `output_config: {"effort": ...}` with levels `low`, `medium`, `high`, `xhigh`, `max`.
- The newest models reject `{"type": "disabled"}` and `budget_tokens` with a 400; Haiku 4.5 uses `enabled` with `budget_tokens` (at least 1024, below `max_tokens`) and has no effort.
- `display` can be `summarized` or `omitted`; omitted blocks have an empty `thinking` string; thinking is billed as output either way.
- Thinking blocks go back unchanged in the history.

### What you'll do
Run the cell to see a reply. Then do the tasks: build the parameters, split a response, and choose an effort level from measurements.

## Task 1
Write `thinking_config(model, thinking=True, effort=None, display=None, budget_tokens=None, max_tokens=None)`.

## Task 2
Write `split_blocks(content)` returning the thinking strings, the joined text and the tool names.

## Task 3
Write `choose_effort(results, bar)` returning the cheapest level that meets the bar, or `None`.
