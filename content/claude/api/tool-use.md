## A tool definition

```text
{ "name": "get_weather",
  "description": "Get current weather for a city. Call this when the user asks about current conditions.",
  "input_schema": { "type": "object",
    "properties": { "location": {"type": "string"}, "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]} },
    "required": ["location"] } }
```

Use clear names, be prescriptive about **when** to call the tool, describe each property, use `enum` for fixed choices, and mark only truly required fields as required.

## The loop

Send `tools` with the request. When `stop_reason` is `tool_use`, find the `tool_use` blocks, run them, append the assistant content unchanged, then append one user message of `tool_result` blocks and call again until the model stops asking.

## tool_choice

`auto` (default), `any`, a named `tool`, or `none`. Some newest models reject forced `any` and `tool` with a 400, so steer through the prompt and `strict: true` instead.
