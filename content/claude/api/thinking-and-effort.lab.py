# %% [lab] 40 | Thinking parameters
# %%
reply = {"stop_reason": "end_turn", "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": "42"}]}
print(reply["content"][0]["type"])
# %% [task] Write the parameters
# Write `thinking_config(model, thinking=True, effort=None, display=None, budget_tokens=None, max_tokens=None)` returning the request fragment, using these rules.
# For `claude-opus-5-5` and `claude-fable-5-2`: `thinking=False` raises `ValueError`; a `budget_tokens` raises `ValueError`; the fragment is
# `{"thinking": {"type": "adaptive"}}` with `"display"` added to the thinking dict when given (`summarized` or `omitted`, else `ValueError`), and `{"output_config": {"effort": effort}}`
# added when an effort is given (`low`, `medium`, `high`, `xhigh`, `max`, else `ValueError`). For `claude-haiku-4-5`: any `effort` or `display` raises `ValueError`; `thinking=False` gives `{}`;
# otherwise `budget_tokens` must be an integer of at least 1024 and below `max_tokens`, giving `{"thinking": {"type": "enabled", "budget_tokens": budget_tokens}}`. Any other model raises `ValueError`.
# %% [starter]
def thinking_config(model, thinking=True, effort=None, display=None, budget_tokens=None, max_tokens=None):
    return {}
# %% [hint]
# Branch on the model first, then validate each argument in turn.
# %% [solution]
EFFORTS = ("low", "medium", "high", "xhigh", "max")

def thinking_config(model, thinking=True, effort=None, display=None, budget_tokens=None, max_tokens=None):
    if model in ("claude-opus-5-5", "claude-fable-5-2"):
        if not thinking:
            raise ValueError("thinking cannot be disabled on this model")
        if budget_tokens is not None:
            raise ValueError("budget_tokens is removed")
        t = {"type": "adaptive"}
        if display is not None:
            if display not in ("summarized", "omitted"):
                raise ValueError("bad display")
            t["display"] = display
        out = {"thinking": t}
        if effort is not None:
            if effort not in EFFORTS:
                raise ValueError("bad effort")
            out["output_config"] = {"effort": effort}
        return out
    if model == "claude-haiku-4-5":
        if effort is not None or display is not None:
            raise ValueError("not supported on this model")
        if not thinking:
            return {}
        if (not isinstance(budget_tokens, int) or isinstance(budget_tokens, bool) or budget_tokens < 1024
                or max_tokens is None or budget_tokens >= max_tokens):
            raise ValueError("budget_tokens must be at least 1024 and below max_tokens")
        return {"thinking": {"type": "enabled", "budget_tokens": budget_tokens}}
    raise ValueError(f"unknown model {model}")
# %% [check]
assert thinking_config("claude-opus-5-5") == {"thinking": {"type": "adaptive"}}
assert thinking_config("claude-opus-5-5", effort="high", display="summarized") == {"thinking": {"type": "adaptive", "display": "summarized"}, "output_config": {"effort": "high"}}
assert thinking_config("claude-fable-5-2", effort="max")["output_config"] == {"effort": "max"}
assert thinking_config("claude-haiku-4-5", budget_tokens=2000, max_tokens=4000) == {"thinking": {"type": "enabled", "budget_tokens": 2000}}
assert thinking_config("claude-haiku-4-5", thinking=False) == {}
bad = [dict(model="claude-opus-5-5", thinking=False), dict(model="claude-opus-5-5", budget_tokens=2000), dict(model="claude-opus-5-5", effort="ultra"),
       dict(model="claude-opus-5-5", display="all"), dict(model="claude-haiku-4-5", effort="low", budget_tokens=2000, max_tokens=4000),
       dict(model="claude-haiku-4-5", budget_tokens=500, max_tokens=4000), dict(model="claude-haiku-4-5", budget_tokens=4000, max_tokens=4000),
       dict(model="claude-haiku-4-5"), dict(model="gpt-x")]
for kw in bad:
    try:
        thinking_config(**kw)
        raise AssertionError(f"expected ValueError for {kw}")
    except ValueError:
        pass
# %% [task] Split a response
# Write `split_blocks(content)` returning a dict with `thinking` (the `thinking` string of each thinking block, in order, empty strings included), `text` (the joined text blocks)
# and `tools` (the `name` of each `tool_use` block, in order).
# %% [starter]
def split_blocks(content):
    return {"thinking": [], "text": "", "tools": []}
# %% [hint]
# One pass over the blocks, branching on `type`.
# %% [solution]
def split_blocks(content):
    out = {"thinking": [], "text": "", "tools": []}
    for b in content:
        t = b.get("type")
        if t == "thinking":
            out["thinking"].append(b.get("thinking", ""))
        elif t == "text":
            out["text"] += b["text"]
        elif t == "tool_use":
            out["tools"].append(b["name"])
    return out
# %% [check]
assert split_blocks(reply["content"]) == {"thinking": [""], "text": "42", "tools": []}
mixed = [{"type": "thinking", "thinking": "Compare options."}, {"type": "text", "text": "I will look it up. "},
         {"type": "tool_use", "id": "a", "name": "search", "input": {}}, {"type": "tool_use", "id": "b", "name": "fetch", "input": {}}]
assert split_blocks(mixed) == {"thinking": ["Compare options."], "text": "I will look it up. ", "tools": ["search", "fetch"]}
assert split_blocks([]) == {"thinking": [], "text": "", "tools": []}
