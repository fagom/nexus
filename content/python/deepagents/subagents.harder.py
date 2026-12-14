# %% [task] Harder: check the report before using it
# Write `accept(report, files)`: a subagent reports lines `"path:line: problem"`. Return the findings as
# `(path, line, problem)` keeping only those whose file exists in `files` (path to text) and whose line
# number is within it.
# %% [starter]
def accept(report, files):
    return [tuple(l.split(":")) for l in report.splitlines()]
# %% [solution]
def accept(report, files):
    out = []
    for row in report.splitlines():
        parts = row.split(":", 2)
        if len(parts) != 3 or not parts[1].strip().isdigit():
            continue
        path, line = parts[0].strip(), int(parts[1])
        if path in files and 1 <= line <= len(files[path].splitlines()):
            out.append((path, line, parts[2].strip()))
    return out
# %% [check]
files = {"a.py": "x\ny\n"}
report = "a.py:2: bad: thing\na.py:9: made up\nb.py:1: no such file\nsummary of my work\na.py:x: odd\n"
assert accept(report, files) == [("a.py", 2, "bad: thing")]
assert accept("none found", files) == []
