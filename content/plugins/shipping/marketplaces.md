## marketplace.json

```text
{ "name": "team-market", "owner": { "name": "Team" },
  "plugins": [ { "name": "demo-tools", "source": "./plugins/demo-tools", "description": "Demo" } ] }
```

`name`, `owner` and `plugins` are required. Each entry needs `name` and `source`.

## Source types

| Form | Example |
|---|---|
| relative path | `"./plugins/demo-tools"` |
| github | `{ "source": "github", "repo": "org/plugin" }` |
| git-subdir | `{ "source": "git-subdir", "url": "org/monorepo", "path": "tools/plugin" }` |
| url, archive, npm, command | other hosts, a zip, a package, a command that produces a directory |

## Trying it

`claude plugin validate ./my-marketplace`, then `claude plugin marketplace add ./my-marketplace` (the local path must start with `./` or `../`), then `claude plugin install demo-tools@team-market`.
