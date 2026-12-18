# %% [task] Harder: the history of one file
# Write `commits_touching(repo, path)`: the subjects (newest first) of the commits that changed `path`.
# Follow the file through renames, so commits made under an older name are included.
# %% [starter]
def commits_touching(repo, path):
    return []
# %% [hint]
# `git log --format=%s -- <path>` stops at a rename. Add `--follow` to keep going.
# %% [solution]
def commits_touching(repo, path):
    return repo.git("log", "--follow", "--format=%s", "--", path).splitlines()
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("add menu", {"menu.txt": "tea\ncoffee\nidli\ndosa\npuri\n", "other.txt": "x"})
t.commit("add vada", {"menu.txt": "tea\ncoffee\nidli\ndosa\npuri\nvada\n"})
t.git("mv menu.txt carte.txt")
t.git("commit -m 'rename menu to carte'")
t.commit("add pongal", {"carte.txt": "tea\ncoffee\nidli\ndosa\npuri\nvada\npongal\n"})
t.commit("touch other", {"other.txt": "y"})
got = commits_touching(t, "carte.txt")
assert got == ["add pongal", "rename menu to carte", "add vada", "add menu"], got
assert commits_touching(t, "other.txt") == ["touch other", "add menu"]
