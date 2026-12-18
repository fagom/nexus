# %% [task] Harder: find a lost commit by its message
# Write `recover_commit(repo, message)`: a commit with the subject `message` was made, then thrown away by a reset,
# and other commits have been made since. Find it in the reflog and create a branch called `recovered` at it.
# %% [starter]
def recover_commit(repo, message):
    pass
# %% [hint]
# `git log -g --format=%H%x09%s` lists the commit hash and subject of every reflog entry. Take the first whose subject
# is `message`, then `git branch recovered <hash>`.
# %% [solution]
def recover_commit(repo, message):
    for line in repo.git("log", "-g", "--format=%H%x09%s").splitlines():
        sha, _, subject = line.partition("\t")
        if subject == message:
            repo.git("branch", "recovered", sha)
            return
    raise ValueError(f"no commit called {message!r} in the reflog")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("base", {"base.txt": "1"})
t.commit("add retry config", {"retry.txt": "1"})
lost = t.git("rev-parse HEAD")
t.commit("add timeout", {"timeout.txt": "1"})
t.git("reset --hard HEAD~2")
t.commit("different work", {"other.txt": "1"})
assert "add retry config" not in t.log()
recover_commit(t, "add retry config")
assert t.git("rev-parse recovered") == lost, "The branch should point at the lost commit"
assert t.log("%s", "recovered") == ["add retry config", "base"], t.log("%s", "recovered")
assert t.log() == ["different work", "base"], "main must not change"
