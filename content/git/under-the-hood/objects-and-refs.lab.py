# %% [lab] 40 | Look inside
# %%
import nexus_lab

r = nexus_lab.repo()
r.commit("add menu", {"menu.txt": "tea\n"})
r.commit("add dosa", {"menu.txt": "tea\ndosa\n"})
print(r.git("cat-file -t HEAD"), r.git("cat-file -t HEAD^{tree}"), r.git("cat-file -t HEAD:menu.txt"))
r.git("cat-file -p HEAD")
# %%
r.git("cat-file -p HEAD^{tree}")
# %%
print(open(r.path + "/.git/HEAD").read())
print(open(r.path + "/.git/refs/heads/main").read())
r.git("tag v1")
r.git("tag -a v2 -m 'release two'")
print(r.git("cat-file -t v1"), r.git("cat-file -t v2"))
# %% [task] Hash a file yourself
# Write `blob_hash(text)`: return the 40-character hash that Git gives to a file containing `text`, without running
# Git. The hash is SHA-1 over the header `blob <number of bytes>`, a zero byte, then the bytes of the text.
# %% [starter]
def blob_hash(text):
    return ""
# %% [hint]
# Encode the text as UTF-8 bytes first. `hashlib.sha1(header + body).hexdigest()` gives the hash.
# %% [solution]
import hashlib

def blob_hash(text):
    body = text.encode()
    return hashlib.sha1(b"blob %d\0" % len(body) + body).hexdigest()
# %% [check]
import nexus_lab
t = nexus_lab.repo()
for text in ["tea\n", "", "dosa and idli\n", "café\n"]:
    expected = t.git("hash-object --stdin", input=text)
    assert blob_hash(text) == expected, f"For {text!r} Git says {expected} but you returned {blob_hash(text)}"
# %% [task] Read a commit
# Write `describe_commit(repo, rev)`. Return a dictionary with the keys `tree` (the commit's tree hash),
# `parents` (a list of parent hashes, empty for the first commit) and `message` (the message text, stripped).
# Use `git cat-file -p`.
# %% [starter]
def describe_commit(repo, rev):
    return {}
# %% [hint]
# The raw commit lists `tree <hash>`, then one `parent <hash>` line per parent, then author, committer,
# a blank line and the message.
# %% [solution]
def describe_commit(repo, rev):
    raw = repo.git("cat-file", "-p", rev)
    header, _, message = raw.partition("\n\n")
    tree, parents = "", []
    for line in header.splitlines():
        key, _, value = line.partition(" ")
        if key == "tree":
            tree = value
        elif key == "parent":
            parents.append(value)
    return {"tree": tree, "parents": parents, "message": message.strip()}
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("first")
first = t.git("rev-parse HEAD")
t.commit("second")
t.git("switch -c side")
t.commit("side work", {"s.txt": "1"})
t.git("switch main")
t.git("merge --no-ff -m 'Merge side' side")
got = describe_commit(t, first)
assert got == {"tree": t.git(f"rev-parse {first}^{{tree}}"), "parents": [], "message": "first"}, got
got = describe_commit(t, "HEAD")
assert got["message"] == "Merge side" and len(got["parents"]) == 2, got
assert got["parents"] == t.git("rev-list --parents -n1 HEAD").split()[1:], got["parents"]
