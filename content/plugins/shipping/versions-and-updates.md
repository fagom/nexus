## Version field

`version` in `plugin.json` is a string, not checked as semver, but setting it pins the plugin to that version until you change it.

## Tagging

```text
claude plugin tag ./plugins/demo-tools --dry-run
claude plugin tag ./plugins/demo-tools --push
```

It creates `demo-tools--v0.1.0`, and refuses when `plugin.json` and the marketplace entry disagree, when the working tree has uncommitted changes, or when the tag exists, unless you force it.

## Updating

`claude plugin update <plugin>@<marketplace>`. A marketplace refresh alone updates only the listing.
