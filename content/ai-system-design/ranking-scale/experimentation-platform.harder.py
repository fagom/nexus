# %% [task] Harder: independent layers
# Write `assign(user, experiment, share)`: `"treatment"` for about `share` of users, decided by a `hashlib`
# hash of the experiment and user together, so it is stable and unrelated between experiments. Raising
# `share` must only move users from control to treatment.
# %% [starter]
def assign(user, experiment, share):
    return "treatment" if len(user) % 2 == 0 else "control"
# %% [solution]
import hashlib

def assign(user, experiment, share):
    point = int.from_bytes(hashlib.sha256(f"{experiment}\0{user}".encode()).digest()[:8], "big") / 2**64
    return "treatment" if point < share else "control"
# %% [check]
users = [f"user{i}" for i in range(4000)]
a = {u for u in users if assign(u, "a", 0.5) == "treatment"}
b = {u for u in users if assign(u, "b", 0.5) == "treatment"}
assert 1850 < len(a) < 2150
assert 900 < len(a & b) < 1100, "experiments must be independent"
small = {u for u in users if assign(u, "a", 0.1) == "treatment"}
assert small <= a and 300 < len(small) < 500
