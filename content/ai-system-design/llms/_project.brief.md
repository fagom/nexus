### What this is about
Behind every chat product is a small core that decides what to send to the model on each turn, keeps the request within budget and records what it cost. You build that core and make it cope with a broken stream.

### What you need to know
- The model remembers nothing: you resend the system message and past turns every time.
- A **token budget** (counted in words here, with `count`) limits each request.
- `model.invoke(list of (role, text))` returns a message with `.content` and `.usage_metadata` (`input_tokens`, `output_tokens`).
- **Streaming** delivers a reply in pieces, and the connection can drop part way.

### What you'll do
Run the first cell. It gives you `count` and a simulated model. Task 2 uses your `build` from task 1.

## Task 1
Write `build(system, history, user, budget)`. `history` is a list of `(role, text)` turns.

**Return** a list of `(role, text)`: `("system", system)`, then as many of the **newest** history turns as fit (in their original order), then `("user", user)`. The system and new message count towards `budget` too. Stop at the first older turn that does not fit.

## Task 2
Write the class `Session(model, system, budget=200)`.
- `send(text)` builds the request with `build`, calls the model and returns the reply text.
- Afterwards it remembers both the user turn and the assistant's reply.
- It adds the reply's `input_tokens` and `output_tokens` into `self.tokens`.

**Check expects** no request over budget, even after several turns, and history to be included.

## Task 3
Write `collect(chunks)`. `chunks` yields strings and then `None` to mark a proper end; it may instead raise `ConnectionError`.

**Return** `(text, complete)`: the joined strings, and `True` only if the `None` marker arrived. Ignore anything after the marker.
