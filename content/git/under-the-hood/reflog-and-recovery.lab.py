# %% [lab] 35 | The undo that remembers
# %%
import nexus_lab

r = nexus_lab.repo()
for message in ["one", "two", "three"]:
    r.commit(message)
r.git("switch -c feature")
r.commit("feature work")
r.git("switch main")
r.git("branch -D feature")
r.git("reflog")
# %%
r.git("reset --hard HEAD~2")
print(r.log())
r.git("reflog -3")
# %% [task] Undo a hard reset
# Write `undo_reset(repo)`. A `git reset --hard HEAD~2` has just thrown away two commits. Put the branch back where
# it was before the reset, with the files restored.
# %% [starter]
def undo_reset(repo):
    pass
# %% [hint]
# `HEAD@{1}` is where HEAD was before its latest move. `git reset --hard HEAD@{1}` goes back there.
# %% [solution]
def undo_reset(repo):
    repo.git("reset", "--hard", "HEAD@{1}")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
for m in ["one", "two", "three"]:
    t.commit(m, {f"{m}.txt": m})
t.git("reset --hard HEAD~2")
assert t.log() == ["one"]
undo_reset(t)
assert t.log() == ["three", "two", "one"], t.log()
assert sorted(t.files()) == ["one.txt", "three.txt", "two.txt"], t.files()
assert t.status() == []
# %% [task] Rescue a deleted branch
# Write `rescue_branch(repo, name)`. The branch `name` was deleted with `git branch -D`, and you are on `main`.
# Recreate it at the last commit it pointed to.
# %% [starter]
def rescue_branch(repo, name):
    pass
# %% [hint]
# `git reflog` has an entry "checkout: moving from <name> to ..." and the entry just before it shows the tip.
# Parse `git log -g --format=%H%x09%gs`, or search the reflog for the commit message.
# %% [solution]
def rescue_branch(repo, name):
    lines = [l.split("\t", 1) for l in repo.git("log", "-g", "--format=%H%x09%gs").splitlines()]
    for i, (_, subject) in enumerate(lines):
        if subject.startswith(f"checkout: moving from {name} to"):
            repo.git("branch", name, lines[i + 1][0])
            return
    raise ValueError(f"no trace of {name}")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("one")
t.git("switch -c feature")
t.commit("feature 1", {"f1.txt": "1"})
t.commit("feature 2", {"f2.txt": "1"})
tip = t.git("rev-parse HEAD")
t.git("switch main")
t.commit("main two")
t.git("branch -D feature")
assert "feature" not in t.branches()
rescue_branch(t, "feature")
assert t.git("rev-parse feature") == tip, "The branch should point at the commit it had"
assert t.log("%s", "feature") == ["feature 2", "feature 1", "one"]
