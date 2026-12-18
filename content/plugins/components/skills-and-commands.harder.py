# %% [task] Harder: Which folders are scanned
# Write `scan_dirs(manifest, present)` where `present` is the set of default folders that exist (`"skills"`, `"commands"`, `"agents"`, `"output-styles"`). Return a dict with keys `skills`, `commands`, `agents`, `outputStyles`, each a list of folders scanned.
# For `skills`: the default `skills` when present, then the manifest paths (a string or a list) added. For `commands`, `agents` and `outputStyles`: when the manifest sets the field, only its paths (the default is replaced); otherwise the default folder if present (`commands`, `agents`, `output-styles`), else an empty list.
# %% [starter]
def scan_dirs(manifest, present):
    return {"skills": [], "commands": [], "agents": [], "outputStyles": []}
# %% [hint]
# Turn a string into a one-item list first.
# %% [solution]
def scan_dirs(manifest, present):
    def paths(v):
        return [v] if isinstance(v, str) else list(v or [])
    out = {"skills": (["skills"] if "skills" in present else []) + paths(manifest.get("skills"))}
    for field, default in (("commands", "commands"), ("agents", "agents"), ("outputStyles", "output-styles")):
        if field in manifest:
            out[field] = paths(manifest[field])
        else:
            out[field] = [default] if default in present else []
    return out
# %% [check]
present = {"skills", "commands", "agents"}
assert scan_dirs({}, present) == {"skills": ["skills"], "commands": ["commands"], "agents": ["agents"], "outputStyles": []}
r = scan_dirs({"skills": "./extra-skills", "agents": ["./team-agents"], "outputStyles": "./styles"}, present)
assert r == {"skills": ["skills", "./extra-skills"], "commands": ["commands"], "agents": ["./team-agents"], "outputStyles": ["./styles"]}, r
assert scan_dirs({"commands": []}, present)["commands"] == [], "an empty list still replaces the default"
assert scan_dirs({"skills": ["./a", "./b"]}, set())["skills"] == ["./a", "./b"]
