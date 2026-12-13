# %% [lab] 45 | Project: prepare and judge a fine-tune
# The work around training: data, splits and the release decision.
# %%
raw = [{"q": "reset password", "a": "Use the sign in page."}, {"q": "Reset password ", "a": "Use the sign in page."},
       {"q": "refund time", "a": ""}, {"q": "my card is 4111 1111 1111 1111", "a": "Noted."},
       *[{"q": f"question {i}", "a": f"answer {i}"} for i in range(40)]]
len(raw)
# %% [task] Clean the data
# Write `clean(rows)`: drop empty answers, rows containing a run of 12 or more digits (spaces allowed), and
# duplicates of a question after lowercasing and stripping.
# %% [starter]
def clean(rows):
    return rows
# %% [solution]
import re

def clean(rows):
    seen, out = set(), []
    for r in rows:
        key = r["q"].strip().lower()
        if not r["a"].strip() or key in seen or re.search(r"(?:\d ?){12,}", r["q"] + " " + r["a"]):
            continue
        seen.add(key)
        out.append(r)
    return out
# %% [check]
out = clean(raw)
assert len(out) == 41, f"expected 41 rows, got {len(out)}"
assert not any("4111" in r["q"] for r in out), "Card numbers must never reach training data"
# %% [task] A stable split
# Write `split(rows, eval_fraction=0.2)` returning `(train, eval)`, deciding by a hash of the question so a
# row never moves between sets when data is added.
# %% [starter]
def split(rows, eval_fraction=0.2):
    return rows, []
# %% [solution]
import hashlib

def split(rows, eval_fraction=0.2):
    def held(r):
        h = hashlib.sha256(r["q"].strip().lower().encode()).digest()
        return int.from_bytes(h[:4], "big") / 2**32 < eval_fraction
    return [r for r in rows if not held(r)], [r for r in rows if held(r)]
# %% [check]
data = [{"q": f"q{i}", "a": "a"} for i in range(1000)]
tr, ev = split(data)
assert 150 < len(ev) < 250 and len(tr) + len(ev) == 1000
tr2, ev2 = split(data[::-1] + [{"q": "new", "a": "a"}])
assert {r["q"] for r in ev} <= {r["q"] for r in ev2}, "Old eval rows must stay in eval"
# %% [task] Ship or not?
# Write `decide(base, tuned)` where each maps case id to pass/fail. Ship only if the pass rate rises **and**
# no case tagged in `critical` goes from pass to fail: `decide(base, tuned, critical)`.
# %% [starter]
def decide(base, tuned, critical):
    return True
# %% [solution]
def decide(base, tuned, critical):
    better = sum(tuned.values()) > sum(base.values())
    broke = any(base[c] and not tuned[c] for c in critical)
    return better and not broke
# %% [check]
base = {1: True, 2: False, 3: False}
assert decide(base, {1: True, 2: True, 3: False}, {1})
assert not decide(base, {1: False, 2: True, 3: True}, {1}), "A critical regression blocks the release"
assert not decide(base, base, set())
