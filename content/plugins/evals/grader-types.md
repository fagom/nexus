## Grader files

`graders/<name>.md` has front matter with a `type` (and optional `weight`) and a body holding the rubric or pattern.

| type | checks |
|---|---|
| `regex` | a pattern against the last message by default, with `flags` and `match` such as `not_contains` or `count:N` |
| `tool_used` | a tool was called, with optional `input_match`, `min`, `max` |
| `tool_order` | the first `before` call precedes the first `after` call |
| `file_exists` | a file matching a glob was created during the run |
| `llm` | a judge model votes on a rubric |
| `baseline` | compare with a stored reference |

## Judges

The `llm` grader takes the majority of three judge votes. Calibrate any judge against human labels first.
