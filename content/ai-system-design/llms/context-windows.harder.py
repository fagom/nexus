# %% [task] Harder: the question alone is too big
# Write `fit(system, history, question, limit, count)`: return the messages to send: system, then as many
# of the newest history messages as fit, then the question. Raise `ValueError` if system and question do
# not fit, and keep history contiguous.
# %% [starter]
def fit(system, history, question, limit, count):
    return [system, *history, question]
# %% [solution]
def fit(system, history, question, limit, count):
    used = count(system) + count(question)
    if used > limit:
        raise ValueError("too long")
    kept = []
    for message in reversed(history):
        used += count(message)
        if used > limit:
            break
        kept.append(message)
    return [system, *reversed(kept), question]
# %% [check]
assert fit("ss", ["a", "bbbbbbbb", "cc", "d"], "qq", 9, len) == ["ss", "cc", "d", "qq"], "stop at the first that does not fit"
assert fit("ss", [], "qq", 4, len) == ["ss", "qq"]
try:
    fit("ssss", ["a"], "qqqq", 7, len)
    raise AssertionError("cannot fit")
except ValueError:
    pass
