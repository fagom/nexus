# %% [task] Harder: Resolve options
# Write `resolve_options(schema, values)` returning `(resolved, errors, shown)`. Go through `schema` in order. A key must match `^[A-Za-z_][A-Za-z0-9_]*$` (else `"<key>: invalid key"` and skip it). Use the supplied value, else the `default`. When neither exists: `"<key>: required"` if the entry has `required: true`, otherwise leave the key out.
# Check the type of a value that is present: `string`, `directory` and `file` need a `str`; `number` needs an `int` or `float` that is not a `bool`; `boolean` needs a `bool` (else `"<key>: expected <type>"`, and the key is left out of `resolved`). `shown` is `resolved` with every `sensitive: true` entry replaced by `"***"`.
# %% [starter]
def resolve_options(schema, values):
    return ({}, [], {})
# %% [hint]
# Write a small `ok(type, value)` helper; remember that `True` is an `int` in Python.
# %% [solution]
def resolve_options(schema, values):
    def ok(t, v):
        if t in ("string", "directory", "file"):
            return isinstance(v, str)
        if t == "number":
            return isinstance(v, (int, float)) and not isinstance(v, bool)
        if t == "boolean":
            return isinstance(v, bool)
        return False
    resolved, errors = {}, []
    for key, spec in schema.items():
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            errors.append(f"{key}: invalid key")
            continue
        if key in values:
            v = values[key]
        elif "default" in spec:
            v = spec["default"]
        else:
            if spec.get("required"):
                errors.append(f"{key}: required")
            continue
        if ok(spec["type"], v):
            resolved[key] = v
        else:
            errors.append(f"{key}: expected {spec['type']}")
    shown = {k: ("***" if schema[k].get("sensitive") else v) for k, v in resolved.items()}
    return (resolved, errors, shown)
# %% [check]
r, e, s = resolve_options(schema, {"api_token": "sk-123"})
assert r == {"api_token": "sk-123", "region": "us", "retries": 3} and e == [], (r, e)
assert s == {"api_token": "***", "region": "us", "retries": 3}, s
r, e, s = resolve_options(schema, {})
assert e == ["api_token: required"] and "api_token" not in r
r, e, s = resolve_options(schema, {"api_token": "t", "retries": True, "verbose": "yes", "region": 5})
assert e == ["region: expected string", "retries: expected number", "verbose: expected boolean"], e
assert resolve_options({"bad-key": {"type": "string"}, "9x": {"type": "string"}}, {"bad-key": "x"})[1] == ["bad-key: invalid key", "9x: invalid key"]
assert resolve_options({"d": {"type": "directory", "default": "/tmp"}}, {})[0] == {"d": "/tmp"}
