# %% [lab] 40 | Smaller checkouts, cleaner history
# %%
import nexus_lab

big = nexus_lab.repo(name="big")
for i in range(1, 5):
    big.commit(f"c{i}", {f"d{i % 2}/f{i}.txt": "x"})
print(big.log())
# %% [task] Shallow clone
# Write `shallow_clone(origin, name, depth)`. Clone the repository `origin` (a `Repo`) into a sibling folder called
# `name` with only the newest `depth` commits of history, and return the new folder's path. Use a `file://` URL,
# because Git ignores `--depth` for plain local paths.
# %% [starter]
def shallow_clone(origin, name, depth):
    pass
# %% [hint]
# `git clone --depth <n> file://<path> <target>`, with the target next to the origin folder.
# %% [solution]
def shallow_clone(origin, name, depth):
    import os
    target = os.path.join(os.path.dirname(origin.path), name)
    origin.git("clone", "--quiet", "--depth", str(depth), f"file://{origin.path}", target)
    return target
# %% [check]
import nexus_lab
o = nexus_lab.repo(name="big")
for i in range(1, 6):
    o.commit(f"c{i}", {"a.txt": str(i)})
path = shallow_clone(o, "shallow", 2)
c = nexus_lab.Repo(path)
assert c.git("rev-list --count HEAD") == "2", c.git("rev-list --count HEAD")
assert c.git("rev-parse --is-shallow-repository") == "true"
assert c.log() == ["c5", "c4"]
# %% [task] Scrub a file from history
# Write `scrub_file(repo, path)`. A file holding a secret was committed in the past. Remove `path` from **every**
# commit on every branch, keeping the other commits and their messages. Then remove what the rewrite leaves behind,
# so that the old commits cannot be found any more: the `refs/original` backup, the reflogs and the unreferenced objects.
# %% [starter]
def scrub_file(repo, path):
    pass
# %% [hint]
# `git filter-branch -f --index-filter "git rm --cached --ignore-unmatch -q <path>" -- --all` (set
# `FILTER_BRANCH_SQUELCH_WARNING=1`). Then delete each ref under `refs/original`, run `git reflog expire --expire=now --all`
# and `git gc --prune=now`.
# %% [solution]
def scrub_file(repo, path):
    repo.git("filter-branch", "-f", "--index-filter",
             f"git rm --cached --ignore-unmatch -q {path}", "--", "--all",
             env={"FILTER_BRANCH_SQUELCH_WARNING": "1"})
    for ref in repo.git("for-each-ref", "--format=%(refname)", "refs/original").splitlines():
        repo.git("update-ref", "-d", ref)
    repo.git("reflog", "expire", "--expire=now", "--all")
    repo.git("gc", "--prune=now", "--quiet")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"a.txt": "1"})
t.commit("add config", {"config.txt": "password=hunter2\n"})
t.commit("more", {"b.txt": "1"})
old = t.git("rev-parse HEAD~1")
scrub_file(t, "config.txt")
assert t.log() == ["more", "add config", "start"], t.log()
assert "config.txt" not in t.files()
assert "hunter2" not in t.git("log --all -p"), "The secret is still in some commit"
assert t.git("for-each-ref refs/original") == "", "Delete the backup refs"
assert t.git("cat-file -t " + old, check=False) != "commit", "The old commit should be gone"
