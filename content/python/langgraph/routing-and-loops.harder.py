# %% [task] Harder: a loop that knows when to stop
# Write `refine(write, check, max_attempts=4)`: `write(problems)` returns a draft, `check(draft)` returns a
# list of problems. Stop when there are none, when attempts run out, or when a draft repeats. Return
# `(draft, problems, attempts)`.
# %% [starter]
def refine(write, check, max_attempts=4):
    draft, problems, n = write([]), [], 1
    while check(draft):
        draft, n = write(check(draft)), n + 1
    return draft, [], n
# %% [solution]
def refine(write, check, max_attempts=4):
    problems, seen = [], set()
    for attempt in range(1, max_attempts + 1):
        draft = write(problems)
        problems = check(draft)
        if not problems or draft in seen:
            break
        seen.add(draft)
    return draft, problems, attempt
# %% [check]
def writer(drafts):
    it = iter(drafts)
    n = []
    def write(problems):
        n.append(1)
        if len(n) > 30:
            raise AssertionError("never stops")
        return next(it, drafts[-1])
    return write
check = lambda d: [] if d == "good" else ["not good"]
assert refine(writer(["a", "good"]), check) == ("good", [], 2)
assert refine(writer(["a", "a", "a"]), check) == ("a", ["not good"], 2), "no progress"
assert refine(writer(list("abcdefg")), check) == ("d", ["not good"], 4)
