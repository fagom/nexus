# %% [task] Harder: Files created
# Write `file_exists_grader(created, pattern, exists=True)`. `created` is the list of paths created during the run (files that already existed do not count). `pattern` is a glob matched with `fnmatch.fnmatch`. Return `(passed, reason)`. With `exists` true it passes when at least one created path matches, with the reason `"matched <path>"` naming the first match; otherwise it fails with `"no file matches <pattern>"`.
# With `exists` false it passes when none match, with the reason `"none created"`; otherwise it fails with `"unexpected <path>"` naming the first match.
# %% [starter]
def file_exists_grader(created, pattern, exists=True):
    return (False, "")
# %% [hint]
# `matches = [p for p in created if fnmatch.fnmatch(p, pattern)]`.
# %% [solution]
def file_exists_grader(created, pattern, exists=True):
    matches = [p for p in created if fnmatch.fnmatch(p, pattern)]
    if exists:
        return (True, f"matched {matches[0]}") if matches else (False, f"no file matches {pattern}")
    return (False, f"unexpected {matches[0]}") if matches else (True, "none created")
# %% [check]
created = ["out/report.md", "out/data.json", "notes.md"]
assert file_exists_grader(created, "out/*.md") == (True, "matched out/report.md")
assert file_exists_grader(created, "*.csv") == (False, "no file matches *.csv")
assert file_exists_grader(created, "*.csv", exists=False) == (True, "none created")
assert file_exists_grader(created, "notes.*", exists=False) == (False, "unexpected notes.md")
assert file_exists_grader([], "*") == (False, "no file matches *")
