# %% [lab] 35 | The loop, in plain Python
# %%
# A model reply is a list of blocks, like the Messages API: text blocks and tool_use blocks.
def scripted(replies):
    it = iter(replies)
    return lambda messages: next(it)

tools = {"read_file": lambda path: {"app.py": "print('hi')\n"}.get(path, "")}
model = scripted([
    [{"type": "tool_use", "id": "t1", "name": "read_file", "input": {"path": "app.py"}}],
    [{"type": "text", "text": "app.py prints a greeting."}],
])
print(model([])[0]["name"])
# %% [task] The agent loop
# Write `run_agent(model, tools, prompt, max_turns=10)`. Keep a list of messages that starts with the user prompt.
# Call `model(messages)`, which returns a list of blocks. Append it as an assistant message. If it has no `tool_use`
# blocks, return `(text, messages)` where `text` joins its text blocks. Otherwise run each call
# (`tools[name](**input)`), append ONE user message holding a `tool_result` block per call (with `tool_use_id` and
# the result as a string in `content`), and go round again. If `max_turns` replies pass without a final answer,
# raise `RuntimeError("turn limit")`.
# %% [starter]
def run_agent(model, tools, prompt, max_turns=10):
    pass
# %% [hint]
# Loop `for _ in range(max_turns)`. A final reply is one with no blocks whose type is "tool_use".
# %% [solution]
def run_agent(model, tools, prompt, max_turns=10):
    messages = [{"role": "user", "content": prompt}]
    for _ in range(max_turns):
        reply = model(messages)
        messages.append({"role": "assistant", "content": reply})
        calls = [b for b in reply if b["type"] == "tool_use"]
        if not calls:
            return "".join(b["text"] for b in reply if b["type"] == "text"), messages
        results = [{"type": "tool_result", "tool_use_id": c["id"], "content": str(tools[c["name"]](**c["input"]))} for c in calls]
        messages.append({"role": "user", "content": results})
    raise RuntimeError("turn limit")
# %% [check]
seen = []
tools = {"read_file": lambda path: seen.append(path) or "print('hi')"}
replies = iter([
    [{"type": "tool_use", "id": "t1", "name": "read_file", "input": {"path": "app.py"}}],
    [{"type": "text", "text": "It prints "}, {"type": "text", "text": "a greeting."}],
])
text, messages = run_agent(lambda m: next(replies), tools, "What does app.py do?")
assert text == "It prints a greeting.", text
assert seen == ["app.py"]
assert [m["role"] for m in messages] == ["user", "assistant", "user", "assistant"], [m["role"] for m in messages]
result = messages[2]["content"][0]
assert result["type"] == "tool_result" and result["tool_use_id"] == "t1" and result["content"] == "print('hi')", result
loop = lambda m: [{"type": "tool_use", "id": "x", "name": "read_file", "input": {"path": "a"}}]
try:
    run_agent(loop, tools, "go", max_turns=3)
    raise AssertionError("A model that never finishes must hit the turn limit")
except RuntimeError as e:
    assert str(e) == "turn limit"
# %% [task] Errors are results
# Write `run_tool(tools, call)`. `call` is a `tool_use` block. Return a `tool_result` block with the call's id.
# If the tool exists and works, `content` is its result as a string. If the tool name is unknown, or the tool raises,
# do NOT raise: return the block with `is_error` set to True and a `content` that says what went wrong (for an
# unknown tool include `unknown tool` and its name, for an exception include the exception's message).
# %% [starter]
def run_tool(tools, call):
    pass
# %% [hint]
# Wrap the call in try/except Exception. Look the name up with `tools.get(name)` first.
# %% [solution]
def run_tool(tools, call):
    block = {"type": "tool_result", "tool_use_id": call["id"]}
    fn = tools.get(call["name"])
    if fn is None:
        return {**block, "content": f"unknown tool {call['name']}", "is_error": True}
    try:
        return {**block, "content": str(fn(**call["input"]))}
    except Exception as e:
        return {**block, "content": f"{type(e).__name__}: {e}", "is_error": True}
# %% [check]
def boom(path):
    raise FileNotFoundError(f"no such file: {path}")
tools = {"read_file": lambda path: "ok:" + path, "boom": boom}
ok = run_tool(tools, {"id": "a", "name": "read_file", "input": {"path": "x"}})
assert ok == {"type": "tool_result", "tool_use_id": "a", "content": "ok:x"}, ok
bad = run_tool(tools, {"id": "b", "name": "delete_all", "input": {}})
assert bad["is_error"] is True and "unknown tool" in bad["content"] and "delete_all" in bad["content"], bad
exc = run_tool(tools, {"id": "c", "name": "boom", "input": {"path": "nope.txt"}})
assert exc["is_error"] is True and "no such file: nope.txt" in exc["content"] and exc["tool_use_id"] == "c", exc
