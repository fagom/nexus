### What this is about
A chat model takes a list of messages and returns one. It remembers nothing, so a conversation is you resending the history, and trimming it has a trap.

### What you need to know
- `SystemMessage`, `HumanMessage` and the model's `AIMessage`; `.type` is `"system"`, `"human"`, `"ai"`.
- `model.invoke(list)` returns a message; `.content` is the text.
- A **tool** result must follow the AI message that asked for it, or the API rejects the request.
- The model here is scripted.

### What you'll do
Run the first cells for a call and a stream. Then do both tasks.

## Task 1
Write `Chat(model, system)` with `ask(text)`. Send the system message and the **whole history** each time, save both your message and the reply, and return the reply text.

## Task 2
Write `trim(history, keep)`, history being `(role, text)` pairs.

Keep every `"system"` message and the last `keep` others. If the kept part starts with `"tool"` messages, whose AI message was cut off, drop those too.
