# %% [task] Harder: Read a stream
# Write `summarize_stream(lines)` for `--output-format stream-json`. Each non-empty line is a JSON object; skip lines that are not JSON.
# Return a dict: `text` (all `event.delta.text` values of objects with `type` `stream_event`, joined), `retries` (objects with `type` `system` and `subtype` `api_retry`),
# `result` (the `result` text of the object with `type` `result`, or `None`) and `denied` (the length of that result's `permission_denials` list, 0 when absent).
# %% [starter]
def summarize_stream(lines):
    return {"text": "", "retries": 0, "result": None, "denied": 0}
# %% [hint]
# Loop once over the lines, parse each with json.loads inside try/except, and branch on `type`.
# %% [solution]
import json

def summarize_stream(lines):
    out = {"text": "", "retries": 0, "result": None, "denied": 0}
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        t = ev.get("type")
        if t == "stream_event":
            out["text"] += (ev.get("event", {}).get("delta", {}) or {}).get("text", "")
        elif t == "system" and ev.get("subtype") == "api_retry":
            out["retries"] += 1
        elif t == "result":
            out["result"] = ev.get("result")
            out["denied"] = len(ev.get("permission_denials", []))
    return out
# %% [check]
lines = [
    json.dumps({"type": "system", "subtype": "init"}),
    json.dumps({"type": "stream_event", "event": {"delta": {"text": "Hel"}}}),
    "warning: not json",
    json.dumps({"type": "system", "subtype": "api_retry"}),
    json.dumps({"type": "stream_event", "event": {"delta": {"text": "lo"}}}),
    "",
    json.dumps({"type": "result", "result": "Hello", "permission_denials": [{"tool_name": "Bash"}, {"tool_name": "Edit"}]}),
]
r = summarize_stream(lines)
assert r == {"text": "Hello", "retries": 1, "result": "Hello", "denied": 2}, r
assert summarize_stream([]) == {"text": "", "retries": 0, "result": None, "denied": 0}
