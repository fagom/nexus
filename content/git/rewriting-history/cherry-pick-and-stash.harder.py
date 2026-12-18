# %% [task] Harder: copy a range of commits
# Write `backport_range(repo, first, last)`: you are on a release branch. Copy the commits from `first` to `last`
# inclusive (`first` is the older one), in order, onto the current branch.
# %% [starter]
def backport_range(repo, first, last):
    pass
# %% [hint]
# `first^..last` is the range that includes `first`. Pass it to `git cherry-pick`.
# %% [solution]
def backport_range(repo, first, last):
    repo.git("cherry-pick", f"{first}^..{last}")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("release base", {"a.txt": "1"})
t.git("switch -c release")
t.git("switch main")
t.commit("unrelated", {"u.txt": "1"})
t.commit("fix part 1", {"p1.txt": "1"})
first = t.git("rev-parse HEAD")
t.commit("fix part 2", {"p2.txt": "1"})
last = t.git("rev-parse HEAD")
t.commit("later feature", {"later.txt": "1"})
t.git("switch release")
backport_range(t, first, last)
assert t.log() == ["fix part 2", "fix part 1", "release base"], t.log()
assert sorted(t.files()) == ["a.txt", "p1.txt", "p2.txt"], t.files()
