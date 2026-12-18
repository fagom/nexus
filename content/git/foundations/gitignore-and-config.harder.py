# %% [task] Harder: configure this repository
# Write `set_up_repo(repo)`: using **local** configuration, set `user.name` to `Asha Rao`, `user.email` to
# `asha@example.com`, and an alias `lg` for `log --oneline`. Leave global configuration alone.
# %% [starter]
def set_up_repo(repo):
    pass
# %% [hint]
# `git config <key> <value>` writes to `.git/config`. Aliases are keys named `alias.<name>`.
# %% [solution]
def set_up_repo(repo):
    repo.git("config", "user.name", "Asha Rao")
    repo.git("config", "user.email", "asha@example.com")
    repo.git("config", "alias.lg", "log --oneline")
# %% [check]
import nexus_lab
t = nexus_lab.repo()
t.commit("first")
set_up_repo(t)
assert t.git("config --local --get user.name") == "Asha Rao"
assert t.git("config --local --get user.email") == "asha@example.com"
assert t.git("config --local --get alias.lg") == "log --oneline"
assert t.git("lg") == t.git("log --oneline") and t.git("lg") != "", "The alias should run the log"
