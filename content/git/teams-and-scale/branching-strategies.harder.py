# %% [task] Harder: Land with a straight line
# Write `land_linear(repo, branch)`. `main` has moved on since `branch` was created. Land the branch's commits on
# `main` **one by one** with no merge commit, so the history is a straight line. End on `main`.
# %% [starter]
def land_linear(repo, branch):
    pass
# %% [hint]
# Rebase the branch onto main first, then switch to main and merge with `--ff-only`.
# %% [solution]
def land_linear(repo, branch):
    repo.git("switch", branch)
    repo.git("rebase", "main")
    repo.git("switch", "main")
    repo.git("merge", "--ff-only", branch)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("base", {"base.txt": "1"})
t.git("switch -c feature")
t.commit("f1", {"f1.txt": "1"})
t.commit("f2", {"f2.txt": "1"})
t.git("switch main")
t.commit("m1", {"m1.txt": "1"})
land_linear(t, "feature")
assert t.log() == ["f2", "f1", "m1", "base"], t.log()
assert t.git("rev-list --merges --count HEAD") == "0"
assert t.git("branch --show-current") == "main"
