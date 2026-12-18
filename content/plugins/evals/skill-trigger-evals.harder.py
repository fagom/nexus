# %% [task] Harder: A trigger table
# Write `trigger_table(rows, threshold=0.8)` where each row is `{"request": str, "should_fire": bool, "fired": [bool, ...]}` (one entry per run). Return `{"rows": [...], "passed": n, "total": m}`. Each output row is `(request, rate, ok)`, with `rate` the fraction of runs that fired (rounded to 2 decimals; 0.0 for no runs) and `ok` true when a should-fire row has `rate >= threshold`, or a should-not-fire row has `rate <= 1 - threshold`. A row with no runs is not ok.
# %% [starter]
def trigger_table(rows, threshold=0.8):
    return {"rows": [], "passed": 0, "total": 0}
# %% [hint]
# Compute the exact rate for the comparison, and round only for display.
# %% [solution]
def trigger_table(rows, threshold=0.8):
    out = []
    for r in rows:
        runs = r["fired"]
        exact = sum(runs) / len(runs) if runs else 0.0
        ok = bool(runs) and (exact >= threshold - 1e-9 if r["should_fire"] else exact <= 1 - threshold + 1e-9)
        out.append((r["request"], round(exact, 2), ok))
    return {"rows": out, "passed": sum(1 for _, _, ok in out if ok), "total": len(out)}
# %% [check]
rows = [{"request": "review my pull request", "should_fire": True, "fired": [True, True, True, False, True]},
        {"request": "summarize this pull request", "should_fire": False, "fired": [False, False, False, False, False]},
        {"request": "tidy the code", "should_fire": False, "fired": [True, False, False, False, False]},
        {"request": "look over the diff", "should_fire": True, "fired": [True, False, False, True, False]},
        {"request": "no runs", "should_fire": True, "fired": []}]
t = trigger_table(rows)
assert t["rows"] == [("review my pull request", 0.8, True), ("summarize this pull request", 0.0, True), ("tidy the code", 0.2, True), ("look over the diff", 0.4, False), ("no runs", 0.0, False)], t["rows"]
assert t["passed"] == 3 and t["total"] == 5
assert trigger_table(rows, 0.9)["passed"] == 1, "a stricter threshold fails the 0.8 row and the 0.2 row"
assert trigger_table([]) == {"rows": [], "passed": 0, "total": 0}
