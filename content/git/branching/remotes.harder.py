# %% [task] Harder: how far apart are we?
# Write `ahead_behind(repo)`: return `(ahead, behind)`, the number of commits your branch has that its upstream
# lacks, and the number the upstream has that you lack. Your knowledge of the remote may be stale.
# %% [starter]
def ahead_behind(repo):
    return (0, 0)
# %% [hint]
# Fetch first. Then `git rev-list --left-right --count HEAD...@{u}` prints two numbers.
# %% [solution]
def ahead_behind(repo):
    repo.git("fetch")
    ahead, behind = repo.git("rev-list", "--left-right", "--count", "HEAD...@{u}").split()
    return (int(ahead), int(behind))
# %% [check]
import nexus_lab
o = nexus_lab.repo(bare=True, name="origin.git")
t = nexus_lab.repo()
t.commit("one")
t.git(f"remote add origin {o.path}")
t.git("push -u origin main")
bob = o.clone("bob")
bob.commit("bob one", {"bob.txt": "1"})
bob.git("push origin main")
t.commit("mine one", {"m1.txt": "1"})
t.commit("mine two", {"m2.txt": "1"})
assert ahead_behind(t) == (2, 1), ahead_behind(t)
t.git("pull --no-rebase --no-edit")
assert ahead_behind(t) == (3, 0), ahead_behind(t)
