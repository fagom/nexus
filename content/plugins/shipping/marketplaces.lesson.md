---
title: Marketplaces
level: advanced
minutes: 12
summary: One small file turns a repository into a place that others can install from. How to build, host and look after it.
outcomes:
  - Create a marketplace and install from it locally
  - Choose where each plugin's files should live
  - Give a team access to a private marketplace
key_points:
  - A marketplace is a list in a file. Hosting it means pushing a repository.
  - Paths in the list start at the top of the repository, not at the file.
  - Keep the entry's name and the plugin's own name the same.
  - Whoever can clone the repository can install from it.
references:
  - {kind: docs, title: Create a marketplace, url: "https://code.claude.com/docs/en/plugins/create-marketplace", source: Claude Code docs, minutes: 12, why: "The whole loop on your own machine, before anyone else is involved."}
  - {kind: docs, title: Host and maintain a marketplace, url: "https://code.claude.com/docs/en/plugins/host-marketplace", source: Claude Code docs, minutes: 20, why: "Private access, release channels, renames and company-wide rollout."}
  - {kind: video, title: "Claude Code Plugins: Share Your Setup With Your Team", url: "https://www.youtube.com/watch?v=RwAS_3gLHrU", source: Joe Rhew, minutes: 12, why: "A practical walk from copied skills to a shared marketplace."}
interview:
  - q: Should a team keep all its plugins in one repository, or one repository for each?
    level: intermediate
    a: One repository is easier for most teams. One review process, one history, and a relative path as the source. Separate repositories make sense when plugins have different owners or access rules, or when a plugin should live next to the product it serves. The marketplace can point to those with a source object, so people still add only one marketplace.
  - q: A colleague can add your private marketplace by hand, but the automatic update fails. What's going on?
    level: advanced
    a: Access uses the git credentials on their machine, and Claude Code runs git without prompting. If the credential helper has to ask for a password or a passphrase, nobody is there to answer. The fix is to store the credential, for example with gh auth setup-git, or load the SSH key in the agent.
---
`release-kit` works on Priya's laptop. Now thirty people should have it, and get the fix when she makes one. The word "marketplace" sounds like a big step. It's a file with ten lines.

## The list

A marketplace is a repository that contains `.claude-plugin/marketplace.json`:

```text
acme-plugins/
├── .claude-plugin/
│   └── marketplace.json
└── plugins/
    ├── release-kit/
    └── db-tools/
```

```json
{
  "name": "acme-tools",
  "owner": { "name": "Acme Platform team" },
  "plugins": [
    {
      "name": "release-kit",
      "source": "./plugins/release-kit",
      "description": "Release notes, customer review, branch guard"
    },
    {
      "name": "db-tools",
      "source": "./plugins/db-tools",
      "description": "Migrations the way we write them"
    }
  ]
}
```

Three things are needed: a `name`, an `owner`, and the list. Each entry says what the plugin is called and **where its files are**.

:::note
kind: warning
title: Two slips that cause most failed installs
text: |
  **The path.** It starts at the top of the repository, not at the `.claude-plugin` folder where the file sits. So it's `./plugins/release-kit`, and never `../plugins/release-kit`.

  **The name.** The entry's `name` and the `name` in the plugin's own manifest should be identical. If they differ, people type one and see the other.
:::

## Try it on your own machine

You don't have to publish anything to test this. A folder on your disk can be a marketplace:

```bash
claude plugin validate ./acme-plugins
claude plugin marketplace add ./acme-plugins
claude plugin install release-kit@acme-tools
claude plugin list
```

Go through this once **as your user would**. Validation catches mistakes in the file. Only a real install finds a wrong repository name or a path to a folder that doesn't exist.

:::order
prompt: Bring the marketplace to the team. What's the right order?
items:
  - Validate the marketplace file
  - Add it from your disk and install a plugin
  - Start a session and use the plugin
  - Push the repository
  - Install it on a second machine, from the pushed version
  - Send everyone the two commands
why: "Each step can fail in its own way. The second machine matters most: it doesn't have your files, your paths or your access."
:::

## Hosting is pushing

Push the repository and you're done. Your colleagues run:

```bash
claude plugin marketplace add acme/plugins
claude plugin install release-kit@acme-tools
```

The short form `acme/plugins` means GitHub. For any other server, give the full address.

