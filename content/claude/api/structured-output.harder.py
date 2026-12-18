# %% [task] Harder: Retry with feedback
# Write `retry_until_valid(call, schema, attempts=3)`. `call(feedback)` returns a response; `feedback` is `None` on the first call and afterwards a string
# `"Fix these problems: <errors>"` (use `", ".join` for a list, or the reason text). Return `(value, calls)` on success. A `refusal` is never retried: raise `RuntimeError("refusal")`.
# If every attempt fails, raise `ValueError` with the last problem as its message.
# %% [starter]
def retry_until_valid(call, schema, attempts=3):
    return ({}, 0)
# %% [hint]
# Loop `attempts` times; remember the last failure so the final error can quote it.
# %% [solution]
def retry_until_valid(call, schema, attempts=3):
    feedback, last = None, ""
    for n in range(1, attempts + 1):
        ok, value = parse_output(call(feedback), schema)
        if ok:
            return (value, n)
        if value == "refusal":
            raise RuntimeError("refusal")
        last = ", ".join(value) if isinstance(value, list) else value
        feedback = f"Fix these problems: {last}"
    raise ValueError(last)
# %% [check]
def reply(text, reason="end_turn"):
    return {"stop_reason": reason, "content": [{"type": "text", "text": text}]}
def scripted(replies):
    log = []
    def call(feedback):
        log.append(feedback)
        return replies[min(len(log), len(replies)) - 1]
    call.log = log
    return call
c = scripted([reply("oops"), reply('{"verdict": "x", "score": 1}'), reply('{"verdict": "pass", "score": 5}')])
assert retry_until_valid(c, schema) == ({"verdict": "pass", "score": 5}, 3)
assert c.log == [None, "Fix these problems: not json", "Fix these problems: enum: verdict"], c.log
assert retry_until_valid(scripted([reply('{"verdict": "pass", "score": 1}')]), schema) == ({"verdict": "pass", "score": 1}, 1)
try:
    retry_until_valid(scripted([{"stop_reason": "refusal", "content": []}]), schema)
    raise AssertionError("expected RuntimeError")
except RuntimeError:
    pass
try:
    retry_until_valid(scripted([reply("no")]), schema, attempts=2)
    raise AssertionError("expected ValueError")
except ValueError as e:
    assert str(e) == "not json"
