# %% [lab] 40 | Read a skill
# %%
skill = """---
name: fix-issue
description: Fix a GitHub issue end to end. Use when asked to fix or resolve an issue.
allowed-tools: Bash(git add *) Bash(git commit *) Read
---
Fix issue $ARGUMENTS and commit the result.
"""
print(skill.split("\n")[1])
# %% [task] Parse a skill
# Write `parse_skill(text, dirname)`. Front matter counts only if the FIRST line is `---`; it ends at the next `---` line and holds
# `key: value` lines. Return a dict with: `name` (the `name` field, or `dirname`), `description` (the field, or the first non-empty
# line of the body when missing), `when_to_use` (field or empty string), `model_invocable` (True unless `disable-model-invocation`
# is true), `user_invocable` (True unless `user-invocable` is false), `allowed_tools` (a list: the field is separated by spaces
# or commas, but a space INSIDE parentheses belongs to the tool, as in `Bash(git add *)`), and `body` (the text after the front matter).
# Booleans accept true, yes, on, 1 and false, no, off, 0.
# %% [starter]
def parse_skill(text, dirname):
    return {}
# %% [hint]
# Tools: `re.findall(r"[^\s,()]+(?:\([^)]*\))?", value)`. A flag: `value.lower() in ("true", "yes", "on", "1")`.
# %% [solution]
import re

def parse_skill(text, dirname):
    lines, meta, body = text.split("\n"), {}, text
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                for line in lines[1:i]:
                    if ":" in line:
                        k, v = line.split(":", 1)
                        meta[k.strip()] = v.strip()
                body = "\n".join(lines[i + 1:]).strip("\n")
                break
    def flag(key, default):
        v = meta.get(key)
        return default if v is None else v.lower() in ("true", "yes", "on", "1")
    first = next((l.strip() for l in body.split("\n") if l.strip()), "")
    return {
        "name": meta.get("name") or dirname,
        "description": meta.get("description") or first,
        "when_to_use": meta.get("when_to_use", ""),
        "model_invocable": not flag("disable-model-invocation", False),
        "user_invocable": flag("user-invocable", True),
        "allowed_tools": re.findall(r"[^\s,()]+(?:\([^)]*\))?", meta.get("allowed-tools", "")),
        "body": body,
    }
# %% [check]
s = parse_skill(skill, "ignored")
assert s["name"] == "fix-issue" and s["description"].startswith("Fix a GitHub issue end to end."), s
assert s["allowed_tools"] == ["Bash(git add *)", "Bash(git commit *)", "Read"], s["allowed_tools"]
assert s["body"] == "Fix issue $ARGUMENTS and commit the result.", repr(s["body"])
assert s["model_invocable"] is True and s["user_invocable"] is True
t = parse_skill("Explain the diff in plain words.\nMore.", "explain")
assert t["name"] == "explain" and t["description"] == "Explain the diff in plain words." and t["allowed_tools"] == [], t
u = parse_skill("---\ndisable-model-invocation: yes\nuser-invocable: off\nallowed-tools: Read, Grep\n---\nbody", "x")
assert u["model_invocable"] is False and u["user_invocable"] is False and u["allowed_tools"] == ["Read", "Grep"], u
late = parse_skill("intro\n---\nname: nope\n---\nbody", "late")
assert late["name"] == "late", "Front matter is read only when --- is the first line"
# %% [task] What Claude sees
# Write `skill_listing(skills, limit=1536)`. `skills` is a list of dicts from `parse_skill`. Return a dict from name to the text that
# stays in context: `description`, a space, `when_to_use`, stripped, cut to `limit` characters. Skills that Claude may not
# invoke itself (`model_invocable` is False) are left out.
# %% [starter]
def skill_listing(skills, limit=1536):
    return {}
# %% [hint]
# `(s["description"] + " " + s["when_to_use"]).strip()[:limit]`.
# %% [solution]
def skill_listing(skills, limit=1536):
    return {s["name"]: (s["description"] + " " + s["when_to_use"]).strip()[:limit]
            for s in skills if s["model_invocable"]}
# %% [check]
a = {"name": "deploy", "description": "Deploy the app.", "when_to_use": "Only when asked.", "model_invocable": False}
b = {"name": "review", "description": "Review a diff.", "when_to_use": "", "model_invocable": True}
c = {"name": "long", "description": "x" * 2000, "when_to_use": "y", "model_invocable": True}
got = skill_listing([a, b, c])
assert list(got) == ["review", "long"], list(got)
assert got["review"] == "Review a diff."
assert len(got["long"]) == 1536 and set(got["long"]) == {"x"}
assert skill_listing([c], limit=10)["long"] == "x" * 10
