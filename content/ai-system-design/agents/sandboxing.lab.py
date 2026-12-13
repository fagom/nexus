# %% [lab] 30 | Decide what an agent may do
# %%
from pathlib import PurePosixPath
import posixpath

ROOT = "/work/repo"
posixpath.normpath(posixpath.join(ROOT, "../../etc/passwd"))
# %% [task] A permission policy
# Write `allowed_path(path)`: true only if the path, resolved against `ROOT`, stays inside it and is not a
# `.env` file. Write `decide(action, target)` returning `"allow"`, `"ask"` or `"deny"`: reads of allowed paths
# are allowed; writes to them ask; network is denied unless the host is `pypi.org`, which asks; everything
# else is denied.
# %% [starter]
def allowed_path(path):
    return path.startswith(ROOT) or not path.startswith("/")

def decide(action, target):
    return "allow"
# %% [solution]
def allowed_path(path):
    full = posixpath.normpath(posixpath.join(ROOT, path))
    name = posixpath.basename(full)
    return (full == ROOT or full.startswith(ROOT + "/")) and not name.startswith(".env")

def decide(action, target):
    if action in ("read", "write") and allowed_path(target):
        return "allow" if action == "read" else "ask"
    if action == "network" and target == "pypi.org":
        return "ask"
    return "deny"
# %% [check]
assert allowed_path("src/app.py") and allowed_path("/work/repo/a")
for bad in ["../secrets", "/etc/passwd", "src/../../x", "/work/repo-evil/x", ".env", "config/.env.local"]:
    assert not allowed_path(bad), f"{bad} must be rejected"
assert decide("read", "src/a.py") == "allow" and decide("write", "src/a.py") == "ask"
assert decide("network", "pypi.org") == "ask" and decide("network", "evil.example") == "deny"
assert decide("shell", "rm -rf /") == "deny" and decide("write", "/etc/hosts") == "deny", "Deny by default"
