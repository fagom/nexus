# %% [task] Harder: validate hostile arguments
# Write `check_args(spec, args)`: `spec` maps name to `(type, required)`. Return a sorted list of errors:
# `"missing x"`, `"unknown x"`, `"type x"` (a bool is not an int), and `"too long x"` for strings over
# 200 characters.
# %% [starter]
def check_args(spec, args):
    return [f"missing {n}" for n in spec if n not in args]
# %% [solution]
def check_args(spec, args):
    errors = [f"unknown {n}" for n in args if n not in spec]
    for name, (kind, required) in spec.items():
        if name not in args:
            if required:
                errors.append(f"missing {name}")
            continue
        value = args[name]
        if not isinstance(value, kind) or (isinstance(value, bool) and kind is not bool):
            errors.append(f"type {name}")
        elif kind is str and len(value) > 200:
            errors.append(f"too long {name}")
    return sorted(errors)
# %% [check]
spec = {"id": (int, True), "note": (str, False)}
assert check_args(spec, {"id": 1}) == []
assert check_args(spec, {"id": True, "admin": 1}) == ["type id", "unknown admin"]
assert check_args(spec, {"note": "x" * 201}) == ["missing id", "too long note"]
assert check_args(spec, {"id": "1", "note": None}) == ["type id", "type note"]
