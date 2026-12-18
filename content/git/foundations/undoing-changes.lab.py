# %% [lab] 35 | Undo without regret
# %%
import nexus_lab

r = nexus_lab.repo()
r.commit("add menu", {"menu.txt": "tea\n"})
r.write("menu.txt", "tea\noops\n")
r.git("status --short")
# %%
r.git("restore menu.txt")
r.read("menu.txt")
# %%
r.commit("add dosa", {"menu.txt": "tea\ndosa\n"})
r.git("reset --soft HEAD~1")
print(r.log(), r.status())
# %% [task] Discard or unstage
# Write `clean_up(repo, path)`. The file `path` has a **staged** edit and a further **unstaged** edit on top of
# it. Throw away the unstaged edit only: afterwards the file keeps the staged version, and it is still staged.
# %% [starter]
def clean_up(repo, path):
    pass
# %% [hint]
# By default `git restore <path>` copies from the **index**, not from the last commit.
# %% [solution]
def clean_up(repo, path):
    repo.git("restore", path)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"a.txt": "v1\n"})
t.write("a.txt", "v2\n")
t.git("add a.txt")
t.write("a.txt", "v3\n")
clean_up(t, "a.txt")
assert t.read("a.txt") == "v2\n", f"The staged version should remain, got {t.read('a.txt')!r}"
assert t.status() == ["M  a.txt"], f"The file should still be staged, got {t.status()}"
# %% [task] Take back the last commit
# Write `uncommit(repo)`: undo the last commit but keep its changes **staged**, ready to commit again
# (for example with a better message). Nothing may be lost from your files.
# %% [starter]
def uncommit(repo):
    pass
# %% [hint]
# `git reset --soft HEAD~1` moves the branch back and leaves the index alone.
# %% [solution]
def uncommit(repo):
    repo.git("reset", "--soft", "HEAD~1")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"a.txt": "1\n"})
t.commit("oops", {"a.txt": "2\n", "b.txt": "new\n"})
uncommit(t)
assert t.log() == ["start"], f"The last commit should be gone, got {t.log()}"
assert t.status() == ["M  a.txt", "A  b.txt"], f"The changes should be staged, got {t.status()}"
assert t.read("a.txt") == "2\n" and t.read("b.txt") == "new\n", "Your files must keep their content"
