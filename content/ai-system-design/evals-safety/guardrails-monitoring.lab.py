# %% [lab] 30 | Filters and alerts
# %%
import re

log = ["call me on +91 98765 43210", "mail priya@example.com", "order A-1001 is late"]
log
# %% [task] Redact and watch
# Write `redact(text)` replacing emails with `[email]` and phone numbers (10+ digits, spaces and `+` allowed)
# with `[phone]`. Write `alert(flags, window=20, limit=0.2)`: true when the share of `True` in the last
# `window` flags exceeds `limit` (never before `window` flags exist).
# %% [starter]
def redact(text):
    return text

def alert(flags, window=20, limit=0.2):
    return False
# %% [solution]
def redact(text):
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[email]", text)
    return re.sub(r"\+?\d(?: ?\d){9,}", "[phone]", text)

def alert(flags, window=20, limit=0.2):
    return len(flags) >= window and sum(flags[-window:]) / window > limit
# %% [check]
assert redact(log[0]) == "call me on [phone]", redact(log[0])
assert redact(log[1]) == "mail [email]" and redact(log[2]) == log[2]
assert not alert([True] * 19) and alert([False] * 15 + [True] * 5) and not alert([False] * 16 + [True] * 4)
assert not alert([True] * 50 + [False] * 20), "Only the recent window counts"
