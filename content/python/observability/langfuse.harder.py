# %% [task] Harder: mask before it leaves
# Write `mask(value)`: replace e-mail addresses with `[email]` and keys starting `sk-` (8 or more further
# characters) with `[key]` in strings anywhere inside dicts and lists, without changing the original.
# %% [starter]
def mask(value):
    return value
# %% [solution]
import re

def mask(value):
    if isinstance(value, str):
        value = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]*\w", "[email]", value)
        return re.sub(r"\bsk-[A-Za-z0-9_-]{8,}", "[key]", value)
    if isinstance(value, dict):
        return {k: mask(v) for k, v in value.items()}
    if isinstance(value, list):
        return [mask(v) for v in value]
    return value
# %% [check]
src = {"input": "mail ada@example.com.", "meta": [{"auth": "sk-ant-abc123456789"}, 7, None]}
out = mask(src)
assert out == {"input": "mail [email].", "meta": [{"auth": "[key]"}, 7, None]}, out
assert src["input"] == "mail ada@example.com."
assert mask("ask-me-anything-at-all") == "ask-me-anything-at-all"
