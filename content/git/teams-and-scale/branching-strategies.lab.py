# %% [lab] 40 | Land and release
# %%
import nexus_lab

r = nexus_lab.repo()
r.commit("base", {"base.txt": "1"})
r.git("switch -c feature")
r.commit("f1", {"f1.txt": "1"})
r.commit("f2", {"f2.txt": "1"})
r.git("switch main")
r.git("merge --squash feature")
r.git("commit -m 'Add the feature'")
print(r.graph())
# %% [task] Cut a release
# Write `cut_release(repo, version)`. From `main`, create the branch `release/<version>` and an **annotated** tag
# `v<version>` with the message `Release <version>` on it. Leave `main` checked out.
# %% [starter]
def cut_release(repo, version):
    pass
# %% [hint]
# `git switch -c release/<version>`, `git tag -a v<version> -m "Release <version>"`, then `git switch main`.
# %% [solution]
def cut_release(repo, version):
    repo.git("switch", "-c", f"release/{version}")
    repo.git("tag", "-a", f"v{version}", "-m", f"Release {version}")
    repo.git("switch", "main")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("base", {"base.txt": "1"})
tip = t.git("rev-parse HEAD")
cut_release(t, "1.0")
assert "release/1.0" in t.branches(), t.branches()
assert t.git("cat-file -t v1.0") == "tag", "The tag should be annotated"
assert t.git("rev-parse v1.0^{commit}") == tip
assert t.git("tag -l --format=%(contents:subject) v1.0") == "Release 1.0"
assert t.git("branch --show-current") == "main"
# %% [task] Squash a feature into main
# Write `squash_merge(repo, branch, message)`. From `main`, bring the work of `branch` in as **one** new commit with
# `message`. There must be no merge commit, and the branch itself must be left alone.
# %% [starter]
def squash_merge(repo, branch, message):
    pass
# %% [hint]
# `git merge --squash <branch>` stages the combined change without committing; then `git commit -m <message>`.
# %% [solution]
def squash_merge(repo, branch, message):
    repo.git("merge", "--squash", branch)
    repo.git("commit", "-m", message)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("base", {"base.txt": "1"})
t.git("switch -c feature")
t.commit("wip", {"a.txt": "1"})
t.commit("more", {"b.txt": "1"})
t.git("switch main")
squash_merge(t, "feature", "Add the feature")
assert t.log() == ["Add the feature", "base"], t.log()
assert t.git("rev-list --merges --count HEAD") == "0"
assert sorted(t.files()) == ["a.txt", "b.txt", "base.txt"], t.files()
assert t.log("%s", "feature") == ["more", "wip", "base"], "The branch must not change"
