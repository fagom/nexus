## 1
`@tool def get_order(order_id: str) -> str:` with a docstring such as “Look up one order by ID” gives the model a name, a description and a schema. The model chooses tools from these words, so vague descriptions cause wrong calls. Keep the set small and distinct.

## 2
The model does not run anything. It returns a request: `get_order` with `{"order_id": "812"}` and a call ID. It may request several at once, or invent an argument. Your code decides whether to run it, after validating the input and checking this user's permission.

## 3
Append the AI message, then one `ToolMessage` per call ID with the result, and call the model again. A missing reply for any call makes the request invalid. Return errors as text so the model can correct itself, and cap the number of rounds.
