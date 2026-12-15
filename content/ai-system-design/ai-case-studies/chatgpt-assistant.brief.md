### What this is about
The service behind a chat assistant keeps each conversation, sends easy turns to a cheap model and hard ones to an expensive one, and limits how much each user can spend. The models are simulated.

### What you need to know
- The model is stateless: send the **whole chat** every turn.
- **Model routing** trades cost against quality with a simple rule.
- A **token bucket** holds up to `capacity`, refills at `per_second`, and a request takes from it.

### What you'll do
Run the first cell to see two models and a streamed reply. Then do both tasks.

## Task 1
Write `turn(db, chat_id, text, small, large)`.
1. Append `("user", text)` to `db[chat_id]` (creating it if needed).
2. Use `large` if the text has more than 20 words or contains `"code"`, else `small`.
3. Invoke it with the chat, append `("assistant", reply)`.

**Return** `(reply_text, "small" or "large")`.

## Task 2
Write the class `TokenLimit(capacity, per_second)` with `allow(user, tokens, now)`, `now` in seconds.
- Each user has their own bucket, full at the start.
- Refill by elapsed time × `per_second`, never above `capacity`.
- Allow and subtract only if enough is left; a refusal costs nothing.
