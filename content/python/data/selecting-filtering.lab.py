# %% [lab] 25 | Pick the rows you mean
# %%
import pandas as pd

people = pd.DataFrame({"name": ["ada", "lin", "sam", "kim"], "team": ["ml", "infra", "ml", "web"],
                       "level": [7, 5, 6, 4]}, index=list("abcd"))
people.loc["a":"c"], people.iloc[0:2]
# %%
people.loc[(people.team == "ml") & (people.level >= 7), "name"]
# %% [task] Promote carefully
# Write `promote(df, team)` returning a copy where everyone in `team` with `level < 7` has level + 1.
# %% [starter]
def promote(df, team):
    out = df.copy()
    return out
# %% [solution]
def promote(df, team):
    out = df.copy()
    out.loc[(out.team == team) & (out.level < 7), "level"] += 1
    return out
# %% [check]
out = promote(people, "ml")
assert list(out.level) == [7, 5, 7, 4], list(out.level)
assert list(people.level) == [7, 5, 6, 4], "Work on a copy"
