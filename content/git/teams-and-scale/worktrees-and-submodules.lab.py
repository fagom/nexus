# %% [lab] 40 | Two folders, two repositories
# %%
import nexus_lab

w = nexus_lab.repo()
w.commit("start")
w.git("branch hotfix")
print(w.git("worktree add ../hotfix-tree hotfix"))
print(w.git("worktree list"))
print(w.git("switch hotfix", check=False))
# %% [task] Add a worktree
# Write `add_worktree(repo, branch, name)`. Create a **new** branch `branch` in a **new worktree** folder called `name`
# next to the repository's folder, and return the folder's path.
# %% [starter]
def add_worktree(repo, branch, name):
    pass
# %% [hint]
# `git worktree add -b <branch> <path>`. The folder next to the repository is `os.path.join(os.path.dirname(repo.path), name)`.
# %% [solution]
def add_worktree(repo, branch, name):
    import os
    path = os.path.join(os.path.dirname(repo.path), name)
    repo.git("worktree", "add", "-b", branch, path)
    return path
# %% [check]
import nexus_lab, os
t = nexus_lab.repo()
t.commit("start", {"a.txt": "1"})
path = add_worktree(t, "hotfix", "hotfix-tree")
assert os.path.isdir(path) and os.path.exists(os.path.join(path, "a.txt")), "The folder should hold a checkout"
other = nexus_lab.Repo(path)
assert other.git("branch --show-current") == "hotfix"
assert t.git("branch --show-current") == "main", "The main folder stays on main"
other.commit("fix", {"fix.txt": "1"})
assert t.log("%s", "hotfix")[0] == "fix", "Both folders share one repository"
assert len(t.git("worktree list").splitlines()) == 2
# %% [task] Add a submodule
# Write `add_submodule(repo, url, path)`. Add the repository at `url` as a submodule at `path`, and commit it with
# the message `Add submodule <path>`. (The sandbox forbids local-path clones unless you allow the `file` protocol: pass
# `-c protocol.file.allow=always` before `submodule`.)
# %% [starter]
def add_submodule(repo, url, path):
    pass
# %% [hint]
# `git -c protocol.file.allow=always submodule add <url> <path>`, then `git commit -m ...`.
# %% [solution]
def add_submodule(repo, url, path):
    repo.git("-c", "protocol.file.allow=always", "submodule", "add", url, path)
    repo.git("commit", "-m", f"Add submodule {path}")
# %% [check]
import nexus_lab
lib = nexus_lab.repo(name="lib")
lib.commit("lib one", {"lib.txt": "1"})
t = nexus_lab.repo(name="app")
t.commit("app one", {"app.txt": "1"})
add_submodule(t, lib.path, "vendor/lib")
assert t.log()[0] == "Add submodule vendor/lib", t.log()
assert t.git("ls-tree HEAD vendor/lib").startswith("160000 commit " + lib.git("rev-parse HEAD")), "The parent should record the exact commit"
assert "vendor/lib" in t.read(".gitmodules")
assert t.read("vendor/lib/lib.txt") == "1"
