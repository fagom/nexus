# %% [task] Harder: never trust the shape
# Write `parse(reply)`: the model should answer with JSON `{"category": "billing"|"bug", "urgent": bool}`,
# perhaps inside a ``` fence. Return the dict with exactly those keys, or `{"category": "unknown",
# "urgent": False}` for anything else.
# %% [starter]
import json

def parse(reply):
    return json.loads(reply)
# %% [solution]
import json, re

def parse(reply):
    unknown = {"category": "unknown", "urgent": False}
    found = re.search(r"\{.*\}", reply, re.S)
    if not found:
        return unknown
    try:
        data = json.loads(found.group())
    except json.JSONDecodeError:
        return unknown
    if data.get("category") not in ("billing", "bug") or not isinstance(data.get("urgent"), bool):
        return unknown
    return {"category": data["category"], "urgent": data["urgent"]}
# %% [check]
U = {"category": "unknown", "urgent": False}
assert parse('```json\n{"category": "bug", "urgent": true}\n```') == {"category": "bug", "urgent": True}
assert parse('{"category": "billing", "urgent": false, "extra": 1}') == {"category": "billing", "urgent": False}
for bad in ["no idea", "{not json}", '{"category": "refunds", "urgent": true}', '{"category": "bug", "urgent": "yes"}', '{"category": "bug"}']:
    assert parse(bad) == U, bad
