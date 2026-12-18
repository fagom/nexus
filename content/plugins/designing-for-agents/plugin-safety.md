## What to read

1. `hooks/hooks.json`: what commands run, on which events.
2. `.mcp.json`: what processes start and which URLs they call.
3. `bin/`: what executables land on the shell path.
4. `agents/`: which tools each agent has.
5. `plugin.json`: `network.hosts`, `dependencies`, and `defaultEnabled`.

## Declaring hosts

`network: { "hosts": ["api.example.com"] }` lists what the plugin reaches. The validator reminds you when parts of a plugin might reach a host that is not declared.

## The version diff

Compare inventories. Added hooks, servers, hosts and agent tools are decisions.
