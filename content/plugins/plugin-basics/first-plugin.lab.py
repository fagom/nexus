# %% [lab] 35 | Convert a project
# %%
import json
settings = {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "$CLAUDE_PROJECT_DIR/.claude/hooks/guard.sh"}]}],
                      "PostToolUse": [{"matcher": "Edit|Write", "hooks": [{"type": "command", "command": "${CLAUDE_PROJECT_DIR}/.claude/hooks/format.sh"}]}]}}
print(list(settings["hooks"]))
# %% [task] Move the files
# Write `to_plugin_path(path)` returning the plugin path for a standalone path, or `None` when the file does not move. Mapping: `.claude/skills/...` becomes `skills/...`, `.claude/commands/...` becomes `commands/...`,
# `.claude/agents/...` becomes `agents/...`, and `.claude/hooks/...` becomes `scripts/...`. Everything else (including `.claude/settings.json`, `.claude/CLAUDE.md` and files outside `.claude/`) returns `None`.
# %% [starter]
def to_plugin_path(path):
    return None
# %% [hint]
# Check each prefix with `startswith`.
# %% [solution]
def to_plugin_path(path):
    for old, new in ((".claude/skills/", "skills/"), (".claude/commands/", "commands/"), (".claude/agents/", "agents/"), (".claude/hooks/", "scripts/")):
        if path.startswith(old):
            return new + path[len(old):]
    return None
# %% [check]
assert to_plugin_path(".claude/skills/review/SKILL.md") == "skills/review/SKILL.md"
assert to_plugin_path(".claude/commands/ship.md") == "commands/ship.md"
assert to_plugin_path(".claude/agents/reviewer.md") == "agents/reviewer.md"
assert to_plugin_path(".claude/hooks/guard.sh") == "scripts/guard.sh"
assert to_plugin_path(".claude/settings.json") is None and to_plugin_path(".claude/CLAUDE.md") is None and to_plugin_path("src/app.py") is None
assert to_plugin_path("docs/.claude/skills/x") is None
# %% [task] Rewrite the hooks
# Write `hooks_file(settings)` returning the content of the plugin's `hooks/hooks.json`: a dict `{"hooks": <the settings hooks, copied>}`. In every handler's `command`, replace each of
# `$CLAUDE_PROJECT_DIR/.claude/hooks/` and `${CLAUDE_PROJECT_DIR}/.claude/hooks/` with `${CLAUDE_PLUGIN_ROOT}/scripts/`. The input must not change, and settings without a `hooks` key give `{"hooks": {}}`.
# %% [starter]
def hooks_file(settings):
    return {"hooks": {}}
# %% [hint]
# `copy.deepcopy`, then walk event, group, handler.
# %% [solution]
import copy

def hooks_file(settings):
    hooks = copy.deepcopy(settings.get("hooks", {}))
    for groups in hooks.values():
        for group in groups:
            for h in group.get("hooks", []):
                if "command" in h:
                    for old in ("${CLAUDE_PROJECT_DIR}/.claude/hooks/", "$CLAUDE_PROJECT_DIR/.claude/hooks/"):
                        h["command"] = h["command"].replace(old, "${CLAUDE_PLUGIN_ROOT}/scripts/")
    return {"hooks": hooks}
# %% [check]
h = hooks_file(settings)
assert list(h) == ["hooks"] and list(h["hooks"]) == ["PreToolUse", "PostToolUse"]
assert h["hooks"]["PreToolUse"][0]["hooks"][0]["command"] == "${CLAUDE_PLUGIN_ROOT}/scripts/guard.sh"
assert h["hooks"]["PostToolUse"][0]["hooks"][0]["command"] == "${CLAUDE_PLUGIN_ROOT}/scripts/format.sh"
assert "CLAUDE_PROJECT_DIR" in json.dumps(settings), "the input must not change"
assert hooks_file({}) == {"hooks": {}}
