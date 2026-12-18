## 1
### Marketplaces and plugin references

A plugin on your disk is not yet something other people can install. To distribute, you list it in a **marketplace**: a repository or directory that has a `.claude-plugin/marketplace.json` listing plugins and where to fetch each one. A marketplace is a catalogue, and users add the catalogue first, then install from it. The first diagram node is the catalogue.

Installed plugins are identified by **`name@marketplace`**: the plugin name plus the marketplace that lists it. The `@` is why plugin names cannot contain one. The first lab task, `parse_plugin_ref`, splits the form and rejects malformed ones (an empty name, an empty marketplace, or two `@`). A bare name is accepted, meaning "whichever marketplace has it".

#### Where a marketplace can come from

A marketplace can be added from:

- an **`owner/repo`** shorthand for a GitHub repository, optionally followed by `#ref` to pin a branch or tag,
- a **git URL** on any host,
- a **local path** that starts with `./` or `../`, which is the best way to try your own,
- a hosted **`https://` URL** to a `marketplace.json` file.

The third lab task, `marketplace_source`, classifies these. Order matters in it: a URL ending in `marketplace.json` is the hosted-file form, so test it before the generic git-URL form.

#### The commands

```text
claude plugin marketplace add acme/plugins
claude plugin marketplace add ./my-marketplace
claude plugin marketplace list
claude plugin install review-kit@acme-plugins
claude plugin list
claude plugin details review-kit
claude plugin update review-kit@acme-plugins
claude plugin disable review-kit
claude plugin uninstall review-kit
```

Inside a session the same actions are under `/plugin`, which opens a panel with **Discover**, **Marketplaces** and **Installed** tabs. Changes made while a session runs are applied with **`/reload-plugins`**.

A detail that bites: the marketplace entry's `name` is the **install id**, while the manifest's `name` is the **skill prefix**. If they differ, installing by the manifest name fails with a "not found in marketplace" error. Keep them the same.

**Try it.** Classify five marketplace strings you might paste, including one typo.

## 2
### Three scopes, one winner

When you install a plugin, you choose where the decision to enable it is recorded. The second diagram node is the stack of settings.

- **User scope**: `enabledPlugins` in `~/.claude/settings.json`. The plugin is on in every project on this computer. This is the default for `claude plugin install`.
- **Project scope**: `.claude/settings.json` in the repository. You **commit** it, so it declares what the project expects. Teammates still install once per clone, because the settings file says what should be enabled and installing fetches the code.
- **Local scope**: `.claude/settings.local.json`, for this repository only and not shared.

Choose with `--scope project` or `--scope local`. The precedence is **local over project over user**: the most specific layer that mentions a plugin decides whether it is on. That gives you the overrides you want: the team enables a formatter at project scope, one person turns it off locally, and the user-level default does not matter for that repository.

`enable` and `disable` act on the most specific scope that already lists the plugin. `uninstall` and `install` default to user scope, so say `--scope` if you meant otherwise.

The second lab task, `enabled_plugins`, computes the answer from three settings dicts. In its sample data, `fmt@team` is on at user scope, off at project scope and on again locally, so it ends **on**; `old@team` is on at user scope and off locally, so it ends **off**; `ci-helper@team` is mentioned only at project scope. A missing mention in a layer means "no opinion", not "off", so the merge must overwrite only what a layer actually says. That distinction is the whole task.

Some plugins ship with `defaultEnabled: false` in their manifest, and stay off until you run `claude plugin enable <name>`; a plugin author uses that for something heavy or situational.

#### What project scope is for

Put a plugin at project scope when the project's workflow depends on it: the lint skill, the review agent, the hook that blocks commits to main. Put it at user scope when it is your personal preference. Local scope is for experiments you do not want to commit.

**Try it.** For plugins you use, which scope would you pick for each, and what would a new teammate need to do on day one?

## 3
### Test without publishing

Publishing to test is the slow loop to avoid. There are three faster ones. The third diagram node is the local loop.

#### 1. Load the directory directly

```text
claude --plugin-dir ./my-plugin
```

This loads the plugin for the session with no marketplace and no install. The flag can be repeated for several plugins, and it also accepts a `.zip`. An environment variable, `CLAUDE_CODE_PLUGIN_DIRS`, lists absolute plugin paths for the same purpose. Edit the files, then run **`/reload-plugins`** inside the session; it prints a line saying what it reloaded. You rarely need to restart.

#### 2. A local marketplace

Create a directory with `.claude-plugin/marketplace.json` that lists your plugin with a relative `source` like `"./plugins/my-first-plugin"`, validate it with `claude plugin validate ./my-marketplace`, add it with `claude plugin marketplace add ./my-marketplace` and install `my-first-plugin@my-marketplace`. This tests the real install path, including the marketplace entry. Because a local-path marketplace is read directly, edits take effect at session start or on `/reload-plugins` with **no version change needed**. A hosted marketplace works differently: users get a cached copy, and updates depend on versions, which the shipping module covers.

#### 3. A scaffold

`claude plugin init <name>` creates a plugin skeleton under `~/.claude/skills/<name>/` that loads automatically in later sessions, handy for personal plugins you never intend to publish. Options such as `--with skills agents hooks mcp` pick the components to scaffold.

#### Checking that it loaded

Type `/` in the session and look for `/<plugin>:<skill>`. Run `claude plugin list` for status and `claude plugin details <name>` for the component inventory and token cost. In the `/plugin` panel, the **Errors** tab shows load problems, which is where a plugin that "does nothing" often explains itself.

#### Common mistakes

- **Testing next to the originals**, so everything runs twice.
- **Forgetting `/reload-plugins`** and testing the old version.
- **Installing at user scope when the project needs it**, so teammates do not get it.
- **Assuming project scope installs for everyone.** It declares; each clone installs.
- **A marketplace entry name that differs from the manifest name.**
- **Using the install cache as the place you edit.**

#### A worked scenario

Anita wants the team to have `review-kit`. She keeps the source in a repository `acme/plugins` with a marketplace file listing it. Locally, she validates the marketplace and adds `./` to test. After installing at user scope she edits a skill and runs `/reload-plugins` to see it change. Satisfied, she pushes. In the product repository, she runs `claude plugin install review-kit@acme-plugins --scope project` and commits the changed `.claude/settings.json`. A new hire clones, runs the same install command once, and has the same skills as everyone else. A contractor who dislikes one skill disables the plugin locally, and the local scope wins for just their checkout. When she later bumps the version in the plugin manifest, the next lessons' machinery decides who receives it and when.
