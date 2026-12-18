## The request

`model` (a model id such as `claude-opus-5-5`; use the exact strings, with no date suffix), `max_tokens` (required, the cap on the reply), `messages` (a list of `{"role": "user" | "assistant", "content": ...}`) and optionally `system`, `tools`, `output_config` and more. The first message must be from the user.

## The response

`content` is a list of blocks: `text`, `tool_use`, `thinking`. `stop_reason` says why it ended and `usage` carries `input_tokens` and `output_tokens`, plus cache fields. Always check `stop_reason` before reading `content`.

## Stateless

Nothing is remembered between calls. To continue a conversation, send the earlier turns again, appending the assistant's content blocks unchanged.
