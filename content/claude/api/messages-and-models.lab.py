# %% [lab] 40 | A request and its reply
# %%
response = {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
            "content": [{"type": "text", "text": "Paris."}], "stop_reason": "end_turn",
            "usage": {"input_tokens": 12, "output_tokens": 4}}
print(response["stop_reason"])
# %% [task] Build a request
# Write `build_request(model, turns, max_tokens, system=None)`. `turns` is a list of `(role, text)` pairs. Return a dict with `model`,
# `max_tokens` and `messages` (each `{"role": role, "content": text}`), plus `system` only when it is given. Raise `ValueError` when
# `max_tokens` is not a positive integer, when `turns` is empty, when the first role is not `user`, or when any role is not `user` or `assistant`.
# %% [starter]
def build_request(model, turns, max_tokens, system=None):
    return {}
# %% [hint]
# Validate first, then build the dict. `isinstance(max_tokens, int)` is also true for booleans, so reject `bool` too.
# %% [solution]
def build_request(model, turns, max_tokens, system=None):
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or max_tokens <= 0:
        raise ValueError("max_tokens must be a positive integer")
    if not turns:
        raise ValueError("no messages")
    if turns[0][0] != "user":
        raise ValueError("first message must be from the user")
    if any(role not in ("user", "assistant") for role, _ in turns):
        raise ValueError("role must be user or assistant")
    req = {"model": model, "max_tokens": max_tokens,
           "messages": [{"role": r, "content": t} for r, t in turns]}
    if system is not None:
        req["system"] = system
    return req
# %% [check]
r = build_request("claude-opus-5-5", [("user", "Capital of France?")], 100)
assert r == {"model": "claude-opus-5-5", "max_tokens": 100, "messages": [{"role": "user", "content": "Capital of France?"}]}, r
assert build_request("m", [("user", "a"), ("assistant", "b"), ("user", "c")], 5, system="Be brief.")["system"] == "Be brief."
for bad in ([("assistant", "x")], [], [("user", "a"), ("system", "b")]):
    try:
        build_request("m", bad, 10)
        raise AssertionError(f"expected ValueError for {bad}")
    except ValueError:
        pass
for n in (0, -1, "10", True, 1.5):
    try:
        build_request("m", [("user", "a")], n)
        raise AssertionError(f"expected ValueError for max_tokens={n!r}")
    except ValueError:
        pass
# %% [task] React to the stop reason
# Write `handle(response)` returning `(action, text)`. `text` joins the `text` of every block of type `text`. The action comes from `stop_reason`:
# `end_turn` and `stop_sequence` give `"done"`; `tool_use` gives `"run_tools"`; `max_tokens` gives `"truncated"`; `refusal` gives `"refused"`;
# `pause_turn` gives `"resume"`. Any other value raises `ValueError`.
# %% [starter]
def handle(response):
    return ("done", "")
# %% [hint]
# A dict from stop reason to action, and a lookup that raises for unknown keys.
# %% [solution]
ACTIONS = {"end_turn": "done", "stop_sequence": "done", "tool_use": "run_tools",
           "max_tokens": "truncated", "refusal": "refused", "pause_turn": "resume"}

def handle(response):
    reason = response.get("stop_reason")
    if reason not in ACTIONS:
        raise ValueError(f"unknown stop_reason: {reason!r}")
    text = "".join(b["text"] for b in response["content"] if b.get("type") == "text")
    return (ACTIONS[reason], text)
# %% [check]
assert handle(response) == ("done", "Paris.")
mixed = {"stop_reason": "tool_use", "content": [{"type": "text", "text": "Checking. "}, {"type": "tool_use", "id": "t1", "name": "x", "input": {}}, {"type": "text", "text": "Done."}]}
assert handle(mixed) == ("run_tools", "Checking. Done.")
assert handle({"stop_reason": "max_tokens", "content": [{"type": "text", "text": "The answer is"}]}) == ("truncated", "The answer is")
assert handle({"stop_reason": "refusal", "content": []}) == ("refused", "")
assert handle({"stop_reason": "pause_turn", "content": []})[0] == "resume"
assert handle({"stop_reason": "stop_sequence", "content": []})[0] == "done"
try:
    handle({"stop_reason": "brand_new", "content": []})
    raise AssertionError("expected ValueError")
except ValueError:
    pass
