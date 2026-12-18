# %% [lab] 40 | Tidy before you share
# %%
import nexus_lab

r = nexus_lab.repo()
r.commit("add menu", {"menu.txt": "tea\n"})
for message in ["wip", "fix typo", "add dosa", "wip 2"]:
    r.commit(message)
r.git("log --oneline")
# %%
# `rebase_interactive` replaces the editor: it gives you the todo lines and takes the lines you want back.
def todo(lines):
    print("\n".join(lines))
    return lines
r.rebase_interactive("HEAD~4", todo)
r.git("log --oneline")
# %%
# Edit the todo: fold "fix typo" into "wip" with fixup, and keep the others.
r.rebase_interactive("HEAD~4", lambda lines: [lines[0], "fixup " + lines[1].split(" ", 1)[1], *lines[2:]])
r.git("log --oneline")
# %% [task] Fix the last commit
# Write `fix_last_commit(repo, path, text)`. Write `text` to the file `path`, and add it to the **last commit**
# without creating a new commit and without changing its message.
# %% [starter]
def fix_last_commit(repo, path, text):
    pass
# %% [hint]
# Stage the file, then `git commit --amend --no-edit`.
# %% [solution]
def fix_last_commit(repo, path, text):
    repo.write(path, text)
    repo.git("add", path)
    repo.git("commit", "--amend", "--no-edit")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start")
t.commit("add the report", {"report.txt": "draft\n"})
before = t.log()
old = t.head()
fix_last_commit(t, "chart.txt", "forgot me\n")
assert t.log() == before, f"The history should look the same, got {t.log()}"
assert t.head() != old, "Amend creates a new commit with a new hash"
assert "chart.txt" in t.files(), "The forgotten file should be part of the last commit"
assert t.git("show --stat --format=%s HEAD").splitlines()[0] == "add the report"
# %% [task] Squash into one commit
# Write `squash_last(repo, n, message)`. Combine the last `n` commits into **one** commit with `message`. All of
# their changes must be kept, and the commits before them must not change.
# %% [starter]
def squash_last(repo, n, message):
    pass
# %% [hint]
# `git reset --soft HEAD~n` keeps everything staged, then one `git commit -m` makes the single commit.
# Or use `repo.rebase_interactive` and mark each later commit `squash` or `fixup`.
# %% [solution]
def squash_last(repo, n, message):
    repo.git("reset", "--soft", f"HEAD~{n}")
    repo.git("commit", "-m", message)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("base", {"base.txt": "1\n"})
t.commit("wip 1", {"a.txt": "1\n"})
t.commit("wip 2", {"a.txt": "2\n", "b.txt": "1\n"})
t.commit("wip 3", {"c.txt": "1\n"})
squash_last(t, 3, "Add the feature")
assert t.log() == ["Add the feature", "base"], t.log()
assert sorted(t.files()) == ["a.txt", "b.txt", "base.txt", "c.txt"], t.files()
assert t.read("a.txt") == "2\n", "The later edit must win"
# %% [task] Reorder, drop and reword
# Write `tidy(repo)`. The last four commits are, oldest first: `wip`, `add dosa`, `debug print`, `add idli`.
# Make the history read, oldest first: `add idli`, `add dosa`, with the `wip` and `debug print` commits removed.
# The files of the commits you keep must remain.
# %% [starter]
def tidy(repo):
    pass
# %% [hint]
# In the todo list, put the `add idli` line before `add dosa`, and change `pick` to `drop` for the other two.
# Reordering commits that touch different files never conflicts.
# %% [solution]
def tidy(repo):
    def edit(lines):
        by = {line.split(" ", 2)[2]: line for line in lines}
        return [by["add idli"], by["add dosa"], "drop " + by["wip"].split(" ", 1)[1], "drop " + by["debug print"].split(" ", 1)[1]]
    repo.rebase_interactive("HEAD~4", edit)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"start.txt": "1\n"})
t.commit("wip", {"wip.txt": "1\n"})
t.commit("add dosa", {"dosa.txt": "1\n"})
t.commit("debug print", {"debug.txt": "1\n"})
t.commit("add idli", {"idli.txt": "1\n"})
tidy(t)
assert t.log() == ["add dosa", "add idli", "start"], t.log()
assert sorted(t.files()) == ["dosa.txt", "idli.txt", "start.txt"], t.files()
