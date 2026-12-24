# %% [lab] 40 | Signals from the graph
# %%
follows = [("bot1", "star"), ("bot2", "star"), ("bot3", "star"), ("bot1", "bot2"), ("ann", "bob"),
           ("bob", "ann"), ("ann", "star")]
devices = {"bot1": "d1", "bot2": "d1", "bot3": "d1", "ann": "d2", "bob": "d3"}
len(follows)
# %% [task] Score and act in steps
# Write `score(user)`: +2 if 3 or more accounts share its device; +1 if it follows someone but nobody
# follows it back. Write `action(user)`: score ≥ 3 → `"suspend"`, 2 → `"challenge"`, else `"allow"`.
# %% [starter]
def score(user):
    return 0

def action(user):
    return "allow"
# %% [solution]
def score(user):
    s = 2 if sum(d == devices.get(user) for d in devices.values()) >= 3 else 0
    out = {b for a, b in follows if a == user}
    back = {a for a, b in follows if b == user}
    return s + (1 if out and not out & back else 0)

def action(user):
    s = score(user)
    return "suspend" if s >= 3 else "challenge" if s == 2 else "allow"
# %% [check]
assert [score(u) for u in ("bot1", "bot3", "ann", "bob")] == [3, 3, 0, 0], [score(u) for u in ("bot1", "bot3", "ann", "bob")]
assert score("bot2") == 3 and action("bot1") == "suspend" and action("ann") == "allow"
assert action("stranger") == "allow"
