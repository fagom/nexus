# %% [task] Harder: when did this text appear
# Write `introduced_in(repo, text)`: return the hash of the oldest commit that added `text` to the project, using the
# pickaxe (`git log -S`).
# %% [starter]
def introduced_in(repo, text):
    return ""
# %% [hint]
# `git log -S<text> --format=%H --reverse` lists matching commits oldest first; take the first line.
# %% [solution]
def introduced_in(repo, text):
    out = repo.git("log", f"-S{text}", "--format=%H", "--reverse")
    return out.splitlines()[0]
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"app.py": "print('hi')\n"})
t.commit("tweak", {"app.py": "print('hello')\n"})
t.commit("add the flag", {"app.py": "print('hello')\nDEBUG_FLAG = True\n"})
flag = t.git("rev-parse HEAD")
t.commit("later work", {"other.txt": "1"})
t.commit("remove the flag", {"app.py": "print('hello')\n"})
assert introduced_in(t, "DEBUG_FLAG") == flag, "The oldest commit that added the text is the one that introduced it"
