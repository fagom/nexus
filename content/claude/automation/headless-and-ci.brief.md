### What this is about
`claude -p` runs Claude Code with nobody to answer prompts. You build the command line safely, decide from the exit code and JSON whether a run really worked, and read the stream of events a long run produces.

### What you need to know
- The flags go in as a list of arguments, never spliced into a shell string.
- `--allowedTools` joins tools with commas; `--max-budget-usd` caps spending; `--json-schema` needs the `json` output format.
- A zero exit code is not enough: the JSON can carry `is_error` true even when `subtype` is `success`.
- With a schema, the answer is in `structured_output`; otherwise it is in `result`.
- `stream-json` emits one JSON object per line: `stream_event` with text deltas, `system` events such as `api_retry`, and a final `result`.

### What you'll do
Run the cell to see a result. Then do the tasks: build the command, judge a run, and summarise a stream.

## Task 1
Write `claude_command(...)` returning the argument list in the order described in the lab.

## Task 2
Write `judge_run(exit_code, stdout)` returning `("ok", payload)` or `("failed", reason)`.

## Task 3
Write `summarize_stream(lines)` returning the joined text, the retry count, the final result and the number of permission denials.
