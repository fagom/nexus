## Commands

```text
claude plugin marketplace add <owner>/<repo>
claude plugin marketplace add ./my-marketplace
claude plugin install review-kit@my-marketplace
claude plugin install review-kit@my-marketplace --scope project
claude plugin list
claude plugin details review-kit
claude plugin enable|disable|uninstall review-kit
claude plugin update review-kit@my-marketplace
```

Inside a session the same actions live under `/plugin`, and `/reload-plugins` applies changes to a running session.

## Scopes

User scope writes `enabledPlugins` in `~/.claude/settings.json`, project scope in `.claude/settings.json` (commit it) and local scope in `.claude/settings.local.json`. Local overrides project, and project overrides user. `enable` and `disable` act on the most specific scope that already lists the plugin.

## A local marketplace

A marketplace on disk is read directly, so edits take effect at session start or with `/reload-plugins`, with no version change needed.
