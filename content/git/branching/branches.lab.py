# %% [lab] 30 | Branches are labels
# %%
import nexus_lab

r = nexus_lab.repo()
r.commit("add menu", {"menu.txt": "tea\n"})
r.commit("add prices", {"prices.txt": "tea 20\n"})
r.git("switch -c idli-special")
r.commit("add idli", {"menu.txt": "tea\nidli\n"})
r.graph()
# %%
r.git("switch main")
r.commit("fix price", {"prices.txt": "tea 22\n"})
print(r.graph())
print(r.git("branch -vv"))
# %%
# The files change when you switch: idli is not on main.
r.git("switch idli-special")
print(r.read("menu.txt"))
r.git("switch main")
r.read("menu.txt")
# %% [task] Start a feature
# Write `start_feature(repo, name, message)`. Create a new branch called `name`, switch to it, and make one
# commit with `message` on it. `main` must stay exactly where it was.
# %% [starter]
def start_feature(repo, name, message):
    pass
# %% [hint]
# `git switch -c <name>` creates a branch and switches to it. `repo.commit(message)` makes a commit.
# %% [solution]
def start_feature(repo, name, message):
    repo.git("switch", "-c", name)
    repo.commit(message)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("one")
t.commit("two")
start_feature(t, "idli-special", "add idli")
assert t.git("branch --show-current") == "idli-special", "You should be on the new branch"
assert t.log()[:3] == ["add idli", "two", "one"], t.log()
assert t.log("%s", "main") == ["two", "one"], "main must not have moved"
# %% [task] Tidy up merged branches
# Write `delete_merged(repo)`. You are on `main`. Delete every local branch whose commits are **already in
# `main`**, except `main` itself. Branches with work that is not in `main` must be kept.
# %% [starter]
def delete_merged(repo):
    pass
# %% [hint]
# `git branch --merged main` lists the branches fully merged into main. Use `git branch -d` to delete safely.
# %% [solution]
def delete_merged(repo):
    for name in repo.git("branch", "--merged", "main", "--format=%(refname:short)").splitlines():
        if name != "main":
            repo.git("branch", "-d", name)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("one")
t.git("branch done-1")
t.commit("two")
t.git("branch done-2")
t.git("switch -c wip")
t.commit("unfinished")
t.git("switch main")
delete_merged(t)
assert sorted(t.branches()) == ["main", "wip"], f"Branches left: {t.branches()}"
