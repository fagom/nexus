### What this is about
"Why is my chatbot slow?" has two answers: the wait before the first word, and the speed of the words after. You calculate both, then report them the way an on-call engineer would. The hardware speeds are invented.

### What you need to know
- **Prefill** reads the whole prompt at once; the first token appears when it ends.
- **Decode** then produces one token at a time.
- **TTFT** is time to first token; **TPOT** is time per output token after that.
- **p95** is the value that 95% of measurements do not exceed. **Nearest rank**: sort, take position `ceil(0.95 × n)` (counting from 1).

### What you'll do
Run the first cell: it sets the prefill and decode speeds and shows a timeline. Then do both tasks.

## Task 1
Write `metrics(prompt, output)`, given token counts.

**Return** `{"ttft": ..., "tpot": ..., "total": ...}` in seconds. `ttft` is the prefill time. `total` is `ttft` plus `tpot` for every output token **after the first**.

**Example:** 10,000 prompt tokens and 101 output tokens give 2.0, 0.02 and 4.0.

## Task 2
Write `latency_report(requests)`, where each request is `(sent_time, [time of each token])`.

**Return** `(p95_first, p95_per_token)`:
- `p95_first`: over requests, first token time minus sent time.
- `p95_per_token`: over all gaps between consecutive tokens, pooled from every request.

Requests with no tokens count in neither. A measure with no data is `None`.
