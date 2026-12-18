# %% [lab] 35 | Copy, shelve, rescue
# %%
import nexus_lab

r = nexus_lab.repo()
r.commit("start", {"a.txt": "1"})
r.git("switch -c hotfix-src")
r.commit("fix bug", {"fix.txt": "1"})
r.commit("other work", {"other.txt": "1"})
fix = r.git("rev-parse --short HEAD~1")
r.git("switch main")
r.git(f"cherry-pick {fix}")
print(r.log("%h %s"))
# %%
r.write("a.txt", "2\n")
r.write("draft.txt", "not tracked yet")
r.git("stash -u")
print(r.status(), r.git("stash list"))
r.git("stash pop")
r.status()
# %% [task] Backport a fix
# Write `backport(repo, rev)`. You are on a release branch. Copy the commit `rev`, which is on another
# branch, onto the current branch as a **new commit**, and record the original hash in the message.
# %% [starter]
def backport(repo, rev):
    pass
# %% [hint]
# `git cherry-pick -x <rev>` adds a line "(cherry picked from commit ...)" to the message.
# %% [solution]
def backport(repo, rev):
    repo.git("cherry-pick", "-x", rev)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("release base", {"a.txt": "1"})
t.git("switch -c release")
t.git("switch main")
t.commit("fix the bug", {"fix.txt": "1"})
fix = t.git("rev-parse HEAD")
t.commit("new feature", {"feature.txt": "1"})
t.git("switch release")
backport(t, fix)
assert t.log()[0] == "fix the bug", t.log()
assert "fix.txt" in t.files() and "feature.txt" not in t.files(), t.files()
assert fix in t.git("log -1 --format=%B"), "-x should record the original hash in the message"
assert t.head() != fix[:7], "The copy must be a new commit"
# %% [task] Shelve everything
# Write `shelve(repo)`. Your working folder has an edit to a tracked file **and** a new untracked file. Put both
# on the stash so that the folder is completely clean.
# %% [starter]
def shelve(repo):
    pass
# %% [hint]
# A plain `git stash` skips untracked files. Add `-u`.
# %% [solution]
def shelve(repo):
    repo.git("stash", "-u")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"a.txt": "1\n"})
t.write("a.txt", "2\n")
t.write("new.txt", "n")
shelve(t)
assert t.status() == [], f"The folder should be clean, got {t.status()}"
assert t.read("a.txt") == "1\n"
assert len(t.git("stash list").splitlines()) == 1
t.git("stash pop")
assert t.read("a.txt") == "2\n" and t.read("new.txt") == "n", "Popping should bring both back"
# %% [task] Move the commits
# Write `move_to_branch(repo, name)`. The last commits on `main` have not been pushed and belong on a new branch.
# Create the branch `name` holding them, put `main` back to `origin/main`, and leave `name` checked out.
# %% [starter]
def move_to_branch(repo, name):
    pass
# %% [hint]
# `git branch <name>`, then `git reset --hard origin/main` while on main, then `git switch <name>`.
# %% [solution]
def move_to_branch(repo, name):
    repo.git("branch", name)
    repo.git("reset", "--hard", "origin/main")
    repo.git("switch", name)
# %% [check]
import nexus_lab
o = nexus_lab.repo(bare=True, name="origin.git")
t = nexus_lab.repo()
t.commit("start")
t.git(f"remote add origin {o.path}")
t.git("push -u origin main")
t.commit("start the idli feature", {"idli.txt": "1"})
t.commit("finish the idli feature", {"idli.txt": "2"})
move_to_branch(t, "idli")
assert t.git("branch --show-current") == "idli"
assert t.log("%s", "idli") == ["finish the idli feature", "start the idli feature", "start"], t.log("%s", "idli")
assert t.log("%s", "main") == ["start"], f"main should be back at origin/main, got {t.log('%s', 'main')}"
assert t.status() == []
