# %% [lab] 35 | Share with a remote
# %%
import nexus_lab

origin = nexus_lab.repo(bare=True, name="origin.git")
r = nexus_lab.repo()
r.commit("add menu")
r.git(f"remote add origin {origin.path}")
r.git("push -u origin main")
r.git("branch -vv")
# %%
bob = origin.clone("bob")
bob.commit("bob adds vada")
bob.git("push origin main")
r.git("fetch")
print(r.git("status -sb"))
r.git("log --oneline origin/main")
# %%
r.commit("my own work")
print(r.git("status -sb"))
r.git("push origin main", check=False)
# %% [task] Publish a branch
# Write `publish(repo, url)`. Add a remote called `origin` that points at `url`, push the current branch to it,
# and set it up so that this branch **tracks** `origin/<branch>`.
# %% [starter]
def publish(repo, url):
    pass
# %% [hint]
# `git remote add origin <url>`, then `git push -u origin <branch>`. The `-u` sets the upstream.
# %% [solution]
def publish(repo, url):
    repo.git("remote", "add", "origin", url)
    repo.git("push", "-u", "origin", "main")
# %% [check]
import nexus_lab
o = nexus_lab.repo(bare=True, name="origin.git")
t = nexus_lab.repo()
t.commit("one")
t.commit("two")
publish(t, o.path)
assert o.log("%s", "main") == ["two", "one"], f"The remote has {o.log('%s', 'main')}"
assert t.git("rev-parse --abbrev-ref @{u}") == "origin/main", "The branch should track origin/main"
# %% [task] Catch up without a merge commit
# Write `catch_up(repo)`. A teammate has pushed new commits to `origin/main`, and you have no new commits of
# your own. Bring your `main` up to date, **without** creating a merge commit.
# %% [starter]
def catch_up(repo):
    pass
# %% [hint]
# `git pull --ff-only` fetches and moves your branch forward, and refuses if it would need a merge commit.
# %% [solution]
def catch_up(repo):
    repo.git("pull", "--ff-only")
# %% [check]
import nexus_lab
o = nexus_lab.repo(bare=True, name="origin.git")
t = nexus_lab.repo()
t.commit("one")
t.git(f"remote add origin {o.path}")
t.git("push -u origin main")
bob = o.clone("bob")
bob.commit("bob one")
bob.commit("bob two")
bob.git("push origin main")
catch_up(t)
assert t.log() == ["bob two", "bob one", "one"], t.log()
assert len(t.git("rev-list --parents -n1 HEAD").split()) == 2, "There must be no merge commit"
