# %% [task] Harder: fix an older commit
# Write `fix_older_commit(repo, rev, path, text)`: write `text` to `path` and fold it into the older commit `rev`,
# so all commits keep their messages, no `fixup!` commit is left, and `path` belongs to commit `rev`.
# %% [starter]
def fix_older_commit(repo, rev, path, text):
    pass
# %% [hint]
# `git commit --fixup <rev>` makes a marker commit; `git rebase -i --autosquash <rev>~1` folds it in. Set
# `GIT_SEQUENCE_EDITOR=true` so that Git accepts the todo list without opening an editor.
# %% [solution]
def fix_older_commit(repo, rev, path, text):
    repo.write(path, text)
    repo.git("add", path)
    repo.git("commit", "--fixup", rev)
    repo.git("rebase", "-i", "--autosquash", f"{rev}~1", env={"GIT_SEQUENCE_EDITOR": "true"})
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("base", {"base.txt": "1"})
t.commit("add client", {"client.txt": "1"})
older = t.git("rev-parse HEAD")
t.commit("add config", {"config.txt": "1"})
t.commit("add docs", {"docs.txt": "1"})
fix_older_commit(t, older, "client_test.txt", "test\n")
assert t.log() == ["add docs", "add config", "add client", "base"], t.log()
client = t.git("rev-parse HEAD~2")
assert "client_test.txt" in t.git("show --name-only --format= " + client).split(), "The file should be part of the older commit"
assert "client_test.txt" not in t.git("show --name-only --format= HEAD").split(), "It must not be in the newest commit"
assert t.status() == []
