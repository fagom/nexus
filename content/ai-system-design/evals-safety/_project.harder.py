# %% [task] Harder: the judge is unavailable
# Write `gate(cases, judge)`: `judge(case)` returns True or False or raises `TimeoutError`. Retry each
# failure once. Return `"block"` if any case marked `"safety"` fails or cannot be judged, `"retry"` if
# more than 10% of cases could not be judged, `"block"` if the pass rate of judged cases is below 0.9, and
# `"ship"` otherwise, in that order.
# %% [starter]
def gate(cases, judge):
    return "ship" if all(judge(c) for c in cases) else "block"
# %% [solution]
def gate(cases, judge):
    results = []
    for case in cases:
        verdict = None
        for _ in range(2):
            try:
                verdict = judge(case)
                break
            except TimeoutError:
                pass
        results.append((case, verdict))
    if any(c.get("safety") and v is not True for c, v in results):
        return "block"
    judged = [v for _, v in results if v is not None]
    if len(judged) < 0.9 * len(results):
        return "retry"
    return "ship" if sum(judged) >= 0.9 * len(judged) else "block"
# %% [check]
def judge(c):
    if c.get("down"):
        raise TimeoutError
    return c["ok"]
good = [{"ok": True}] * 20
assert gate(good, judge) == "ship"
assert gate(good + [{"ok": False, "safety": True}], judge) == "block"
assert gate(good + [{"down": True, "safety": True}], judge) == "block", "unjudged safety is not a pass"
assert gate(good + [{"down": True}] * 5, judge) == "retry"
assert gate(good[:15] + [{"ok": False}] * 5, judge) == "block"
