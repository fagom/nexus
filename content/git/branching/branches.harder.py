# %% [task] Harder: rescue a detached HEAD
# Write `rescue(repo)`. HEAD is detached and has commits that no branch contains. Create a branch called
# `rescued` at the current commit and switch to it, so that nothing is lost.
# %% [starter]
def rescue(repo):
    pass
# %% [hint]
# `git switch -c <name>` creates a branch at HEAD, even when HEAD is detached.
# %% [solution]
def rescue(repo):
    repo.git("switch", "-c", "rescued")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("one")
t.git("switch --detach")
t.commit("detached work")
t.commit("more detached work")
assert t.git("branch --show-current") == "", "The setup should be detached"
rescue(t)
assert t.git("branch --show-current") == "rescued", "You should be on the rescued branch"
assert t.log()[:3] == ["more detached work", "detached work", "one"], t.log()
assert "rescued" in t.branches()
