# %% [lab] 35 | Graders and regressions
# %%
import json
import nexus_lab

model = nexus_lab.model(['{"sentiment": "positive"}', "positive!", '{"sentiment": "angry"}'])
outputs = [model.invoke("classify").content for _ in range(3)]
outputs
# %% [task] A code grader and a comparison
# Write `grade(output, expected)` returning `"pass"`, `"wrong"` or `"invalid"` (not JSON, or `sentiment` not
# one of positive/negative/neutral). Write `compare(old, new)` over `{case: grade}` returning the sorted
# cases that passed before and do not now.
# %% [starter]
def grade(output, expected):
    return "pass"

def compare(old, new):
    return []
# %% [solution]
def grade(output, expected):
    try:
        value = json.loads(output)["sentiment"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return "invalid"
    if value not in ("positive", "negative", "neutral"):
        return "invalid"
    return "pass" if value == expected else "wrong"

def compare(old, new):
    return sorted(c for c in old if old[c] == "pass" and new.get(c) != "pass")
# %% [check]
assert [grade(o, "positive") for o in outputs] == ["pass", "invalid", "invalid"]
assert grade('{"sentiment": "negative"}', "positive") == "wrong" and grade("[1]", "positive") == "invalid"
assert compare({"b": "pass", "a": "pass", "c": "wrong"}, {"b": "wrong", "c": "pass"}) == ["a", "b"]
