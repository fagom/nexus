# %% [task] Harder: Work on one folder
# Write `only_folder(repo, folder)`. Limit the working folder to `folder`, so that other top-level folders disappear
# from disk but stay in the repository.
# %% [starter]
def only_folder(repo, folder):
    pass
# %% [hint]
# `git sparse-checkout set <folder>`.
# %% [solution]
def only_folder(repo, folder):
    repo.git("sparse-checkout", "set", folder)
# %% [check]
import nexus_lab, os
t = nexus_lab.repo()
t.commit("one", {"api/a.txt": "1"})
t.commit("two", {"web/b.txt": "1"})
t.commit("three", {"docs/c.txt": "1"})
only_folder(t, "web")
assert os.path.exists(os.path.join(t.path, "web", "b.txt"))
assert not os.path.exists(os.path.join(t.path, "api")) and not os.path.exists(os.path.join(t.path, "docs"))
assert "api/a.txt" in t.git("ls-tree -r --name-only HEAD").split(), "The files must still be in the repository"
