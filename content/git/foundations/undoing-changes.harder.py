# %% [task] Harder: cancel a commit from the middle
# Write `revert_commit(repo, rev)`: undo the commit `rev` with a **new** commit. Existing history must stay
# exactly as it is, and the work done by later commits must remain.
# %% [starter]
def revert_commit(repo, rev):
    pass
# %% [hint]
# `git revert --no-edit <rev>` creates the cancelling commit without opening an editor.
# %% [solution]
def revert_commit(repo, rev):
    repo.git("revert", "--no-edit", rev)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("base", {"menu.txt": "tea\n"})
t.commit("add the bad file", {"oops.txt": "mistake\n"})
t.commit("add dosa", {"menu.txt": "tea\ndosa\n"})
bad = t.git("rev-parse HEAD~1")
before = t.log("%H")
revert_commit(t, bad)
after = t.log("%H")
assert after[1:] == before, "Existing commits must stay in the history, with a new one added on top"
assert t.log()[0].startswith("Revert"), f"Expected a revert commit, got {t.log()[0]!r}"
assert "oops.txt" not in t.files(), "The reverted file should be gone"
assert t.read("menu.txt") == "tea\ndosa\n", "Later work must be kept"
