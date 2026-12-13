# %% [lab] 35 | The protocol in miniature
# MCP is JSON-RPC: a client lists a server's tools and calls them. This lab builds that exchange by hand
# (a teaching model, not the full specification).
# %%
import json

TOOLS = {"add": {"description": "Add two numbers",
                 "inputSchema": {"type": "object", "properties": {"a": {"type": "number"}, "b": {"type": "number"}},
                                 "required": ["a", "b"]},
                 "fn": lambda a, b: a + b}}
json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
# %% [task] Serve the requests
# Write `handle(line)` taking and returning a JSON string. Support `tools/list` (name, description,
# inputSchema) and `tools/call` (`params.name`, `params.arguments`; result
# `{"content": [{"type": "text", "text": ...}], "isError": bool}`). An unknown method is error `-32601`.
# A missing argument or unknown tool is `isError: true`.
# %% [starter]
def handle(line):
    return "{}"
# %% [solution]
def handle(line):
    req = json.loads(line)
    out = {"jsonrpc": "2.0", "id": req["id"]}
    if req["method"] == "tools/list":
        out["result"] = {"tools": [{"name": n, "description": t["description"], "inputSchema": t["inputSchema"]}
                                   for n, t in TOOLS.items()]}
    elif req["method"] == "tools/call":
        try:
            p = req["params"]
            text, failed = str(TOOLS[p["name"]]["fn"](**p["arguments"])), False
        except (KeyError, TypeError) as e:
            text, failed = f"bad call: {e}", True
        out["result"] = {"content": [{"type": "text", "text": text}], "isError": failed}
    else:
        out["error"] = {"code": -32601, "message": "Method not found"}
    return json.dumps(out)
# %% [check]
ask = lambda **r: json.loads(handle(json.dumps({"jsonrpc": "2.0", **r})))
t = ask(id=1, method="tools/list")
assert t["id"] == 1 and t["result"]["tools"][0]["name"] == "add" and "fn" not in t["result"]["tools"][0]
r = ask(id=2, method="tools/call", params={"name": "add", "arguments": {"a": 2, "b": 3}})
assert r["result"] == {"content": [{"type": "text", "text": "5"}], "isError": False}, r
assert ask(id=3, method="tools/call", params={"name": "add", "arguments": {"a": 2}})["result"]["isError"]
assert ask(id=4, method="resources/destroy")["error"]["code"] == -32601
