# %% [task] Harder: compact without losing the rules
# Write `compact(messages, limit, summarise)`: messages are `(kind, text)`. Keep every `"rule"`, keep the
# newest others that fit within `limit` characters, and replace the dropped ones with one
# `("summary", summarise(dropped))` whose text also counts. Return messages in their original order, the
# summary where the first dropped one was.
# %% [starter]
def compact(messages, limit, summarise):
    return messages[-3:]
# %% [solution]
def compact(messages, limit, summarise):
    if sum(len(t) for _, t in messages) <= limit:
        return list(messages)
    others = [i for i, (k, _) in enumerate(messages) if k != "rule"]
    for keep in range(len(others), -1, -1):
        dropped = others[: len(others) - keep]
        summary = ("summary", summarise([messages[i] for i in dropped]))
        out = []
        for i, m in enumerate(messages):
            if dropped and i == dropped[0]:
                out.append(summary)
            if i not in dropped:
                out.append(m)
        if sum(len(t) for _, t in out) <= limit:
            return out
    raise ValueError("cannot fit")
# %% [check]
msgs = [("rule", "RR"), ("msg", "aaaa"), ("msg", "bbbb"), ("rule", "SS"), ("msg", "cccc")]
s = lambda d: f"{len(d)}"
assert compact(msgs, 100, s) == msgs
assert compact(msgs, 13, s) == [("rule", "RR"), ("summary", "1"), ("msg", "bbbb"), ("rule", "SS"), ("msg", "cccc")]
assert compact(msgs, 9, s) == [("rule", "RR"), ("summary", "2"), ("rule", "SS"), ("msg", "cccc")]
try:
    compact(msgs, 3, s)
    raise AssertionError("rules alone do not fit")
except ValueError:
    pass
