# %% [lab] 40 | Tools in code
# %%
tool = {"name": "get_weather", "description": "Get current weather for a city. Call this when the user asks about conditions.",
        "input_schema": {"type": "object", "properties": {"location": {"type": "string"}, "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}}, "required": ["location"]}}
print(tool["name"])
# %% [task] Check a tool definition
# Write `validate_tool(tool)` returning a list of problem strings (empty when fine). Problems: `name` missing or not matching `^[A-Za-z0-9_-]{1,64}$`
# (report `"name"`); `description` missing or blank (report `"description"`); `input_schema` not a dict, or its `type` is not `"object"`, or it has no `properties` dict
# (report `"input_schema"`); a name in `required` that is not in `properties` (report `"required: <name>"`). Report each problem once, in this order.
# %% [starter]
def validate_tool(tool):
    return []
# %% [hint]
# `re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name)`; build the list step by step.
# %% [solution]
import re

def validate_tool(tool):
    problems = []
    name = tool.get("name")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name):
        problems.append("name")
    desc = tool.get("description")
    if not isinstance(desc, str) or not desc.strip():
        problems.append("description")
    schema = tool.get("input_schema")
    props = schema.get("properties") if isinstance(schema, dict) else None
    if not isinstance(schema, dict) or schema.get("type") != "object" or not isinstance(props, dict):
        problems.append("input_schema")
    else:
        for r in schema.get("required", []):
            if r not in props:
                problems.append(f"required: {r}")
    return problems
# %% [check]
assert validate_tool(tool) == []
assert validate_tool({**tool, "name": "get weather!"}) == ["name"]
assert validate_tool({**tool, "name": "x" * 65}) == ["name"]
assert validate_tool({"input_schema": tool["input_schema"]}) == ["name", "description"]
assert validate_tool({**tool, "description": "  "}) == ["description"]
assert validate_tool({**tool, "input_schema": {"type": "string"}}) == ["input_schema"]
bad = {**tool, "input_schema": {"type": "object", "properties": {"a": {}}, "required": ["a", "b"]}}
assert validate_tool(bad) == ["required: b"], validate_tool(bad)
# %% [task] Answer the tool calls
# Write `results_message(response, registry)`. `registry` maps tool names to Python functions called as `fn(**input)`. For every `tool_use` block, in order, make a
# `tool_result` block `{"type": "tool_result", "tool_use_id": <id>, "content": <text>}`. The text is the result itself when it is a string, otherwise `json.dumps(result)`.
# An unknown tool gives content `"unknown tool: <name>"` and an exception gives `"error: <message>"`; both add `"is_error": True`. Return one message
# `{"role": "user", "content": [<all results>]}`, or `None` when the response has no `tool_use` block.
# %% [starter]
def results_message(response, registry):
    return None
# %% [hint]
# Loop over the blocks once; wrap the call in try/except Exception.
# %% [solution]
import json

def results_message(response, registry):
    out = []
    for b in response["content"]:
        if b.get("type") != "tool_use":
            continue
        block = {"type": "tool_result", "tool_use_id": b["id"]}
        fn = registry.get(b["name"])
        if fn is None:
            block.update(content=f"unknown tool: {b['name']}", is_error=True)
        else:
            try:
                res = fn(**b["input"])
                block["content"] = res if isinstance(res, str) else json.dumps(res)
            except Exception as e:
                block.update(content=f"error: {e}", is_error=True)
        out.append(block)
    return {"role": "user", "content": out} if out else None
# %% [check]
def weather(location, unit="celsius"):
    if location == "Atlantis":
        raise ValueError("no such city")
    return {"location": location, "temp": 21, "unit": unit}
reg = {"get_weather": weather, "echo": lambda text: text}
resp = {"content": [{"type": "text", "text": "Let me check."},
                    {"type": "tool_use", "id": "t1", "name": "get_weather", "input": {"location": "Paris"}},
                    {"type": "tool_use", "id": "t2", "name": "echo", "input": {"text": "hi"}},
                    {"type": "tool_use", "id": "t3", "name": "get_weather", "input": {"location": "Atlantis"}},
                    {"type": "tool_use", "id": "t4", "name": "delete_all", "input": {}}]}
msg = results_message(resp, reg)
assert msg["role"] == "user" and [b["tool_use_id"] for b in msg["content"]] == ["t1", "t2", "t3", "t4"], msg
assert json.loads(msg["content"][0]["content"]) == {"location": "Paris", "temp": 21, "unit": "celsius"}
assert msg["content"][1] == {"type": "tool_result", "tool_use_id": "t2", "content": "hi"}
assert msg["content"][2]["is_error"] is True and msg["content"][2]["content"] == "error: no such city"
assert msg["content"][3] == {"type": "tool_result", "tool_use_id": "t4", "content": "unknown tool: delete_all", "is_error": True}
assert "is_error" not in msg["content"][0]
assert results_message({"content": [{"type": "text", "text": "No tools."}]}, reg) is None
