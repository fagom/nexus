# %% [task] Harder: Continue a truncated reply
# Write `complete(call, messages, max_continues=3)`. `call(messages)` returns a response dict. Collect the text. While `stop_reason` is `max_tokens` and
# fewer than `max_continues` continuations were made, append `{"role": "assistant", "content": <that response's content>}` and
# `{"role": "user", "content": "Continue."}` to a COPY of `messages` and call again. Return `(text, calls)` with the joined text and the number of calls.
# If it is still truncated after the continuations, raise `RuntimeError`.
# %% [starter]
def complete(call, messages, max_continues=3):
    return ("", 0)
# %% [hint]
# Copy the list first so the caller's list is not changed. Use `handle` for the text of each response.
# %% [solution]
def complete(call, messages, max_continues=3):
    msgs, text, calls = list(messages), "", 0
    while True:
        resp = call(msgs)
        calls += 1
        action, part = handle(resp)
        text += part
        if action != "truncated":
            return (text, calls)
        if calls > max_continues:
            raise RuntimeError("still truncated")
        msgs += [{"role": "assistant", "content": resp["content"]}, {"role": "user", "content": "Continue."}]
# %% [check]
def script(parts):
    seen = []
    def call(msgs):
        seen.append(len(msgs))
        i = len(seen) - 1
        reason = "max_tokens" if i < len(parts) - 1 else "end_turn"
        return {"stop_reason": reason, "content": [{"type": "text", "text": parts[i]}]}
    call.seen = seen
    return call
start = [{"role": "user", "content": "Write it."}]
c = script(["One ", "two ", "three."])
assert complete(c, start) == ("One two three.", 3)
assert c.seen == [1, 3, 5], c.seen
assert len(start) == 1, "do not change the caller's list"
assert complete(script(["Short."]), start) == ("Short.", 1)
try:
    complete(script(["a", "b", "c", "d", "e"]), start, max_continues=2)
    raise AssertionError("expected RuntimeError")
except RuntimeError:
    pass
