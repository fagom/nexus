# %% [lab] 30 | Validate before you train
# %%
import pandas as pd

reference = pd.DataFrame({"age": [25, 30, 41, 37], "city": ["pune", "delhi", "pune", "goa"]})
batch = pd.DataFrame({"age": [29, -3, None, 33], "city": ["pune", "mumbai", "goa", "delhi"]})
batch
# %% [task] Data checks and a promotion rule
# Write `validate(batch, reference)` returning a sorted list of problems among `"age_missing"` (over 10%
# missing), `"age_range"` (below 0 or above 120) and `"new_city"`. Write `promote(candidate, production,
# problems)`: true only with no problems and a candidate score at least 0.005 above production.
# %% [starter]
def validate(batch, reference):
    return []

def promote(candidate, production, problems):
    return True
# %% [solution]
def validate(batch, reference):
    problems = []
    if batch.age.isna().mean() > 0.1:
        problems.append("age_missing")
    if ((batch.age < 0) | (batch.age > 120)).any():
        problems.append("age_range")
    if set(batch.city) - set(reference.city):
        problems.append("new_city")
    return sorted(problems)

def promote(candidate, production, problems):
    return not problems and candidate - production >= 0.005
# %% [check]
assert validate(batch, reference) == ["age_missing", "age_range", "new_city"]
assert validate(reference, reference) == []
assert promote(0.81, 0.80, []) and not promote(0.801, 0.80, []) and not promote(0.9, 0.8, ["new_city"])
