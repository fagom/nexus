# %% [lab] 30 | See the three places
# %%
import nexus_lab

r = nexus_lab.repo()
r.commit("add menu", {"menu.txt": "tea\n", "prices.txt": "tea 20\n"})
r.git("log --stat --format=%s")
# %%
# A commit is an object with a tree (the snapshot), a parent, an author and a message.
r.git("cat-file -p HEAD")
# %%
# Edit two files, stage only one, and look at the three places.
r.write("menu.txt", "tea\ndosa\n")
r.write("prices.txt", "tea 20\ndosa 60\n")
r.git("add menu.txt")
r.git("status --short")
# %% [task] Commit only part of your work
# Write `commit_only(repo, path, message)`. Two files have changed. Stage and commit **only** `path`, so that
# the other change stays in your working folder, uncommitted.
# %% [starter]
def commit_only(repo, path, message):
    pass
# %% [hint]
# `git add <path>` stages one file. `git commit -m` records only what is staged.
# %% [solution]
def commit_only(repo, path, message):
    repo.git("add", path)
    repo.git("commit", "-m", message)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"a.txt": "a1\n", "b.txt": "b1\n"})
t.write("a.txt", "a2\n")
t.write("b.txt", "b2\n")
commit_only(t, "a.txt", "update a")
assert t.log() == ["update a", "start"], f"Expected a new commit 'update a', got {t.log()}"
assert t.git("show HEAD:a.txt") == "a2", "The commit should contain the new a.txt"
assert t.git("show HEAD:b.txt") == "b1", "b.txt must not be in the commit"
assert t.status() == [" M b.txt"], f"b.txt should still be an uncommitted change, got {t.status()}"
# %% [task] Read an old snapshot
# Write `snapshot(repo, rev)`: return a dictionary `{path: text}` of every file as it was in commit `rev`
# (for example `"HEAD~1"`). Do not change your working folder.
# %% [starter]
def snapshot(repo, rev):
    return {}
# %% [hint]
# `git ls-tree -r --name-only <rev>` lists the files, and `git show <rev>:<path>` prints one.
# %% [solution]
def snapshot(repo, rev):
    names = repo.git("ls-tree", "-r", "--name-only", rev).splitlines()
    return {name: repo.git("show", f"{rev}:{name}") for name in names}
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("one", {"a.txt": "a1", "b.txt": "b1"})
t.commit("two", {"a.txt": "a2"})
t.git("rm b.txt")
t.git("commit -m three")
assert snapshot(t, "HEAD~2") == {"a.txt": "a1", "b.txt": "b1"}, snapshot(t, "HEAD~2")
assert snapshot(t, "HEAD~1") == {"a.txt": "a2", "b.txt": "b1"}, "Unchanged files are part of every snapshot"
assert snapshot(t, "HEAD") == {"a.txt": "a2"}, "A deleted file is absent from later snapshots"
assert t.files() == ["a.txt"], "Reading history must not touch the working folder"
