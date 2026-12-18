# %% [lab] 40 | Guard the door
# %%
import nexus_lab, os

r = nexus_lab.repo()
r.commit("start")
hook = os.path.join(r.path, ".git", "hooks", "pre-commit")
with open(hook, "w") as f:
    f.write("#!/bin/sh\necho 'pre-commit: checking'\nexit 1\n")
os.chmod(hook, 0o755)
r.write("a.txt", "1")
r.git("add a.txt")
print(r.git("commit -m 'try'", check=False))
print(r.git("commit --no-verify -m 'skip the hook'"))
# %% [task] Install a hook
# Write `install_hook(repo, name, script)`. Save `script` as the executable hook `name` in the repository's hooks folder,
# so that Git runs it.
# %% [starter]
def install_hook(repo, name, script):
    pass
# %% [hint]
# The file is `<repo>/.git/hooks/<name>`. It needs the executable bit: `os.chmod(path, 0o755)`.
# %% [solution]
def install_hook(repo, name, script):
    import os
    path = repo.write(f".git/hooks/{name}", script)
    os.chmod(path, 0o755)
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("start")
install_hook(t, "pre-commit", "#!/bin/sh\necho blocked\nexit 1\n")
t.write("a.txt", "1")
t.git("add a.txt")
try:
    t.git("commit -m 'blocked?'")
    raise AssertionError("The hook should have stopped the commit")
except nexus_lab.GitError as e:
    assert "blocked" in str(e), e
install_hook(t, "pre-commit", "#!/bin/sh\nexit 0\n")
t.git("commit -m 'allowed'")
assert t.log()[0] == "allowed"
# %% [task] Set up SSH signing
# Write `configure_signing(repo, key, allowed)`. Configure the repository to sign every commit with the SSH public key
# in the file `key`, and to verify signatures against the allowed-signers file `allowed`.
# %% [starter]
def configure_signing(repo, key, allowed):
    pass
# %% [hint]
# Four settings: `gpg.format` is `ssh`, `user.signingkey` is the key path, `gpg.ssh.allowedSignersFile` is the file,
# and `commit.gpgsign` is `true`.
# %% [solution]
def configure_signing(repo, key, allowed):
    repo.git("config", "gpg.format", "ssh")
    repo.git("config", "user.signingkey", key)
    repo.git("config", "gpg.ssh.allowedSignersFile", allowed)
    repo.git("config", "commit.gpgsign", "true")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
configure_signing(t, "/keys/id_ed25519.pub", "/keys/allowed_signers")
get = lambda k: t.git("config", "--get", k)
assert get("gpg.format") == "ssh"
assert get("user.signingkey") == "/keys/id_ed25519.pub"
assert get("gpg.ssh.allowedSignersFile") == "/keys/allowed_signers"
assert get("commit.gpgsign") == "true"
