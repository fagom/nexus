# %% [lab] 35 | Branch, push, update, merge
# %%
import nexus_lab

origin = nexus_lab.repo(bare=True, name="origin.git")
r = nexus_lab.repo()
r.commit("add menu")
r.git(f"remote add origin {origin.path}")
r.git("push -u origin main")
r.git("switch -c add-idli")
r.commit("add idli")
r.git("push -u origin add-idli")
origin.git("branch")
# %%
# Meanwhile main moves on, because a teammate merged something.
bob = origin.clone("bob")
bob.commit("bob fixes prices")
bob.git("push origin main")
r.git("fetch")
print(r.git("log --oneline --graph --all"))
# %% [task] Open a feature branch
# Write `open_branch(repo, name, message)`. Create the branch `name` from the current commit, make one commit
# with `message`, and push it to `origin`, tracking it. This is what you do before opening a pull request.
# %% [starter]
def open_branch(repo, name, message):
    pass
# %% [hint]
# `git switch -c`, `repo.commit(message)`, then `git push -u origin <name>`.
# %% [solution]
def open_branch(repo, name, message):
    repo.git("switch", "-c", name)
    repo.commit(message)
    repo.git("push", "-u", "origin", name)
# %% [check]
import nexus_lab
o = nexus_lab.repo(bare=True, name="origin.git")
t = nexus_lab.repo()
t.commit("one")
t.git(f"remote add origin {o.path}")
t.git("push -u origin main")
open_branch(t, "add-idli", "add idli")
assert o.log("%s", "add-idli") == ["add idli", "one"], f"origin has {o.log('%s', 'add-idli')}"
assert o.log("%s", "main") == ["one"], "main on origin must not change"
assert t.git("rev-parse --abbrev-ref @{u}") == "origin/add-idli"
# %% [task] Bring main into your branch
# Write `update_branch(repo)`. You are on a feature branch, and `origin/main` has new commits. Fetch them and
# **merge** `origin/main` into your branch, so the branch contains the new work.
# %% [starter]
def update_branch(repo):
    pass
# %% [hint]
# `git fetch origin`, then `git merge origin/main`. A merge editor is not needed: the helper sets one that accepts the message.
# %% [solution]
def update_branch(repo):
    repo.git("fetch", "origin")
    repo.git("merge", "origin/main")
# %% [check]
import nexus_lab
o = nexus_lab.repo(bare=True, name="origin.git")
t = nexus_lab.repo()
t.commit("one")
t.git(f"remote add origin {o.path}")
t.git("push -u origin main")
t.git("switch -c feature")
t.commit("feature work", {"feature.txt": "f"})
bob = o.clone("bob")
bob.commit("main moved on", {"bob.txt": "b"})
bob.git("push origin main")
update_branch(t)
assert "main moved on" in t.log(), t.log()
assert "feature work" in t.log()
assert len(t.git("rev-list --parents -n1 HEAD").split()) == 3, "The branch should have a merge commit"
