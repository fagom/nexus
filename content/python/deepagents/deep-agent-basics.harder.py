# %% [task] Harder: was the job really done?
# Write `verdict(result, required)`: `result` has optional `"todos"` (`{"content", "status"}`) and
# `"files"` (path to text). Return a sorted list of problems: `"open: <content>"` for unfinished todos,
# `"missing: <path>"` and `"empty: <path>"` for required files.
# %% [starter]
def verdict(result, required):
    return []
# %% [solution]
def verdict(result, required):
    problems = [f"open: {t['content']}" for t in result.get("todos", []) if t["status"] != "completed"]
    files = result.get("files", {})
    for path in required:
        if path not in files:
            problems.append(f"missing: {path}")
        elif not files[path].strip():
            problems.append(f"empty: {path}")
    return sorted(problems)
# %% [check]
r = {"todos": [{"content": "test", "status": "in_progress"}, {"content": "plan", "status": "completed"}],
     "files": {"/a.md": "  "}}
assert verdict(r, ["/a.md", "/b.md"]) == ["empty: /a.md", "missing: /b.md", "open: test"]
assert verdict({"files": {"/a.md": "x"}}, ["/a.md"]) == []