:::slides
title: Who fetches what
nodes:
  u: user 0,1.5 Colleague
  m: doc 4,1.5 acme/plugins | the list
  a: blob 8.4,0 plugins/release-kit | same repository
  b: blob 8.4,3 another repository
frames:
  - title: Adding the marketplace
    text: Claude Code clones the repository with the colleague's own git access. If they can't clone it, they can't add it.
    links: ["u ~> m: clone"]
  - title: Installing from the same repository
    text: A relative path. The files are already there and are copied into the plugin cache.
    links: ["m ~> a: ./plugins/release-kit"]
  - title: Installing from somewhere else
    text: The entry can point to another repository. The team still adds only one marketplace.
    links: ["m ~> b: github, sha"]
:::

### Private means private

There's no user list to maintain. **Whoever can clone the repository can install from it.** Make it private, and the marketplace is private.

One detail costs people an hour. Claude Code runs git **without asking questions**. If your git normally pops up a window for a password, that window won't appear, and the command fails. Store the access first, for instance with `gh auth login` followed by `gh auth setup-git`.

## Where should the files live?

:::compare
title: Common sources
tabs:
  - label: Relative path
    text: |
      `"./plugins/release-kit"`

      The plugin lives in the marketplace's repository. One pull request, one review, one history. **The best start for a team.**
  - label: Another repository
    text: |
      `{ "source": "github", "repo": "acme/checkout", "sha": "…" }`

      For plugins with their own owners, and for outside plugins that you've reviewed. Pin those to a commit.
  - label: A folder in a big repository
    text: |
      `{ "source": "git-subdir", "url": "acme/monorepo", "path": "tools/release-kit" }`

      The plugin sits next to the code it serves, and changes together with it.
  - label: Archive or npm
    text: |
      A zip file over HTTPS, or an npm package. Useful for people without git access.
:::

You can also keep a plugin and its marketplace file in **one** repository, with `"source": "./"`. That's the usual form for a single public plugin.

:::quiz
questions:
  - q: "`marketplace.json` is in `.claude-plugin/`, and the plugin is in `plugins/db-tools/`. What's the right source?"
    options: ["`../plugins/db-tools`", "`/plugins/db-tools`", "`db-tools`", "`./plugins/db-tools`"]
    answer: 4
    why: "Paths start at the top of the repository. Anything with `..` is refused."
  - q: "How do you give a new contractor access to your private marketplace?"
    options: ["Add them in marketplace.json", "Give them read access to the repository", "Send them a token for Claude Code", "Make it public for a day"]
    answer: 2
    why: "Access to the repository is the access control. When they leave, removing it there is enough to stop updates and new installs."
:::

## Reaching everyone

Two commands are two chances to forget. There are ways to need none:

- **For one repository.** Run `claude plugin marketplace add acme/plugins --scope project` there and commit the settings file. Everyone who trusts the folder has the marketplace registered.
- **For the company.** An administrator registers the marketplace and switches plugins on in managed settings. New people have them on their first day.
- **For the world.** Anthropic has a public directory that people browse on claude.ai. Plugins are submitted through a portal and reviewed. It suits plugins for a general audience.

## The name is a promise

People's settings now say `release-kit@acme-tools`. Change either half and their plugin is gone. If you want a nicer label, use `displayName`. If a name really has to change, tell the marketplace:

```json
"renames": {
  "release-kit": "ship-kit",
  "old-linter": null
}
```

Those who had the old one are moved to the new one, and `null` says that something was removed for good. Never delete old lines from this map. Someone may come back from half a year of leave.

:::video
youtube_id: RwAS_3gLHrU
title: "Claude Code Plugins: Share Your Setup With Your Team"
channel: Joe Rhew
minutes: 12
why: "Recorded early in 2026, so some screens look different now. The path from copied skills to a shared marketplace is the same."
:::

:::think
prompt: |
  Three months later the marketplace has 26 plugins from nine teams. Some haven't been touched since the first week. What would you put in place?
answer: |
  Mostly ownership. Each entry needs a person or a team who answers for it, and the repository can enforce that with a CODEOWNERS file, so that a change to a plugin asks its owners for review. In CI, validate the marketplace and run each plugin's evals when it changes. Twice a year, look at which plugins are used and ask the owners of the others. Remove what nobody claims, with a `null` in `renames`. A short README that says which five plugins a new person should start with does more for people than any amount of tidying.
:::
