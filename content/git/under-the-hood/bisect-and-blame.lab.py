# %% [lab] 35 | Find the commit that broke it
# %%
import nexus_lab

r = nexus_lab.repo()
for i in range(1, 9):
    r.commit(f"change {i}", {"calc.py": f"def f(): return {i if i < 6 else -i}\n"})
print(r.read("calc.py"))
# %%
r.git("bisect start")
r.git("bisect bad HEAD")
r.git("bisect good HEAD~7")
print(r.git("bisect log"))
r.git("bisect reset")
# %% [task] Find the first bad commit
# Write `first_bad(repo, good, test)`. `good` is a commit where things worked, HEAD is broken, and `test` is a shell
# command that exits 0 when the code is fine and non-zero when it is broken. Return the **hash** of the first bad
# commit, and leave the repository back on the branch you started on.
# %% [starter]
def first_bad(repo, good, test):
    return ""
# %% [hint]
# `git bisect start HEAD <good>` then `git bisect run sh -c "<test>"`. The result is in `refs/bisect/bad`; read it with
# `git rev-parse refs/bisect/bad` before `git bisect reset`.
# %% [solution]
def first_bad(repo, good, test):
    repo.git("bisect", "start", "HEAD", good)
    repo.git("bisect", "run", "sh", "-c", test)
    bad = repo.git("rev-parse", "refs/bisect/bad")
    repo.git("bisect", "reset")
    return bad
# %% [check]
import nexus_lab
t = nexus_lab.repo()
for i in range(1, 10):
    t.commit(f"change {i}", {"calc.py": f"def f(): return {i if i < 7 else -i}\n", f"n{i}.txt": "x"})
good = t.git("rev-parse HEAD~8")
expected = t.git("rev-parse HEAD~2")
got = first_bad(t, good, 'python -c "import calc,sys; sys.exit(0 if calc.f() >= 0 else 1)"')
assert got == expected, f"Expected {expected} (change 7), got {got}"
assert t.git("branch --show-current") == "main", "Leave the repository on main"
# %% [task] Who wrote this line
# Write `author_of(repo, path, line)`. Return the name of the author of the commit that last changed line number
# `line` (counting from 1) of `path`.
# %% [starter]
def author_of(repo, path, line):
    return ""
# %% [hint]
# `git blame --porcelain -L <line>,<line> <path>` prints a line starting with `author ` followed by the name.
# %% [solution]
def author_of(repo, path, line):
    out = repo.git("blame", "--porcelain", "-L", f"{line},{line}", path)
    for l in out.splitlines():
        if l.startswith("author "):
            return l[len("author "):]
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start", {"menu.txt": "tea\ncoffee\nidli\n"})
t.write("menu.txt", "tea\nfilter coffee\nidli\n")
t.git("add -A")
t.git("commit -m 'better coffee'", env={"GIT_AUTHOR_NAME": "Bob Iyer", "GIT_AUTHOR_EMAIL": "bob@example.com"})
assert author_of(t, "menu.txt", 1) == "Asha Rao"
assert author_of(t, "menu.txt", 2) == "Bob Iyer"
assert author_of(t, "menu.txt", 3) == "Asha Rao"
