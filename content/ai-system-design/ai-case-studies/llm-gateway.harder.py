# %% [task] Harder: a cache that cannot leak across tenants
# Write `cache_key(tenant, model, messages, temperature)`: return a key only when the call is cacheable
# (temperature 0), else `None`. It must differ for any change of tenant, model, roles or contents, using a
# `hashlib` hash of unambiguous JSON.
# %% [starter]
def cache_key(tenant, model, messages, temperature):
    return "".join(c for _, c in messages)
# %% [solution]
import hashlib, json

def cache_key(tenant, model, messages, temperature):
    if temperature != 0:
        return None
    return hashlib.sha256(json.dumps([tenant, model, messages]).encode()).hexdigest()
# %% [check]
m = [("system", "a"), ("human", "bc")]
k = cache_key("t1", "m", m, 0)
assert k == cache_key("t1", "m", list(m), 0) and cache_key("t1", "m", m, 0.7) is None
others = [cache_key("t2", "m", m, 0), cache_key("t1", "n", m, 0), cache_key("t1", "m", [("system", "ab"), ("human", "c")], 0),
          cache_key("t1", "m", [("human", "a"), ("human", "bc")], 0)]
assert k not in others and len(set(others)) == 4
