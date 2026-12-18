# %% [task] Harder: what changed between two snapshots
# Write `changed_files(repo, old, new)`: the sorted paths whose content differs between commits `old` and
# `new`. Added and deleted files count. Identical files are left out. Do not touch the working folder.
# %% [starter]
def changed_files(repo, old, new):
    return []
# %% [hint]
# Git computes this by comparing two trees: `git diff --name-only <old> <new>`.
# %% [solution]
def changed_files(repo, old, new):
    return sorted(repo.git("diff", "--name-only", old, new).splitlines())
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("one", {"a.txt": "1", "b.txt": "1", "c.txt": "1"})
t.commit("two", {"a.txt": "2", "d.txt": "new"})
t.git("rm c.txt")
t.git("commit -m three")
assert changed_files(t, "HEAD~2", "HEAD") == ["a.txt", "c.txt", "d.txt"], changed_files(t, "HEAD~2", "HEAD")
assert changed_files(t, "HEAD~1", "HEAD") == ["c.txt"]
assert changed_files(t, "HEAD", "HEAD") == [], "Identical snapshots have no differences"
assert t.status() == [], "The working folder must stay untouched"
