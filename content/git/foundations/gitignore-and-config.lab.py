# %% [lab] 30 | Rules and settings
# %%
import nexus_lab

r = nexus_lab.repo()
r.write(".gitignore", "*.log\nbuild/\n")
r.write("app.log", "noise")
r.write("build/out.bin", "binary")
r.write("main.py", "print('hi')")
r.git("status --short")
# %%
r.git("check-ignore -v app.log build/out.bin")
# %%
r.git("config user.name 'Asha Rao'")
r.git("config --local --list")
# %% [task] Ignore with an exception
# Write `ignore_rules(repo)`. Create a `.gitignore` so that every `*.log` file and the folder `build/` are
# ignored, **except** `important.log`, which must still be tracked.
# %% [starter]
def ignore_rules(repo):
    pass
# %% [hint]
# A line starting with `!` re-includes a path that an earlier pattern excluded.
# %% [solution]
def ignore_rules(repo):
    repo.write(".gitignore", "*.log\n!important.log\nbuild/\n")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
ignore_rules(t)
for name in ["a.log", "logs/b.log", "build/out.bin", "important.log", "main.py"]:
    t.write(name, "x")
ignored = [n for n in ["a.log", "logs/b.log", "build/out.bin", "important.log", "main.py"] if t.git("check-ignore", n, check=False) != ""]
assert ignored == ["a.log", "logs/b.log", "build/out.bin"], f"Ignored: {ignored}"
# %% [task] Stop tracking a file
# Write `untrack(repo, path)`. The file `path` was committed by mistake, then added to `.gitignore`. Stop
# tracking it and commit that, but **keep the file on disk**.
# %% [starter]
def untrack(repo, path):
    pass
# %% [hint]
# `git rm --cached <path>` removes it from the index only.
# %% [solution]
def untrack(repo, path):
    repo.git("rm", "--cached", path)
    repo.git("commit", "-m", f"Stop tracking {path}")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"secret.env": "KEY=1\n", "main.py": "x\n"})
t.write(".gitignore", "secret.env\n")
untrack(t, "secret.env")
assert "secret.env" not in t.files(), "The file should no longer be tracked"
assert t.read("secret.env") == "KEY=1\n", "The file must stay on disk"
assert t.git("check-ignore secret.env") == "secret.env", "It should now be ignored"
