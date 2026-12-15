### What this is about
An internal assistant end to end: it retrieves only what the person may see, answers or refuses, leaves a trace you can read and keeps working when a model is down.

### What you need to know
- **LangGraph** builds a flow from **nodes** (functions that return state updates) and **edges**.
- `add_conditional_edges(node, function, targets)` chooses the next node.
- Every user is in the group `"all"`, plus their `user_groups`.
- A **trace** shows which steps ran, which is how you debug a wrong answer.

### What you'll do
Run the first cell for two documents, the state type and tracing. Do tasks 1 and 2, run the trace cell, then task 3.

## Task 1
Write `retrieve(state)` returning `{"passages": [...]}`: texts of documents whose group is `"all"` or one of the user's groups **and** that share a word of 4 or more letters with the question.

## Task 2
Write `build(model)` returning the compiled graph:
- `START` → `retrieve`
- with passages → `generate`: send them in a system message, then the question; set `answer`
- without → `refuse`: set `answer` to `"I don't have that."` without calling the model

## Task 3
Write `answer(question, models, cache)`, `models` being `(name, fn)` pairs.
- Cached: return `(text, "cache")`.
- Otherwise try each in order, skipping `ConnectionError`, `TimeoutError` and empty replies. Cache and return `(text, name)`.
- If none works: `("Please try again later.", "none")`, not cached.
