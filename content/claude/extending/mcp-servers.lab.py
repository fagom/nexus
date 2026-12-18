# %% [lab] 40 | A project .mcp.json
# %%
config = {"mcpServers": {
    "github": {"type": "http", "url": "https://api.example.com/mcp", "headers": {"Authorization": "Bearer ${GITHUB_TOKEN}"}},
    "db": {"command": "npx", "args": ["-y", "db-mcp"], "env": {"DB_URL": "${DB_URL:-sqlite:///dev.db}"}},
}}
print(list(config["mcpServers"]))
# %% [task] Expand variables
# Write `expand_env(text, env)`. Replace `${NAME}` with `env["NAME"]` when it is set, and `${NAME:-default}` with the value when it
# is set or with `default` when it is not. A variable that is unset and has no default is left exactly as written.
# %% [starter]
def expand_env(text, env):
    return text
# %% [hint]
# `re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}", fn, text)`.
# %% [solution]
import re

def expand_env(text, env):
    def fn(m):
        name, default = m.group(1), m.group(2)
        if name in env:
            return env[name]
        return default if default is not None else m.group(0)
    return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}", fn, text)
# %% [check]
env = {"TOKEN": "abc", "HOST": "db.local"}
assert expand_env("Bearer ${TOKEN}", env) == "Bearer abc"
assert expand_env("${HOST}:${PORT:-5432}", env) == "db.local:5432"
assert expand_env("${PORT:-5432}", {"PORT": "6000"}) == "6000"
assert expand_env("${MISSING}", env) == "${MISSING}"
assert expand_env("no variables, $5", env) == "no variables, $5"
# %% [task] Validate a config
# Write `parse_mcp_config(cfg)`. Return `(servers, errors)`. For each entry of `cfg["mcpServers"]`: with no `type`, an entry that has a
# `command` is `stdio`; an entry without a command is an error (a `url` with no `type` is not read as a remote server). The type
# `streamable-http` is an alias for `http`. `stdio` needs `command`; `http`, `sse` and `ws` need `url`; any other type is an error.
# Valid entries go into `servers` (name to the entry with its final `type`); each invalid one adds a string starting with its name and a colon to `errors`.
# %% [starter]
def parse_mcp_config(cfg):
    return {}, []
# %% [hint]
# Work out the type first, then check the required field for that type.
# %% [solution]
def parse_mcp_config(cfg):
    servers, errors = {}, []
    for name, s in cfg.get("mcpServers", {}).items():
        t = s.get("type")
        if t is None:
            if "command" not in s:
                errors.append(f"{name}: entry has no type and no command")
                continue
            t = "stdio"
        if t == "streamable-http":
            t = "http"
        if t == "stdio":
            if "command" not in s:
                errors.append(f"{name}: stdio needs a command")
                continue
        elif t in ("http", "sse", "ws"):
            if "url" not in s:
                errors.append(f"{name}: {t} needs a url")
                continue
        else:
            errors.append(f"{name}: unknown type {t}")
            continue
        servers[name] = {**s, "type": t}
    return servers, errors
# %% [check]
servers, errors = parse_mcp_config(config)
assert errors == [] and servers["db"]["type"] == "stdio" and servers["github"]["type"] == "http", (servers, errors)
bad = {"mcpServers": {
    "a": {"url": "https://x"}, "b": {"type": "streamable-http", "url": "https://y"}, "c": {"type": "stdio"},
    "d": {"type": "grpc", "url": "u"}, "e": {"type": "ws"}, "f": {"command": "run"}}}
servers, errors = parse_mcp_config(bad)
assert sorted(servers) == ["b", "f"] and servers["b"]["type"] == "http", servers
assert sorted(e.split(":")[0] for e in errors) == ["a", "c", "d", "e"], errors
assert parse_mcp_config({}) == ({}, [])
