### What this is about
Some actions need a person's yes. A graph can **pause**, wait hours, and continue. You pause only when it matters, then make sure an approval cannot be misused.

### What you need to know
- `interrupt(value)` pauses; when resumed with `Command(resume=x)`, it returns `x`.
- The node runs again from its start, so do nothing irreversible before `interrupt`.
- A checkpointer is required.
- An approval is for one action, once, for a short time.

### What you'll do
Run the first cells to see a pause and resume. Then do both tasks.

## Task 1
Write the node `pay(s)`:
- amount up to 100: `{"status": "sent"}`, no question
- otherwise interrupt: `True` sends, `False` gives `"cancelled"`, a number sends **that** amount (update `amount`)

## Task 2
Write the class `Approvals`:
- `request(action)` stores a copy and returns an id.
- `decide(id, approver, approve, now)` records the decision.
- `execute(id, action, now, run)` calls `run(action)` and returns True only if approved less than 60 seconds ago, the action matches and it has not run before.
