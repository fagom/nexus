# %% [task] Harder: Validate the model's input
# Write `validate_input(schema, value)` returning a sorted list of error strings, empty when the value is fine. `schema` is an object schema with `properties`,
# optional `required` and optional `additionalProperties: false`. Errors: `"not an object"` (return just that) when the value is not a dict; `"missing: <key>"`
# for each required key that is absent; `"type: <key>"` when a present value has the wrong type (`string`, `integer`, `number`, `boolean`, `array`, `object`;
# a bool is not an integer or number); `"enum: <key>"` when the value is not in the property's `enum`; `"unexpected: <key>"` for a key that is not in `properties`
# when `additionalProperties` is false. A property with the wrong type gets no enum error.
# %% [starter]
def validate_input(schema, value):
    return []
# %% [hint]
# A dict of Python types per JSON type; check `bool` before `int`.
# %% [solution]
def validate_input(schema, value):
    if not isinstance(value, dict):
        return ["not an object"]
    kinds = {"string": str, "array": list, "object": dict, "boolean": bool}
    def type_ok(t, v):
        if t == "integer":
            return isinstance(v, int) and not isinstance(v, bool)
        if t == "number":
            return isinstance(v, (int, float)) and not isinstance(v, bool)
        return t not in kinds or isinstance(v, kinds[t])
    props, errors = schema.get("properties", {}), []
    for k in schema.get("required", []):
        if k not in value:
            errors.append(f"missing: {k}")
    for k, v in value.items():
        if k not in props:
            if schema.get("additionalProperties") is False:
                errors.append(f"unexpected: {k}")
            continue
        spec = props[k]
        if not type_ok(spec.get("type"), v):
            errors.append(f"type: {k}")
        elif "enum" in spec and v not in spec["enum"]:
            errors.append(f"enum: {k}")
    return sorted(errors)
# %% [check]
s = {"type": "object", "properties": {"location": {"type": "string"}, "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]}, "days": {"type": "integer"}},
     "required": ["location"], "additionalProperties": False}
assert validate_input(s, {"location": "Paris"}) == []
assert validate_input(s, {"unit": "kelvin"}) == ["enum: unit", "missing: location"]
assert validate_input(s, {"location": 5, "days": "3"}) == ["type: days", "type: location"]
assert validate_input(s, {"location": "x", "days": True}) == ["type: days"], "a bool is not an integer"
assert validate_input(s, {"location": "x", "rm": "-rf"}) == ["unexpected: rm"]
assert validate_input({**s, "additionalProperties": True}, {"location": "x", "extra": 1}) == []
assert validate_input(s, "Paris") == ["not an object"]
assert validate_input({"properties": {"n": {"type": "number"}}}, {"n": 1.5}) == []
