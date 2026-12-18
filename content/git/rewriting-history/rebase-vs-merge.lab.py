# %% [lab] 40 | Replay your commits
# %%
import nexus_lab

r = nexus_lab.repo()
r.commit("base", {"base.txt": "1"})
r.git("switch -c feature")
r.commit("f1", {"f1.txt": "1"})
r.commit("f2", {"f2.txt": "1"})
r.git("switch main")
r.commit("m1", {"m1.txt": "1"})
print(r.graph())
# %%
r.git("switch feature")
r.git("rebase main")
print(r.graph())
# %%
# The commits have the same subjects but new hashes. The old ones are still in the reflog.
r.git("reflog -6")
# %% [task] Rebase onto main
# Write `rebase_onto_main(repo)`. You are on `feature`, which branched from `main`, and `main` has moved on.
# Replay the feature's commits on top of `main` so that the history is a straight line.
# %% [starter]
def rebase_onto_main(repo):
    pass
# %% [hint]
# `git rebase main` run while on the feature branch.
# %% [solution]
def rebase_onto_main(repo):
    repo.git("rebase", "main")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("base", {"base.txt": "1"})
t.git("switch -c feature")
t.commit("f1", {"f1.txt": "1"})
t.commit("f2", {"f2.txt": "1"})
t.git("switch main")
t.commit("m1", {"m1.txt": "1"})
t.git("switch feature")
rebase_onto_main(t)
assert t.log() == ["f2", "f1", "m1", "base"], t.log()
assert t.git("rev-list --merges --count HEAD") == "0", "A rebase leaves no merge commit"
assert t.git("merge-base main feature") == t.git("rev-parse main"), "The feature should now start at main's tip"
# %% [task] Resolve a rebase conflict
# Write `finish_rebase(repo)`. A `git rebase main` of the branch `spicy` has stopped on a conflict in
# `menu.txt`. Make the final file keep **both** lines (`masala chai` and `filter coffee`), and finish the rebase.
# %% [starter]
def finish_rebase(repo):
    pass
# %% [hint]
# Write the final text, `git add menu.txt`, then `git rebase --continue`.
# %% [solution]
def finish_rebase(repo):
    repo.write("menu.txt", "tea\nmasala chai\nfilter coffee\n")
    repo.git("add", "menu.txt")
    repo.git("rebase", "--continue")
# %% [check]
import nexus_lab, os
t = nexus_lab.repo()
t.commit("start", {"menu.txt": "tea\ncoffee\n"})
t.git("switch -c spicy")
t.commit("spicy", {"menu.txt": "tea\nmasala chai\n"})
t.git("switch main")
t.commit("sweet", {"menu.txt": "tea\nfilter coffee\n"})
t.git("switch spicy")
t.git("rebase main", check=False)
assert any(s.startswith("UU") for s in t.status()), "The setup should stop on a conflict"
finish_rebase(t)
assert t.git("branch --show-current") == "spicy", "The rebase should be finished and you back on spicy"
assert t.log() == ["spicy", "sweet", "start"], t.log()
text = t.read("menu.txt")
assert "<<<<<<<" not in text and "masala chai" in text and "filter coffee" in text, text
assert not os.path.exists(os.path.join(t.path, ".git", "rebase-merge")), "No rebase should be in progress"
