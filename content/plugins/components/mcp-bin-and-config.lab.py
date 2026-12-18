# %% [lab] 40 | Servers and options
# %%
import re
wrapped = {"mcpServers": {"files": {"command": "${CLAUDE_PLUGIN_ROOT}/bin/server", "args": ["--root", "${CLAUDE_PROJECT_DIR}"]}}}
flat = {"files": {"command": "x"}, "remote": {"url": "https://example.com/mcp"}}
schema = {"api_token": {"type": "string", "title": "Token", "description": "API token", "sensitive": True, "required": True},
          "region": {"type": "string", "title": "Region", "description": "Region", "default": "us"},
          "retries": {"type": "number", "title": "Retries", "description": "How many", "default": 3},
          "verbose": {"type": "boolean", "title": "Verbose", "description": "Log more"}}
print(list(schema))
# %% [task] Read .mcp.json
# Write `normalize_mcp(data)` returning a dict from server name to config. Accept the wrapped form (`{"mcpServers": {...}}`) and the flat form (a map of server names). Raise `ValueError` when the data is not a dict, when a server is not a dict, or when a server has neither `command` nor `url` (message `"<name>: needs command or url"`).
# %% [starter]
def normalize_mcp(data):
    return {}
# %% [hint]
# If `mcpServers` is a key, unwrap it. Then validate each entry.
# %% [solution]
def normalize_mcp(data):
    if not isinstance(data, dict):
        raise ValueError("mcp config must be an object")
    servers = data["mcpServers"] if "mcpServers" in data else data
    if not isinstance(servers, dict):
        raise ValueError("mcpServers must be an object")
    for name, cfg in servers.items():
        if not isinstance(cfg, dict):
            raise ValueError(f"{name}: server must be an object")
        if "command" not in cfg and "url" not in cfg:
            raise ValueError(f"{name}: needs command or url")
    return dict(servers)
# %% [check]
assert list(normalize_mcp(wrapped)) == ["files"] and list(normalize_mcp(flat)) == ["files", "remote"]
for bad in ([], {"mcpServers": {"a": {}}}, {"a": 5}, {"mcpServers": []}):
    try:
        normalize_mcp(bad)
        raise AssertionError(f"expected ValueError for {bad!r}")
    except ValueError:
        pass
try:
    normalize_mcp({"a": {"args": []}})
except ValueError as e:
    assert str(e) == "a: needs command or url", e
# %% [task] Fill in the variables
# Write `substitute(text, root, project, config)` replacing `${CLAUDE_PLUGIN_ROOT}` with `root`, `${CLAUDE_PROJECT_DIR}` with `project` and `${user_config.KEY}` with `str(config[KEY])`. A key missing from `config` raises `KeyError(KEY)`. Any other `${...}` is left as it is.
# %% [starter]
def substitute(text, root, project, config):
    return text
# %% [hint]
# `re.sub` with a function, and a regular expression for `\$\{user_config\.(\w+)\}`.
# %% [solution]
def substitute(text, root, project, config):
    text = text.replace("${CLAUDE_PLUGIN_ROOT}", root).replace("${CLAUDE_PROJECT_DIR}", project)
    return re.sub(r"\$\{user_config\.(\w+)\}", lambda m: str(config[m.group(1)]), text)
# %% [check]
cfg = {"region": "eu", "retries": 3, "verbose": False}
assert substitute("${CLAUDE_PLUGIN_ROOT}/bin/server", "/cache/p/1.0", "/work", cfg) == "/cache/p/1.0/bin/server"
assert substitute("--root ${CLAUDE_PROJECT_DIR} --region ${user_config.region} -n ${user_config.retries}", "/r", "/work", cfg) == "--root /work --region eu -n 3"
assert substitute("${user_config.verbose}", "/r", "/w", cfg) == "False"
assert substitute("${HOME}/x ${OTHER}", "/r", "/w", cfg) == "${HOME}/x ${OTHER}"
try:
    substitute("${user_config.api_token}", "/r", "/w", cfg)
    raise AssertionError("expected KeyError")
except KeyError as e:
    assert e.args[0] == "api_token"
