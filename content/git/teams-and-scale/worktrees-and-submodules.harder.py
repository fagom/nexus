# %% [task] Harder: Move a submodule forward
# Write `bump_submodule(repo, path)`. The repository the submodule came from has new commits. Update the submodule at
# `path` to the newest commit of its remote branch, and commit the new pointer with the message `Update <path>`.
# %% [starter]
def bump_submodule(repo, path):
    pass
# %% [hint]
# `git -c protocol.file.allow=always submodule update --remote <path>`, then `git add <path>` and commit.
# %% [solution]
def bump_submodule(repo, path):
    repo.git("-c", "protocol.file.allow=always", "submodule", "update", "--remote", path)
    repo.git("add", path)
    repo.git("commit", "-m", f"Update {path}")
# %% [check]
import nexus_lab
lib = nexus_lab.repo(name="lib")
lib.commit("lib one", {"lib.txt": "1"})
t = nexus_lab.repo(name="app")
t.commit("app one", {"app.txt": "1"})
t.git("-c", "protocol.file.allow=always", "submodule", "add", lib.path, "vendor/lib")
t.git("commit", "-m", "Add submodule vendor/lib")
lib.commit("lib two", {"lib.txt": "2"})
new = lib.git("rev-parse HEAD")
bump_submodule(t, "vendor/lib")
assert t.git("ls-tree HEAD vendor/lib").startswith("160000 commit " + new), "The pointer should name the newest commit"
assert t.log()[0] == "Update vendor/lib"
assert t.status() == []
