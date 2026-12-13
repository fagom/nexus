# %% [lab] 30 | Fit a conversation into a budget
# %%
history = [("system", "You are a support agent." ), ("user", "My order A-101 is late. " * 6),
           ("assistant", "Let me check. " * 10), ("user", "Any news? " * 4), ("assistant", "It ships tomorrow."),
           ("user", "Thanks, and can I change the address?")]

def count(text):
    return len(text.split())

[(role, count(t)) for role, t in history]
# %% [task] Trim from the middle
# Write `trim(history, budget)`: always keep the system message and the last message, then add the most
# recent earlier messages while the total stays within `budget`. Keep the original order. If even the two
# required messages do not fit, raise `ValueError`.
# %% [starter]
def trim(history, budget):
    return history
# %% [solution]
def trim(history, budget):
    head, last = history[0], history[-1]
    used = count(head[1]) + count(last[1])
    if used > budget:
        raise ValueError("budget too small")
    kept = []
    for msg in reversed(history[1:-1]):
        if used + count(msg[1]) > budget:
            break
        used += count(msg[1])
        kept.append(msg)
    return [head, *reversed(kept), last]
# %% [check]
out = trim(history, 30)
assert out[0] == history[0] and out[-1] == history[-1]
assert sum(count(t) for _, t in out) <= 30 and history[4] in out and history[1] not in out
assert trim(history, 10_000) == history
try:
    trim(history, 5)
except ValueError:
    pass
else:
    raise AssertionError("A budget too small for the required messages should raise")
