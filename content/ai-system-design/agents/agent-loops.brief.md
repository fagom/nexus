### What this is about
An **agent** is a loop: the model chooses a tool, your code runs it, the result goes back, until the model answers in text. You write the loop, see frameworks do the same, then detect an agent that is going nowhere.

### What you need to know
- `model.bind_tools(TOOLS)` tells the model what exists; `bound.invoke(messages)` returns a reply.
- `reply.tool_calls` is a list of `{"name", "args", "id"}`.
- Each call needs a `ToolMessage(result, tool_call_id=call["id"])` appended **after** the reply.
- A step limit stops runaway loops and runaway bills.
- The model here follows a script, so results repeat exactly.

### What you'll do
Run the first cells for two tools. Do task 1, run the two framework cells and compare, then do task 2.

## Task 1
Write `run_agent(model, question, max_steps=6)`.
1. Start with `[HumanMessage(question)]`.
2. Call the model and append its reply.
3. No `tool_calls`: return `reply.content`.
4. Otherwise run **every** requested tool (`tool.invoke(call["args"])`), append a `ToolMessage` for each, and go to step 2.

A tool name that does not exist produces an error message for the model. After `max_steps` model calls, return `"step limit reached"`.

## Task 2
Write `stop_reason(steps, max_steps, max_cost)`, where each step is `(action, argument, observation, cost)`. Check in this order:
- `"budget"`: total cost is at least `max_cost`
- `"steps"`: there are at least `max_steps` steps
- `"stuck"`: the same action, argument and observation occurred three times
- otherwise `None`

The argument may be a dictionary, so compare `repr(argument)`.
