### What this is about
Programs need data, not prose. You template a prompt, ask for a fixed shape, and still defend against replies that don't match it.

### What you need to know
- `ChatPromptTemplate` fills `{placeholders}`; `prompt | model` chains them.
- `model.with_structured_output(Ticket)` returns a validated `Ticket` object.
- `chain.batch([inputs, ...])` runs many.
- Without that, a reply may be wrapped in a code fence, or be nonsense.

### What you'll do
Run the first cells for the prompt and `Ticket`. Then do both tasks.

## Task 1
Write `triage(model, tickets)`: run `prompt | model.with_structured_output(Ticket)` over all tickets with `batch`, filling `product="Nexus"`.

**Return** `(ticket text, category)` for those with priority 1.

## Task 2
Write `parse(reply)` for raw text containing JSON `{"category": "billing" or "bug", "urgent": true/false}`, possibly inside a code fence.

**Return** a dict with just those two keys. If there is no valid JSON, the category is something else or `urgent` is not a boolean, return `{"category": "unknown", "urgent": False}`.
