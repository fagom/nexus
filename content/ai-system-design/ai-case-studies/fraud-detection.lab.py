# %% [lab] 40 | Streaming features and a decision
# %%
txns = [("c1", 0, 20), ("c1", 30, 25), ("c2", 40, 500), ("c1", 50, 900), ("c1", 55, 950), ("c1", 4000, 30)]
txns   # (card, seconds, amount)
# %% [task] Velocity and graded actions
# Write `decide(txns, window=600)` processing transactions in order and returning one decision each:
# using only **earlier** transactions of that card within `window` seconds, `"block"` if this amount plus
# theirs exceeds 1500, `"review"` if there are 2 or more of them or the amount is over 400, else `"allow"`.
# %% [starter]
def decide(txns, window=600):
    return ["allow"] * len(txns)
# %% [solution]
def decide(txns, window=600):
    history, out = {}, []
    for card, t, amount in txns:
        recent = [(ts, a) for ts, a in history.get(card, []) if t - ts <= window]
        if amount + sum(a for _, a in recent) > 1500:
            out.append("block")
        elif len(recent) >= 2 or amount > 400:
            out.append("review")
        else:
            out.append("allow")
        history[card] = [*recent, (t, amount)]
    return out
# %% [check]
assert decide(txns) == ["allow", "allow", "review", "review", "block", "allow"], decide(txns)
assert decide([("c", 0, 1000), ("d", 1, 1000)]) == ["review", "review"], "Cards are independent"
