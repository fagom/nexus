# %% [task] Harder: does the agent make progress?
# Write `stop_reason(steps, max_steps, max_cost)`: `steps` are `(action, argument, observation, cost)`.
# Return `"budget"` if total cost reaches `max_cost`, `"steps"` at `max_steps`, `"stuck"` if the same
# action, argument and observation happened three times, else `None`. Check in that order.
# %% [starter]
def stop_reason(steps, max_steps, max_cost):
    return "steps" if len(steps) > max_steps else None
# %% [solution]
from collections import Counter

def stop_reason(steps, max_steps, max_cost):
    if sum(s[3] for s in steps) >= max_cost:
        return "budget"
    if len(steps) >= max_steps:
        return "steps"
    seen = Counter((a, repr(arg), obs) for a, arg, obs, _ in steps)
    return "stuck" if seen and max(seen.values()) >= 3 else None
# %% [check]
s = ("search", {"q": "x"}, "nothing", 1)
assert stop_reason([], 5, 10) is None
assert stop_reason([s, s], 5, 10) is None
assert stop_reason([s, s, s], 5, 10) == "stuck"
assert stop_reason([s, s, ("search", {"q": "x"}, "found", 1)], 5, 10) is None, "a new observation is progress"
assert stop_reason([s] * 5, 5, 100) == "steps"
assert stop_reason([s] * 5, 5, 5) == "budget"
