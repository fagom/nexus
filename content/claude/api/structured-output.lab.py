# %% [lab] 40 | Schemas and validation
# %%
import json
schema = {"type": "object", "properties": {"verdict": {"type": "string", "enum": ["pass", "fail"]}, "score": {"type": "integer"}, "reasons": {"type": "array", "items": {"type": "string"}}},
          "required": ["verdict", "score"], "additionalProperties": False}
def validate(schema, value):
    kinds = {"string": str, "array": list, "object": dict, "boolean": bool}
    def type_ok(t, v):
        if t == "integer":
            return isinstance(v, int) and not isinstance(v, bool)
        if t == "number":
            return isinstance(v, (int, float)) and not isinstance(v, bool)
        return t not in kinds or isinstance(v, kinds[t])
    if not isinstance(value, dict):
        return ["not an object"]
    props, errors = schema.get("properties", {}), []
    errors += [f"missing: {k}" for k in schema.get("required", []) if k not in value]
    for k, v in value.items():
        if k not in props:
            if schema.get("additionalProperties") is False:
                errors.append(f"unexpected: {k}")
        elif not type_ok(props[k].get("type"), v):
            errors.append(f"type: {k}")
        elif "enum" in props[k] and v not in props[k]["enum"]:
            errors.append(f"enum: {k}")
    return sorted(errors)
print(validate(schema, {"verdict": "pass", "score": 9}))
# %% [task] Check a schema against the limits
# Write `check_schema(schema)` returning a list of problem strings in the order found, walking `properties` (path `$.name`), `items` (path `$[]`) and `anyOf` entries (path `$|0`, `$|1`),
# starting at `$`. For every node with `"type": "object"` whose `additionalProperties` is not `False`, report `"additionalProperties: <path>"`. For any of the keys
# `minimum`, `maximum`, `multipleOf`, `minLength`, `maxLength` report `"unsupported <key>: <path>"` (keys in the order they appear in that list). A node `{"$ref": "#"}` reports `"recursive: <path>"`.
# %% [starter]
def check_schema(schema):
    return []
# %% [hint]
# A recursive helper `walk(node, path)` that checks the node, then recurses into the three places.
# %% [solution]
def check_schema(schema):
    problems = []
    def walk(node, path):
        if not isinstance(node, dict):
            return
        if node.get("$ref") == "#":
            problems.append(f"recursive: {path}")
        if node.get("type") == "object" and node.get("additionalProperties") is not False:
            problems.append(f"additionalProperties: {path}")
        for key in ("minimum", "maximum", "multipleOf", "minLength", "maxLength"):
            if key in node:
                problems.append(f"unsupported {key}: {path}")
        for name, sub in node.get("properties", {}).items():
            walk(sub, f"{path}.{name}")
        if "items" in node:
            walk(node["items"], f"{path}[]")
        for i, sub in enumerate(node.get("anyOf", [])):
            walk(sub, f"{path}|{i}")
    walk(schema, "$")
    return problems
# %% [check]
assert check_schema(schema) == []
bad = {"type": "object", "properties": {"age": {"type": "integer", "minimum": 0, "maximum": 150},
       "name": {"type": "string", "maxLength": 20},
       "tags": {"type": "array", "items": {"type": "object", "properties": {}}},
       "child": {"anyOf": [{"$ref": "#"}, {"type": "null"}]}}}
assert check_schema(bad) == ["additionalProperties: $", "unsupported minimum: $.age", "unsupported maximum: $.age", "unsupported maxLength: $.name",
                             "additionalProperties: $.tags[]", "recursive: $.child|0"], check_schema(bad)
assert check_schema({"type": "string"}) == []
# %% [task] Parse the reply
# Write `parse_output(response, schema)` returning `(ok, value)`. Check `stop_reason` first: `refusal` gives `(False, "refusal")` and `max_tokens` gives `(False, "truncated")`.
# Join the `text` blocks and parse them with `json.loads`; invalid JSON gives `(False, "not json")`. Then use `validate(schema, parsed)`: errors give `(False, errors)`; otherwise `(True, parsed)`.
# %% [starter]
def parse_output(response, schema):
    return (False, "")
# %% [hint]
# Order matters: a truncated reply must not be parsed at all.
# %% [solution]
def parse_output(response, schema):
    reason = response.get("stop_reason")
    if reason == "refusal":
        return (False, "refusal")
    if reason == "max_tokens":
        return (False, "truncated")
    text = "".join(b["text"] for b in response["content"] if b.get("type") == "text")
    try:
        value = json.loads(text)
    except ValueError:
        return (False, "not json")
    errors = validate(schema, value)
    return (False, errors) if errors else (True, value)
# %% [check]
def reply(text, reason="end_turn"):
    return {"stop_reason": reason, "content": [{"type": "text", "text": text}]}
assert parse_output(reply('{"verdict": "pass", "score": 8}'), schema) == (True, {"verdict": "pass", "score": 8})
assert parse_output(reply('{"verdict": "pass"', "max_tokens"), schema) == (False, "truncated")
assert parse_output({"stop_reason": "refusal", "content": []}, schema) == (False, "refusal")
assert parse_output(reply("Sure! Here you go."), schema) == (False, "not json")
assert parse_output(reply('{"verdict": "maybe", "score": "high"}'), schema) == (False, ["enum: verdict", "type: score"])
assert parse_output(reply('{"verdict": "fail", "score": 1, "extra": 1}'), schema) == (False, ["unexpected: extra"])
