### What this is about
Trace tools such as Langfuse group work by conversation and let you search it. That needs a clear root span, and personal data and keys removed before anything leaves. The lab works without Langfuse running.

### What you need to know
- Spans started inside another become its **children**.
- `session.id` groups the turns of one conversation.
- Mask secrets **before** sending, and mask a copy.
- Data can be nested: recurse through dictionaries and lists.

### What you'll do
Run the first cell to see a trace with a session id. Then do both tasks.

## Task 1
Write `ask(model, question, session)`: open a span `"turn"`, set `session.id`, call the model **inside** it and return the answer text.

## Task 2
Write `mask(value)`: in every string, however deeply nested, replace email addresses with `[email]` and keys beginning `sk-` (followed by 8 or more characters) with `[key]`. Return a new structure; other values are unchanged.
