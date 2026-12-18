# %% [task] Harder: Share a hook with the team
# Write `share_hooks(repo)`. Create the file `hooks/commit-msg` in the working folder that rejects any message not
# starting with `feat: `, `fix: `, `docs: ` or `chore: `, make it executable, and tell Git to use the `hooks` folder.
# Do not put anything in `.git/hooks`.
# %% [starter]
def share_hooks(repo):
    pass
# %% [hint]
# The hook receives the message file as `$1`: `grep -qE '^(feat|fix|docs|chore): ' "$1" || exit 1`.
# Then `git config core.hooksPath hooks`.
# %% [solution]
def share_hooks(repo):
    import os
    script = "#!/bin/sh\ngrep -qE '^(feat|fix|docs|chore): ' \"$1\" || { echo 'use feat:, fix:, docs: or chore:'; exit 1; }\n"
    os.chmod(repo.write("hooks/commit-msg", script), 0o755)
    repo.git("config", "core.hooksPath", "hooks")
# %% [check]
import nexus_lab, os
t = nexus_lab.repo()
t.commit("start")
share_hooks(t)
assert t.git("config --get core.hooksPath") == "hooks"
assert not os.path.exists(os.path.join(t.path, ".git", "hooks", "commit-msg")), "Nothing belongs in .git/hooks"
t.write("a.txt", "1")
t.git("add a.txt")
try:
    t.git("commit -m 'did stuff'")
    raise AssertionError("A message without a prefix should be rejected")
except nexus_lab.GitError:
    pass
t.git("commit -m 'feat: add a'")
assert t.log()[0] == "feat: add a"
