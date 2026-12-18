# %% [lab] 45 | Cases and triggers
# %%
import json, re
ALLOWED = {"schema_version", "name", "description", "tags", "plugins", "runs", "expected_outcome", "model", "max_turns", "timeout_seconds",
           "allowed_tools", "disallowed_tools", "artifact_publish", "growthbook_overrides", "append_system_prompt", "env"}
GRADER_TYPES = ("regex", "tool_order", "tool_used", "file_exists", "llm", "baseline")
trace = [{"tool": "Read", "input": {"file_path": "a.py"}}, {"tool": "Skill", "input": {"skill": "demo-tools:review"}}, {"tool": "Grep", "input": {"pattern": "x"}}]
print(len(trace))
# %% [task] Check a case
# Write `check_case(front, graders)` returning a list of error strings, in this order: one `unknown frontmatter key "<k>"` per key of `front` not in `ALLOWED` (in the order given); `"runs: must be 1-50"`, `"max_turns: must be 1-200"`, `"timeout_seconds: must be 1-3600"` for out-of-range integers that are present;
# `"env: keys must start with EVAL_"` when any env key does not; `"graders: required"` when `graders` is empty; then `"graders.<i>.type: invalid"` for each grader whose `type` is not in `GRADER_TYPES`.
# %% [starter]
def check_case(front, graders):
    return []
# %% [hint]
# Handle the ranges with a small table of `(key, low, high)`.
# %% [solution]
def check_case(front, graders):
    errors = [f'unknown frontmatter key "{k}"' for k in front if k not in ALLOWED]
    for key, lo, hi in (("runs", 1, 50), ("max_turns", 1, 200), ("timeout_seconds", 1, 3600)):
        if key in front and not (isinstance(front[key], int) and lo <= front[key] <= hi):
            errors.append(f"{key}: must be {lo}-{hi}")
    if any(not str(k).startswith("EVAL_") for k in front.get("env", {})):
        errors.append("env: keys must start with EVAL_")
    if not graders:
        errors.append("graders: required")
    errors += [f"graders.{i}.type: invalid" for i, g in enumerate(graders) if g.get("type") not in GRADER_TYPES]
    return errors
# %% [check]
ok = {"max_turns": 5, "allowed_tools": ["Read", "Skill"], "runs": 3}
assert check_case(ok, [{"type": "tool_used", "tool": "Skill"}]) == []
assert check_case({"bogus_key": 1}, [{"type": "regex"}]) == ['unknown frontmatter key "bogus_key"']
assert check_case(ok, []) == ["graders: required"]
assert check_case(ok, [{"type": "nonsense"}, {"type": "llm"}]) == ["graders.0.type: invalid"]
e = check_case({"runs": 0, "max_turns": 500, "timeout_seconds": 9999, "env": {"HOME": "x", "EVAL_A": "1"}}, [{"type": "regex"}])
assert e == ["runs: must be 1-50", "max_turns: must be 1-200", "timeout_seconds: must be 1-3600", "env: keys must start with EVAL_"], e
assert check_case({"runs": "3"}, [{"type": "regex"}]) == ["runs: must be 1-50"]
# %% [task] Did the skill fire
# Write `skill_fired(trace, skill, min=1, max=None)`. Count the trace entries whose `tool` is `Skill` and whose input, written with `json.dumps`, matches the regular expression `"skill"\s*:\s*"(?:[\w-]+:)?<skill>"` (the skill name may be bare or prefixed with a plugin name and a colon; escape the name). Return true when the count is at least `min` and, when `max` is not `None`, at most `max`.
# %% [starter]
def skill_fired(trace, skill, min=1, max=None):
    return False
# %% [hint]
# `re.escape(skill)` and `re.search` on `json.dumps(entry["input"])`.
# %% [solution]
def skill_fired(trace, skill, min=1, max=None):
    pat = re.compile(r'"skill"\s*:\s*"(?:[\w-]+:)?' + re.escape(skill) + '"')
    n = sum(1 for t in trace if t.get("tool") == "Skill" and pat.search(json.dumps(t.get("input", {}))))
    return n >= min and (max is None or n <= max)
# %% [check]
assert skill_fired(trace, "review") and not skill_fired(trace, "ship")
assert skill_fired([{"tool": "Skill", "input": {"skill": "review"}}], "review"), "bare name matches"
assert not skill_fired([{"tool": "Skill", "input": {"skill": "review-pr"}}], "review"), "a longer name must not match"
assert not skill_fired([{"tool": "Read", "input": {"skill": "review"}}], "review"), "only the Skill tool counts"
assert skill_fired([], "review", min=0, max=0) and not skill_fired(trace, "review", min=0, max=0)
assert skill_fired(trace * 2, "review", min=2) and not skill_fired(trace * 2, "review", max=1)
