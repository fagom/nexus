# %% [task] Harder: Name the tool
# Write `mcp_tool_name(server, tool, plugin=None)`. A normal server's tool is `mcp__<server>__<tool>`. A server that comes from a plugin is
# `mcp__plugin_<plugin>_<server>__<tool>`, where in the plugin and server names every character outside `A-Za-z0-9_-` becomes `_`.
# %% [starter]
def mcp_tool_name(server, tool, plugin=None):
    return ""
# %% [hint]
# `re.sub(r"[^A-Za-z0-9_-]", "_", name)`.
# %% [solution]
import re

def mcp_tool_name(server, tool, plugin=None):
    if plugin is None:
        return f"mcp__{server}__{tool}"
    clean = lambda s: re.sub(r"[^A-Za-z0-9_-]", "_", s)
    return f"mcp__plugin_{clean(plugin)}_{clean(server)}__{tool}"
# %% [check]
assert mcp_tool_name("github", "create_issue") == "mcp__github__create_issue"
assert mcp_tool_name("memory", "create_entities") == "mcp__memory__create_entities"
assert mcp_tool_name("db", "query", plugin="data-tools") == "mcp__plugin_data-tools_db__query"
assert mcp_tool_name("my.server", "run", plugin="acme corp") == "mcp__plugin_acme_corp_my_server__run"
