### What this is about
In production you keep personal data out of logs and notice quickly when something goes wrong, without waking people for a single odd event.

### What you need to know
- **Redaction** replaces sensitive text before it is stored or sent: `re.sub(pattern, replacement, text)`.
- An **alert** should fire on a **rate** over a recent **window**, not on one event.
- Require a minimum number of samples before trusting a rate.

### What you'll do
Run the first cell for three log lines. Then do both tasks.

## Task 1
Write `redact(text)`: emails become `[email]`; phone numbers (10 or more digits, possibly with single spaces and a leading `+`) become `[phone]`. Short codes such as order `A-1001` stay.

Write `alert(flags, window=20, limit=0.2)`: True when more than `limit` of the last `window` flags are True. Never before `window` flags exist.

## Task 2
Write `alert(events, window, minimum, threshold)`, events being `(time in seconds, blocked)`.

Keep events less than `window` seconds older than the newest one. **Return** True if there are at least `minimum` of them and the blocked share is above `threshold`. No events means False.
