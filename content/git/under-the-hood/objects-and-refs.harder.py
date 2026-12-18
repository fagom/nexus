# %% [task] Harder: a commit with no commit command
# Write `build_commit(repo, name, text, message)`: create a commit on the current branch that adds one file `name`
# with `text`, using only plumbing: `hash-object -w`, `update-index --add --cacheinfo`, `write-tree`, `commit-tree`
# and `update-ref`. The new commit's parent must be the current commit, and the branch must move to it.
# %% [starter]
def build_commit(repo, name, text, message):
    pass
# %% [hint]
# `commit-tree <tree> -p <parent> -m <message>` prints the new commit hash. Then
# `update-ref refs/heads/<branch> <commit>` moves the branch.
# %% [solution]
def build_commit(repo, name, text, message):
    blob = repo.git("hash-object", "-w", "--stdin", input=text)
    repo.git("update-index", "--add", "--cacheinfo", f"100644,{blob},{name}")
    tree = repo.git("write-tree")
    parent = repo.git("rev-parse", "HEAD")
    branch = repo.git("symbolic-ref", "HEAD")
    commit = repo.git("commit-tree", tree, "-p", parent, "-m", message)
    repo.git("update-ref", branch, commit)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"a.txt": "a\n"})
before = t.git("rev-parse HEAD")
build_commit(t, "menu.txt", "tea\n", "made by hand")
assert t.log() == ["made by hand", "start"], t.log()
assert t.git("rev-parse HEAD~1") == before, "The parent must be the earlier commit"
assert t.git("show HEAD:menu.txt") == "tea", "The commit should contain the new file"
assert t.git("show HEAD:a.txt") == "a", "The earlier file must still be in the snapshot"
assert t.git("cat-file -t HEAD") == "commit"
