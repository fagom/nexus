### What this is about
Claude Code is a program that runs a model in a loop with tools. You write that loop yourself in plain Python, using the same block shapes as the Claude API, then handle failing tools and model the rule behind `claude --continue`.

### What you need to know
- A model reply is a list of blocks: `text` blocks, and `tool_use` blocks with an `id`, a `name` and an `input`.
- Tool results go back in ONE user message, one `tool_result` block per call, each carrying its `tool_use_id`.
- A reply with no `tool_use` block is the final answer.
- A failed tool call is returned as a `tool_result` with `is_error` set, so the model can recover.
- `claude --continue` resumes the most recent conversation in the current directory.

### What you'll do
Run the cell to see a scripted model ask for a tool. Then do the tasks: write the agent loop with a turn limit, turn failures into error results, and choose which session `--continue` resumes.

## Task 1
Write `run_agent(model, tools, prompt, max_turns=10)`. Keep a list of messages starting with the user prompt. Call `model(messages)`, append its reply as an assistant message, and if it has no `tool_use` blocks return `(text, messages)`. Otherwise run each call, append one user message of `tool_result` blocks, and repeat. Raise `RuntimeError("turn limit")` when `max_turns` replies pass without a final answer.

## Task 2
Write `run_tool(tools, call)`. Return a `tool_result` block for the call. If the tool works, `content` is its result as a string. If the tool name is unknown or the tool raises, return an error result with `is_error` set to True and a `content` that says what went wrong.

## Task 3
Write `continue_session(sessions, cwd)`. Return the `id` of the most recently updated session whose `cwd` equals the given directory, or `None` if there is none.
