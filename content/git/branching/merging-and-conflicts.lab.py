# %% [lab] 35 | Merge and resolve
# %%
import nexus_lab

r = nexus_lab.repo()
r.commit("start", {"menu.txt": "tea\ncoffee\n"})
r.git("switch -c spicy")
r.commit("add masala chai", {"menu.txt": "tea\nmasala chai\n"})
r.git("switch main")
r.commit("improve coffee", {"menu.txt": "tea\nfilter coffee\n"})
r.git("merge spicy", check=False)
# %%
print(r.status())
r.read("menu.txt")
# %%
r.git("merge --abort")
print(r.status(), r.read("menu.txt"))
# %% [task] Always make a merge commit
# Write `merge_feature(repo, branch)`. You are on `main`, which has nothing new, so a plain merge would only
# move the label. Merge `branch` anyway so that a **merge commit** records the merge, with the message
# `Merge <branch>`.
# %% [starter]
def merge_feature(repo, branch):
    pass
# %% [hint]
# `--no-ff` forces a merge commit. `-m` sets its message.
# %% [solution]
def merge_feature(repo, branch):
    repo.git("merge", "--no-ff", "-m", f"Merge {branch}", branch)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start")
t.git("switch -c idli")
t.commit("add idli")
t.git("switch main")
merge_feature(t, "idli")
assert t.log()[0] == "Merge idli", f"Message was {t.log()[0]!r}"
assert len(t.git("rev-list --parents -n1 HEAD").split()) == 3, "A merge commit has two parents"
# %% [task] Resolve a conflict
# Write `resolve_conflict(repo)`. A merge of `spicy` into `main` has stopped on a conflict in `menu.txt`.
# Make the final file keep **both** new lines (`masala chai` and `filter coffee`), remove the markers, and
# finish the merge so that it is committed.
# %% [starter]
def resolve_conflict(repo):
    pass
# %% [hint]
# Write the final text to `menu.txt`, `git add menu.txt`, then `git commit --no-edit` to finish the merge.
# %% [solution]
def resolve_conflict(repo):
    repo.write("menu.txt", "tea\nmasala chai\nfilter coffee\n")
    repo.git("add", "menu.txt")
    repo.git("commit", "--no-edit")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"menu.txt": "tea\ncoffee\n"})
t.git("switch -c spicy")
t.commit("spicy", {"menu.txt": "tea\nmasala chai\n"})
t.git("switch main")
t.commit("sweet", {"menu.txt": "tea\nfilter coffee\n"})
t.git("merge spicy", check=False)
assert any(s.startswith("UU") for s in t.status()), "The setup should leave a conflict"
resolve_conflict(t)
text = t.read("menu.txt")
assert "<<<<<<<" not in text and ">>>>>>>" not in text and "=======" not in text, "Remove the conflict markers"
assert "masala chai" in text and "filter coffee" in text, f"Keep both lines, got {text!r}"
assert t.status() == [], f"The merge should be finished, status is {t.status()}"
assert len(t.git("rev-list --parents -n1 HEAD").split()) == 3, "The merge should be committed"
