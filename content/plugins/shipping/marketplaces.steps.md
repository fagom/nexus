## 1
### A catalogue is one file

A plugin on its own is a directory. To let other people install it by name, you list it in a **marketplace**: a repository or directory with one file, `.claude-plugin/marketplace.json`, that says which plugins exist and where to fetch each. The first diagram node is that file.

```text
{
  "name": "team-market",
  "owner": { "name": "Team" },
  "plugins": [
    { "name": "demo-tools", "source": "./plugins/demo-tools", "description": "Demo" }
  ]
}
```

Three top-level fields are required: `name` (the marketplace's own name, which becomes the part after the `@` in an install reference), `owner` (an object with a name) and `plugins` (the list). Each plugin entry needs a `name` and a `source`; a `description` is optional but helps people choose.

I ran `claude plugin validate` on a marketplace like this, and then on a deliberately broken one. The broken one had an entry with `"source": "../outside"`, an entry with no name at all, and a source without the leading `./`. The validator reported all three as errors, and its message for the `..` case is worth remembering: plugin source paths are resolved relative to the **marketplace root**, the directory containing `.claude-plugin/`, **not** relative to `marketplace.json` itself. People write `../plugins/x` because they are standing inside `.claude-plugin/` in their head. The right form is `./plugins/x`.

#### What the validator does not catch

An entry pointing at a directory that does not exist **passes** validation and then fails at install with a "source path does not exist" error. A duplicate entry name also passed in my test. So the first lab task adds two checks of its own as warnings (a missing directory and a duplicate name), clearly labelled as stricter than the tool, because a marketplace you publish should not depend on a user discovering them. The lab's `validate_marketplace` reports required-field and path errors first, then warnings, and the check pins down the order and the exact wording.

#### Trying it yourself

```text
claude plugin validate ./team-market
claude plugin marketplace add ./team-market
claude plugin install demo-tools@team-market
```

One detail I confirmed by trying it: the local path must start with `./` or `../`. A bare `.` is refused with "Invalid marketplace source format", so use `./`. When the marketplace comes from a local directory, Claude Code reads it **in place** (the plugin list showed the source directory as where the plugin was read from), so edits take effect without any copy step.

**Try it.** Write a marketplace with two plugins, then run it through `validate_marketplace` and the real validator. Do they agree?

## 2
### Where a plugin comes from

Each entry's `source` says how to fetch the plugin. The second diagram node is the choice. There are several forms, and the choice is mostly about where the plugin's code lives and who owns it.

- **A relative path** (`"./plugins/demo-tools"`): the plugin lives in the marketplace repository. One repository, one review process, one place to release. This is the right default for a team that owns everything it lists.
- **GitHub** (`{ "source": "github", "repo": "org/plugin" }`): the plugin has its own repository. Use it when a plugin has different owners, a separate release cadence or its own issues.
- **A git subdirectory** (`{ "source": "git-subdir", "url": "org/monorepo", "path": "tools/plugin" }`): the plugin is a folder inside a larger repository, such as a monorepo, and you do not want to move it. The `url` takes a git URL or an `owner/repo` shorthand.
- **A git URL**, **an archive** (a zip fetched over HTTPS), **an npm package** and **a command** (a directory produced by running a command): the remaining forms, for hosts and build pipelines that are not plain git.

The second lab task, `describe_source`, normalises these to a kind and a one-line detail, and raises when a needed field is missing, naming the field (`git-subdir: missing path`). Writing that table taught me something about the format: the shorthand string means "relative path", while a dictionary always carries a `source` key naming its kind, so a typo in the kind is a different error from a missing field, and the function keeps them apart.

#### Choosing

A decision rule that holds up: **start relative, move out when you have a reason.** The reasons are separate ownership (someone else maintains it), separate versioning (it releases on its own schedule), or reuse (several marketplaces list it). Splitting early adds repositories to manage for no gain.

Pinning is available for the repository-based kinds: you can point at a branch, tag or commit, so a marketplace entry can say exactly which revision of a plugin it ships. A moving branch gives you fast change and no guarantees; a tag or commit gives you a fixed, reviewable artefact. For anything others depend on, pin.

#### Strict mode

There is one more switch on entries, `strict`, which defaults to true. A plugin can have its own `plugin.json`, and an entry can also declare components (commands, agents, skills, hooks, output styles). In strict mode the entry's components are **added** to the manifest's; and for hooks, the entry's matchers for an event **replace** the manifest's for that event. With `strict` false, declaring the same kind of component in both places is a conflict and the plugin fails to load with a "conflicting manifests" error. When there is no `plugin.json` at all, the entry is the manifest. Most marketplaces never need this: leave components in the plugin where they belong.

**Try it.** Classify your own plugins: which would you list by relative path and which by repository, and why?

## 3
### The name users type

When someone runs `claude plugin install demo-tools@team-market`, two names are in play. The marketplace's `name` is the part after the `@`. The **entry's** `name` is the part before it. That entry name is the **install id**. The third diagram node is the lookup.

The plugin's own manifest also has a `name`, and that one is the **prefix on every skill** (`/demo-tools:review`). Ideally the two are identical, and the simple rule is to keep them identical. If they differ, installing by the manifest's name fails: the marketplace has no entry by that name. The error text I got when the marketplace was not added at all was explicit: `Plugin "demo-tools" not found in marketplace "team-market". No marketplace by that name has been added.` followed by what to do (ask for the source, add it, install again). Good error messages are part of shipping, and you can borrow their shape for your own README.

The third lab task, `find_plugin`, is the lookup in order: parse the reference, find the marketplace, find the entry, then compare the entry name with the manifest name and raise a message that tells you to use the same name in both. A malformed reference is a different kind of error (`ValueError`) from "not found" (`LookupError`), so a caller can tell a typo from an absence.

#### Where the records live

After I added a marketplace and installed from it in a scratch home directory, the settings file had two additions: an `extraKnownMarketplaces` entry describing the marketplace's source, and an `enabledPlugins` map with `"demo-tools@team-market": true`. Those are the same settings a team can **commit to a project** so that everyone's Claude Code knows which marketplace to offer and which plugins the project expects. Installed plugins and the marketplace list are also tracked in files under `~/.claude/plugins/`, along with a cache of fetched copies.

#### Common mistakes

- **Source paths written relative to `.claude-plugin/`.**
- **A `..` anywhere in a source.**
- **Entry name different from the manifest name.**
- **Listing a directory that is not there.**
- **Unpinned third-party sources.**
- **Using `.` instead of `./` to add a local marketplace.**
- **Setting `strict: false` and declaring components twice.**

#### A worked scenario

Dmitri's team keeps six plugins in one repository, `plugins/<name>/`, with a marketplace file at the root. A seventh, written by the data team, lives in their own repository, so it is listed with a GitHub source pinned to a release tag. CI validates the marketplace and runs the lab-style checks: every relative directory exists, names are unique, entry names match manifest names. A new engineer is told to run one command to add the marketplace and one to install the review plugin at project scope. The project's committed settings list the marketplace, so Claude Code already knows where to find it. When the data team ships a fix, Dmitri changes one line, the pinned tag, in a pull request; a reviewer sees exactly which revision the team will now run.
