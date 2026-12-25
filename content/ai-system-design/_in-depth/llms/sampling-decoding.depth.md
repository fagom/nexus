## Decisions and trade-offs

- **Temperature:** low for extraction and tool calls, higher for variety.
- **Top-p or top-k** trims unlikely tokens.
- **Constrained decoding** guarantees a valid format and can force a poor value.

## How it fails

The same prompt gives different answers, breaking tests written for exact text; even zero temperature is not guaranteed identical across hardware and batching. Repetition loops. Output cut at the length limit and parsed as complete.

## In production

Fix parameters per use case and version them with the prompt. Check the stop reason. Validate structured output and retry a bounded number of times. Evaluate with several samples per case and report a pass rate rather than one result.
