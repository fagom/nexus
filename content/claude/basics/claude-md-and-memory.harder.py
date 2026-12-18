# %% [task] Harder: Which rules apply
# Write `rules_for(rules, touched)`. `rules` maps a rule name to its `paths` globs, or to `None` for a rule without `paths`.
# `touched` is the list of files Claude is working with. Return the sorted names of the rules that apply: those with no
# `paths`, and those where at least one glob matches at least one touched file. In a glob, `**` matches any characters
# including `/`, and `*` matches any characters except `/`.
# %% [starter]
def rules_for(rules, touched):
    return []
# %% [hint]
# Translate a glob to a regex: replace `**` with a placeholder first, then `*` with `[^/]*`, then the placeholder with `.*`.
# %% [solution]
import re

def _glob_re(g):
    out, i = "", 0
    while i < len(g):
        if g.startswith("**", i):
            out += ".*"; i += 2
        elif g[i] == "*":
            out += "[^/]*"; i += 1
        else:
            out += re.escape(g[i]); i += 1
    return re.compile(out)

def rules_for(rules, touched):
    names = []
    for name, globs in rules.items():
        if globs is None or any(_glob_re(g).fullmatch(f) for g in globs for f in touched):
            names.append(name)
    return sorted(names)
# %% [check]
rules = {"style": None, "api": ["src/api/**/*.ts"], "tests": ["tests/*.py", "**/*.test.ts"], "docs": ["docs/*.md"]}
assert rules_for(rules, []) == ["style"]
assert rules_for(rules, ["src/api/v1/users.ts"]) == ["api", "style"]
assert rules_for(rules, ["tests/test_a.py"]) == ["style", "tests"]
assert rules_for(rules, ["tests/unit/test_a.py"]) == ["style"], "* does not cross a slash"
assert rules_for(rules, ["web/app.test.ts", "docs/guide.md"]) == ["docs", "style", "tests"]
