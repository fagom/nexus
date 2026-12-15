### What this is about
An agent's context fills with tool output, and a full window is slow, costly and confusing. Move bulky results out, summarise old turns, and never lose the rules.

### What you need to know
- **Offloading** saves large output to a file and leaves a pointer the agent can follow.
- **Compaction** replaces older messages with a summary.
- Instructions and constraints must survive both.
- Don't modify the caller's data: build a new list.

### What you'll do
Run the first cell: a history dominated by one huge log. Then do both tasks.

## Task 1
Write `compact(history, files, max_words=50)`. Messages are `{"role", "text"}`. Each **tool** message longer than `max_words` is replaced by `"[saved to tool_<i>.txt]"` (`i` is its position), with the full text stored in `files`. Return a new list.

## Task 2
Write `compact(messages, limit, summarise)`, messages being `(kind, text)`; `limit` is total characters.
- If everything fits, return it unchanged.
- Keep every `"rule"` and as many of the **newest** others as fit.
- Put `("summary", summarise(dropped))` where the first dropped message was; its text counts too.
- Raise `ValueError` if it cannot fit.
