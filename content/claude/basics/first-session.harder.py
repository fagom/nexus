# %% [task] Harder: Continue the latest session
# Write `continue_session(sessions, cwd)`. `sessions` is a list of dicts with `id`, `cwd` and `updated` (a number,
# bigger is newer). Return the `id` of the most recently updated session whose `cwd` equals the given directory,
# or `None` if there is none. This is what `claude --continue` does.
# %% [starter]
def continue_session(sessions, cwd):
    pass
# %% [hint]
# Filter by cwd, then take the one with the largest `updated`.
# %% [solution]
def continue_session(sessions, cwd):
    here = [s for s in sessions if s["cwd"] == cwd]
    return max(here, key=lambda s: s["updated"])["id"] if here else None
# %% [check]
sessions = [
    {"id": "a", "cwd": "/work/app", "updated": 10},
    {"id": "b", "cwd": "/work/api", "updated": 30},
    {"id": "c", "cwd": "/work/app", "updated": 20},
]
assert continue_session(sessions, "/work/app") == "c"
assert continue_session(sessions, "/work/api") == "b"
assert continue_session(sessions, "/work/none") is None
assert continue_session([], "/work/app") is None
