# %% [task] Harder: squash and merge
# Write `squash_merge(repo, branch, message)`: you are on `main`. Land `branch` as ONE new commit on `main`
# with `message` and a single parent. The branch's own commits must not be part of main's history.
# %% [starter]
def squash_merge(repo, branch, message):
    pass
# %% [hint]
# `git merge --squash <branch>` stages the combined changes without committing; then `git commit -m`.
# %% [solution]
def squash_merge(repo, branch, message):
    repo.git("merge", "--squash", branch)
    repo.git("commit", "-m", message)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"menu.txt": "tea\n"})
t.git("switch -c add-idli")
t.commit("wip idli", {"idli.txt": "1\n"})
t.commit("fix typo", {"idli.txt": "2\n"})
t.commit("address review", {"menu.txt": "tea\nidli\n"})
t.git("switch main")
squash_merge(t, "add-idli", "Add idli (#7)")
assert t.log() == ["Add idli (#7)", "start"], f"main should have one new commit, got {t.log()}"
assert len(t.git("rev-list --parents -n1 HEAD").split()) == 2, "A squash commit has one parent"
assert t.read("idli.txt") == "2\n" and t.read("menu.txt") == "tea\nidli\n", "All the branch's changes must be included"
assert "add-idli" not in t.git("branch --merged").split(), "Git cannot tell a squashed branch was merged"
