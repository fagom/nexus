# %% [task] Harder: let the other side win
# Write `take_theirs(repo, branch)`: merge `branch` into the current branch, and where they conflict, take
# the branch's lines. The merge must finish by itself, with a merge commit.
# %% [starter]
def take_theirs(repo, branch):
    pass
# %% [hint]
# The strategy option `-X theirs` resolves conflicting hunks in favour of the branch being merged.
# %% [solution]
def take_theirs(repo, branch):
    repo.git("merge", "-X", "theirs", "-m", f"Merge {branch}", branch)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"menu.txt": "tea\ncoffee\n", "other.txt": "1\n"})
t.git("switch -c spicy")
t.commit("spicy", {"menu.txt": "tea\nmasala chai\n"})
t.git("switch main")
t.commit("sweet", {"menu.txt": "tea\nfilter coffee\n", "other.txt": "2\n"})
take_theirs(t, "spicy")
assert t.read("menu.txt") == "tea\nmasala chai\n", f"The branch's line should win, got {t.read('menu.txt')!r}"
assert t.read("other.txt") == "2\n", "Changes that did not conflict must merge normally"
assert len(t.git("rev-list --parents -n1 HEAD").split()) == 3, "A merge commit is expected"
assert t.status() == []
