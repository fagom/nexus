# %% [lab] 45 | Deterministic graders
# %%
import re, json, fnmatch
trace = [{"tool": "Read", "input": {"file_path": "src/app.py"}}, {"tool": "Bash", "input": {"command": "pytest -q"}},
         {"tool": "Edit", "input": {"file_path": "src/app.py"}}, {"tool": "Bash", "input": {"command": "pytest -q"}}]
last = "I fixed the bug. All 12 tests pass. See notes.md for details."
print(len(trace))
# %% [task] A regex grader
# Write `regex_grader(text, pattern, flags="", match="contains")` returning `(passed, reason)`. `flags` may contain `i` (ignore case) and `m` (multiline). `match` is `"contains"` (passes when the pattern is found), `"not_contains"` (passes when it is not found) or `"count:N"` (passes when there are exactly N non-overlapping matches).
# The reason is a short sentence such as `"pattern found"`, `"pattern not found"` or `"found 2 matches, expected 3"`. An unknown `match` raises `ValueError`.
# %% [starter]
def regex_grader(text, pattern, flags="", match="contains"):
    return (False, "")
# %% [hint]
# Build the flag value from `re.I` and `re.M`, then use `findall` for counting.
# %% [solution]
def regex_grader(text, pattern, flags="", match="contains"):
    f = (re.I if "i" in flags else 0) | (re.M if "m" in flags else 0)
    n = len(re.findall(pattern, text, f))
    if match == "contains":
        return (n > 0, "pattern found" if n else "pattern not found")
    if match == "not_contains":
        return (n == 0, "pattern not found" if n == 0 else "pattern found")
    if match.startswith("count:"):
        want = int(match[6:])
        return (n == want, f"found {n} matches" if n == want else f"found {n} matches, expected {want}")
    raise ValueError(f"unknown match: {match!r}")
# %% [check]
assert regex_grader(last, r"\d+ tests pass") == (True, "pattern found")
assert regex_grader(last, r"ALL \d+ TESTS", "i") == (True, "pattern found") and regex_grader(last, r"ALL \d+ TESTS")[0] is False
assert regex_grader(last, r"TODO", match="not_contains") == (True, "pattern not found")
assert regex_grader(last, r"tests", match="not_contains") == (False, "pattern found")
assert regex_grader("a1 b2", r"\d", match="count:2") == (True, "found 2 matches")
assert regex_grader("a1 b2", r"\d", match="count:3") == (False, "found 2 matches, expected 3")
assert regex_grader("x\ny", r"^y$", "m")[0] is True and regex_grader("x\ny", r"^y$")[0] is False
try:
    regex_grader("x", "x", match="exactly")
    raise AssertionError("expected ValueError")
except ValueError:
    pass
# %% [task] Tool order
# Write `tool_order_ok(trace, before, after)`. `before` and `after` are either a tool name or a dict `{"tool": name, "input_match": regex}` (the regular expression is searched in the `json.dumps` of the input). Find the index of the first trace entry matching each. In this lab the grader passes only when both exist and the `before` index is smaller than the `after` index. Return `(passed, reason)` with reasons `"ok"`, `"<kind> never called"` (naming the missing side as `before` or `after`) or `"after came first"`.
# %% [starter]
def tool_order_ok(trace, before, after):
    return (False, "")
# %% [hint]
# Write a small `first(spec)` helper that returns an index or `None`.
# %% [solution]
def tool_order_ok(trace, before, after):
    def first(spec):
        name, pat = (spec, None) if isinstance(spec, str) else (spec["tool"], spec.get("input_match"))
        for i, t in enumerate(trace):
            if t["tool"] == name and (pat is None or re.search(pat, json.dumps(t.get("input", {})))):
                return i
        return None
    b, a = first(before), first(after)
    if b is None:
        return (False, "before never called")
    if a is None:
        return (False, "after never called")
    return (b < a, "ok" if b < a else "after came first")
# %% [check]
assert tool_order_ok(trace, "Read", "Edit") == (True, "ok")
assert tool_order_ok(trace, "Edit", "Read") == (False, "after came first")
assert tool_order_ok(trace, {"tool": "Bash", "input_match": "pytest"}, "Edit") == (True, "ok")
assert tool_order_ok(trace, "Edit", {"tool": "Bash", "input_match": "pytest"}) == (False, "after came first"), "the first pytest (index 1) is before the edit (index 2)"
assert tool_order_ok(trace, "Write", "Edit") == (False, "before never called")
assert tool_order_ok(trace, "Read", "Write") == (False, "after never called")
