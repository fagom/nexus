# %% [lab] 40 | Diagnosis
# %%
report = """Validating plugin manifest: /x/.claude-plugin/plugin.json

✘ Found 2 errors:

  ❯ skills: Invalid string: must start with "./"
  ❯ root: hooks.json must have `hooks` or `modules`

⚠ Found 1 warning:

  ❯ bogus: Unknown field 'bogus'. Claude Code ignores it at load time.

✘ Validation failed"""
print(report.splitlines()[0])
# %% [task] Walk the chain
# Write `diagnose(facts)` for a dict of booleans and return a list of likely problems, in this order, stopping at the first four-step failure: `"marketplace not added"` when `marketplace_added` is false (stop); `"plugin not installed"` when `installed` is false (stop); `"plugin disabled"` when `enabled` is false (stop); `"load error"` when `load_errors` is true (stop).
# Then, if none of those stopped it, add `"session not reloaded"` when `reloaded` is false, and `"original project config also loaded"` when `duplicate_original` is true. A missing key counts as the healthy value (true for the first three, false for `load_errors` and `duplicate_original`, true for `reloaded`).
# %% [starter]
def diagnose(facts):
    return []
# %% [hint]
# `facts.get(key, default)`, and return early at each stop.
# %% [solution]
def diagnose(facts):
    for key, msg in (("marketplace_added", "marketplace not added"), ("installed", "plugin not installed"), ("enabled", "plugin disabled")):
        if not facts.get(key, True):
            return [msg]
    if facts.get("load_errors", False):
        return ["load error"]
    out = []
    if not facts.get("reloaded", True):
        out.append("session not reloaded")
    if facts.get("duplicate_original", False):
        out.append("original project config also loaded")
    return out
# %% [check]
assert diagnose({}) == []
assert diagnose({"marketplace_added": False, "installed": False}) == ["marketplace not added"]
assert diagnose({"installed": False}) == ["plugin not installed"]
assert diagnose({"enabled": False, "load_errors": True}) == ["plugin disabled"]
assert diagnose({"load_errors": True, "reloaded": False}) == ["load error"]
assert diagnose({"reloaded": False, "duplicate_original": True}) == ["session not reloaded", "original project config also loaded"]
# %% [task] Read a validator report
# Write `summarize_report(text)` returning `{"verdict": ..., "errors": [...], "warnings": [...]}`. The verdict is `"failed"` when a line contains `Validation failed`, `"passed with warnings"` when it contains `Validation passed with warnings`, `"passed"` when it contains `Validation passed`, else `"unknown"` (check in that order). `errors` and `warnings` are the texts of the lines that start (after spaces) with `❯` inside the matching section: a section begins at a line starting `✘ Found` (errors) or `⚠ Found` (warnings) and ends at the next blank line followed by a line that is not indented, or at the next section header. Strip the `❯ ` marker.
# %% [starter]
def summarize_report(text):
    return {"verdict": "unknown", "errors": [], "warnings": []}
# %% [hint]
# Track a `section` variable: set it at a header, clear it at a non-indented, non-empty line that is not a header.
# %% [solution]
def summarize_report(text):
    verdict = "unknown"
    for needle, v in (("Validation failed", "failed"), ("Validation passed with warnings", "passed with warnings"), ("Validation passed", "passed")):
        if needle in text:
            verdict = v
            break
    errors, warnings, section = [], [], None
    for line in text.splitlines():
        s = line.strip()
        if line.startswith("✘ Found"):
            section = errors
        elif line.startswith("⚠ Found"):
            section = warnings
        elif s.startswith("❯") and section is not None:
            section.append(s[1:].strip())
        elif s and not line.startswith(" "):
            section = None
    return {"verdict": verdict, "errors": errors, "warnings": warnings}
# %% [check]
r = summarize_report(report)
assert r["verdict"] == "failed", r
assert r["errors"] == ['skills: Invalid string: must start with "./"', "root: hooks.json must have `hooks` or `modules`"], r["errors"]
assert r["warnings"] == ["bogus: Unknown field 'bogus'. Claude Code ignores it at load time."], r["warnings"]
assert summarize_report("✔ Validation passed")["verdict"] == "passed"
assert summarize_report("⚠ Found 1 warning:\n\n  ❯ w\n\n✔ Validation passed with warnings") == {"verdict": "passed with warnings", "errors": [], "warnings": ["w"]}
assert summarize_report("nothing") == {"verdict": "unknown", "errors": [], "warnings": []}
