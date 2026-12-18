## The parameters

`thinking: {"type": "adaptive"}` and `output_config: {"effort": "low" | "medium" | "high" | "xhigh" | "max"}`. Effort lives inside `output_config`, not at the top level. On the newest models thinking is always on; omit the `thinking` parameter or send `adaptive`, because `{"type": "disabled"}` and `{"type": "enabled", "budget_tokens": N}` return a 400 there. Haiku 4.5 still uses `enabled` with `budget_tokens` (minimum 1024, below `max_tokens`) and has no effort setting.

## Display

`display: "summarized"` returns a readable summary of the reasoning; `"omitted"` (the default on current models) returns thinking blocks with empty text. Thinking happens and is billed the same either way. If you stream reasoning to users, ask for a summary or you will see a long silence.

## Replaying

Pass thinking blocks back unchanged when you continue a conversation, especially around tool calls. Do not edit or drop them from the history you send.

## Defaults

The default effort is not the same on every model (`high` on many, `medium` on some), so set it explicitly when it matters.
