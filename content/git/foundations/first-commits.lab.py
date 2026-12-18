# %% [lab] 30 | The daily loop
# %%
import nexus_lab

r = nexus_lab.repo()
r.write("menu.txt", "tea\n")
r.git("status --short")
# %%
r.git("add menu.txt")
r.git("commit -m 'Add the menu'")
r.write("menu.txt", "tea\ndosa\n")
r.write("notes.md", "todo\n")
r.git("status --short")
# %%
print("unstaged:", r.git("diff --name-only"))
r.git("add menu.txt")
print("staged:  ", r.git("diff --cached --name-only"))
r.git("log --oneline")
# %% [task] Save everything
# Write `save_all(repo, message)`. Commit **all** current work: edited files, deleted files and brand new
# ones. Return the short hash of the new commit.
# %% [starter]
def save_all(repo, message):
    return ""
# %% [hint]
# A plain `git add .` also picks up deletions in modern Git, and `git add -A` does so in every version.
# %% [solution]
def save_all(repo, message):
    repo.git("add", "-A")
    repo.git("commit", "-m", message)
    return repo.git("rev-parse", "--short", "HEAD")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"a.txt": "a1", "b.txt": "b1", "c.txt": "c1"})
t.write("a.txt", "a2")
import os
os.remove(os.path.join(t.path, "b.txt"))
t.write("d.txt", "new")
h = save_all(t, "everything")
assert t.status() == [], f"Nothing should be left over, got {t.status()}"
assert t.log() == ["everything", "start"]
assert h == t.head(), "Return the short hash of the commit you made"
assert sorted(t.files()) == ["a.txt", "c.txt", "d.txt"], t.files()
# %% [task] Staged or not
# Write `where_are_my_changes(repo)`. Return `{"unstaged": [...], "staged": [...]}` with the sorted paths
# of files that have unstaged changes and files that have staged changes (a file can be in both).
# %% [starter]
def where_are_my_changes(repo):
    return {"unstaged": [], "staged": []}
# %% [hint]
# `git diff --name-only` is the unstaged side; add `--cached` for the staged side.
# %% [solution]
def where_are_my_changes(repo):
    def names(*extra):
        return sorted(repo.git("diff", "--name-only", *extra).splitlines())
    return {"unstaged": names(), "staged": names("--cached")}
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"a.txt": "1", "b.txt": "1", "c.txt": "1"})
t.write("a.txt", "2")
t.git("add a.txt")
t.write("a.txt", "3")
t.write("b.txt", "2")
t.write("c.txt", "2")
t.git("add c.txt")
got = where_are_my_changes(t)
assert got == {"unstaged": ["a.txt", "b.txt"], "staged": ["a.txt", "c.txt"]}, got
