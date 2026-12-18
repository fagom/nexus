# %% [lab] 45 | Cases and graders
# %%
import json
raw = [
    {"id": "c1", "input": "Where is my order 123?", "expected": "order_status", "tag": "orders"},
    {"id": "c2", "input": "where is   my ORDER 123?", "expected": "order_status", "tag": "orders"},
    {"id": "c3", "input": "I want my money back", "expected": "refund", "tag": "refunds"},
    {"id": "c4", "input": "", "expected": "other", "tag": "misc"},
    {"id": "c3", "input": "Cancel everything", "expected": "cancel"},
    {"input": "Hello", "expected": "other"},
]
print(len(raw))
# %% [task] Clean the case set
# Write `build_cases(raw)` returning `(cases, problems)`. Go through `raw` in order. A case needs the keys `id`, `input` and `expected`, and `input` must not be blank: otherwise add the problem
# `"<id or position>: missing <key>"` for the first missing key in the order `id`, `input`, `expected` (use the 0-based position when the id is missing), or `"<id>: blank input"`, and skip it.
# A case whose id was already used gets `"<id>: duplicate id"`. A case whose input, lowercased with whitespace collapsed, matches an earlier kept case gets `"<id>: duplicate of <earlier id>"`. Skipped cases are not kept.
# %% [starter]
def build_cases(raw):
    return ([], [])
# %% [hint]
# Keep a dict of normalised input to id, and a set of used ids, while looping with `enumerate`.
# %% [solution]
def build_cases(raw):
    cases, problems, ids, seen = [], [], set(), {}
    for pos, c in enumerate(raw):
        label = c.get("id", pos)
        missing = next((k for k in ("id", "input", "expected") if k not in c), None)
        if missing:
            problems.append(f"{label}: missing {missing}")
            continue
        if not c["input"].strip():
            problems.append(f"{label}: blank input")
            continue
        if c["id"] in ids:
            problems.append(f"{c['id']}: duplicate id")
            continue
        norm = " ".join(c["input"].lower().split())
        if norm in seen:
            problems.append(f"{c['id']}: duplicate of {seen[norm]}")
            continue
        ids.add(c["id"])
        seen[norm] = c["id"]
        cases.append(c)
    return (cases, problems)
# %% [check]
cases, problems = build_cases(raw)
assert [c["id"] for c in cases] == ["c1", "c3"], cases
assert problems == ["c2: duplicate of c1", "c4: blank input", "c3: duplicate id", "5: missing id"], problems
assert build_cases([]) == ([], [])
assert build_cases([{"id": "a", "input": "x"}])[1] == ["a: missing expected"]
# %% [task] Grade an output
# Write `grade(case, output)` returning `(passed, reason)`. `case["grader"]` is a dict whose `type` is one of: `exact` (the stripped output equals `case["expected"]`), `contains` (every string in
# `grader["values"]` appears in the output, ignoring case), `regex` (`re.search(grader["pattern"], output)` finds a match), `json_equals` (the output parses as JSON and equals `case["expected"]`).
# The reason is `"ok"` when it passes. When it fails use `"mismatch"` for exact, `"missing: <value>"` for the first missing contains value, `"no match"` for regex, `"not json"` or `"different"` for json_equals.
# An unknown type raises `ValueError`.
# %% [starter]
def grade(case, output):
    return (False, "")
# %% [hint]
# One branch per type; return early.
# %% [solution]
import re

def grade(case, output):
    g = case["grader"]
    t = g["type"]
    if t == "exact":
        return (True, "ok") if output.strip() == case["expected"] else (False, "mismatch")
    if t == "contains":
        for v in g["values"]:
            if v.lower() not in output.lower():
                return (False, f"missing: {v}")
        return (True, "ok")
    if t == "regex":
        return (True, "ok") if re.search(g["pattern"], output) else (False, "no match")
    if t == "json_equals":
        try:
            parsed = json.loads(output)
        except ValueError:
            return (False, "not json")
        return (True, "ok") if parsed == case["expected"] else (False, "different")
    raise ValueError(f"unknown grader {t}")
# %% [check]
assert grade({"expected": "refund", "grader": {"type": "exact"}}, "  refund\n") == (True, "ok")
assert grade({"expected": "refund", "grader": {"type": "exact"}}, "Refund") == (False, "mismatch")
cont = {"grader": {"type": "contains", "values": ["30 days", "receipt"]}}
assert grade(cont, "Within 30 DAYS, bring a Receipt.") == (True, "ok")
assert grade(cont, "Within 30 days.") == (False, "missing: receipt")
assert grade({"grader": {"type": "regex", "pattern": r"^\d{4}-\d{2}-\d{2}$"}}, "2026-12-18") == (True, "ok")
assert grade({"grader": {"type": "regex", "pattern": r"^\d{4}-\d{2}-\d{2}$"}}, "yesterday") == (False, "no match")
j = {"expected": {"label": "refund", "urgent": True}, "grader": {"type": "json_equals"}}
assert grade(j, '{"urgent": true, "label": "refund"}') == (True, "ok")
assert grade(j, '{"label": "refund"}') == (False, "different")
assert grade(j, "refund") == (False, "not json")
try:
    grade({"grader": {"type": "vibes"}}, "x")
    raise AssertionError("expected ValueError")
except ValueError:
    pass
