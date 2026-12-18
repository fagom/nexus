# %% [lab] 40 | Decide like Claude Code
# %%
rules = {"allow": ["Bash(npm run *)", "Bash(git commit *)"], "deny": ["Bash(git push *)"]}
print(rules)
# %% [task] Does a rule match
# Write `rule_matches(rule, tool, arg)`. `rule` is `Tool`, `Tool(specifier)` or a tool pattern with a star such as `mcp__x__*`.
# `tool` is the called tool's name and `arg` its main argument (the command, the path, or `domain:example.com`).
# A rule with no parentheses matches when the tool name matches (a star in it matches any characters) whatever the arg is.
# `Tool(*)` also matches any arg. Otherwise the tool must be equal and the specifier must match the whole arg, where a
# star matches any characters. One special case: a specifier ending in a space and a star (`ls *`) also matches the
# command without arguments (`ls`) but never a longer first word (`lsof`).
# %% [starter]
def rule_matches(rule, tool, arg):
    return False
# %% [hint]
# Split `Tool(spec)` with a regex. Turn the specifier into a regex: escape everything, replace `\*` with `.*`; for a trailing
# ` *` use `( .*)?` instead. Use `re.fullmatch`.
# %% [solution]
import re

def _glob(spec):
    if spec.endswith(" *"):
        return re.escape(spec[:-2]).replace(r"\*", ".*") + "( .*)?"
    return re.escape(spec).replace(r"\*", ".*")

def rule_matches(rule, tool, arg):
    m = re.fullmatch(r"([^()]+)\((.*)\)", rule)
    if not m:
        return re.fullmatch(_glob(rule), tool) is not None
    name, spec = m.groups()
    if name != tool:
        return False
    return spec == "*" or re.fullmatch(_glob(spec), arg) is not None
# %% [check]
assert rule_matches("Bash", "Bash", "anything at all")
assert rule_matches("Bash(*)", "Bash", "rm -rf x")
assert rule_matches("Bash(npm run build)", "Bash", "npm run build")
assert not rule_matches("Bash(npm run build)", "Bash", "npm run build --watch")
assert rule_matches("Bash(npm run *)", "Bash", "npm run build")
assert rule_matches("Bash(git commit *)", "Bash", "git commit -m 'x'")
assert not rule_matches("Bash(git commit *)", "Bash", "git push origin main")
assert rule_matches("Bash(ls *)", "Bash", "ls") and rule_matches("Bash(ls *)", "Bash", "ls -la")
assert not rule_matches("Bash(ls *)", "Bash", "lsof"), "A space before the star means a whole word"
assert rule_matches("Bash(ls*)", "Bash", "lsof")
assert rule_matches("Read(./.env)", "Read", "./.env") and not rule_matches("Read(./.env)", "Read", "./.env.local")
assert not rule_matches("Read(./.env)", "Bash", "./.env")
assert rule_matches("WebFetch(domain:example.com)", "WebFetch", "domain:example.com")
assert not rule_matches("WebFetch(domain:example.com)", "WebFetch", "domain:evil.com")
assert rule_matches("mcp__puppeteer__*", "mcp__puppeteer__navigate", "")
assert not rule_matches("mcp__puppeteer__*", "mcp__github__create_issue", "")
# %% [task] Deny, then ask, then allow
# Write `decide(rules, tool, arg, fallback="ask")`. `rules` has the lists `allow`, `ask` and `deny` (any may be missing).
# Check them in the order deny, ask, allow with `rule_matches` (provided in this lab's earlier cell); return `"deny"`,
# `"ask"` or `"allow"` for the FIRST list with a matching rule. If nothing matches, return `fallback`.
# %% [starter]
def decide(rules, tool, arg, fallback="ask"):
    return fallback
# %% [hint]
# `for kind in ("deny", "ask", "allow"):` then `any(rule_matches(r, tool, arg) for r in rules.get(kind, []))`.
# %% [solution]
def decide(rules, tool, arg, fallback="ask"):
    for kind in ("deny", "ask", "allow"):
        if any(rule_matches(r, tool, arg) for r in rules.get(kind, [])):
            return kind
    return fallback
# %% [check]
rules = {"allow": ["Bash(npm run *)", "Bash(git *)", "Read"], "ask": ["Bash(git push *)"], "deny": ["Read(./.env)", "Bash(aws *)"]}
assert decide(rules, "Bash", "npm run test") == "allow"
assert decide(rules, "Bash", "git status") == "allow"
assert decide(rules, "Bash", "git push origin main") == "ask", "ask is checked before allow"
assert decide(rules, "Read", "./.env") == "deny", "deny is checked before the broad Read allow"
assert decide(rules, "Read", "./src/app.py") == "allow"
assert decide(rules, "Bash", "aws s3 ls") == "deny"
assert decide(rules, "Bash", "curl example.com") == "ask"
assert decide({}, "Edit", "a.py", fallback="allow") == "allow"
