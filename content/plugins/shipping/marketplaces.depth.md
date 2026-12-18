## A marketplace is an index with a trust model

A marketplace file is small, but it carries a promise: every entry is something the owner is willing to have installed on a colleague's machine. That makes the marketplace repository a security-relevant artefact. Changes to it, especially to a `source` or a pinned revision, should be reviewed as dependency changes are reviewed. Restrict who can merge, require review on the file, and treat a change that redirects an entry to a different repository as a significant event, because it changes whose code runs.

## One marketplace or many

A single marketplace is simple to document and review. Several marketplaces, split by audience or trust level (an internal one and a vetted external one), let you apply different rules to each: stricter review and pinning for the external one, faster change for the internal one. Avoid a marketplace that mixes plugins you maintain with plugins you merely mirror, because users cannot tell the difference and neither can your review process.

## Source types as operational choices

Each source type has operational consequences. A relative path couples the plugin's release to the marketplace's. A repository source decouples them and adds a repository, permissions and a release process to maintain. A subdirectory source lets a monorepo stay a monorepo but fetches more history than the plugin needs. Archive and package sources fit build pipelines that produce artefacts, and make provenance a question of how the archive was built. Whatever you choose, record the choice and why, because the next maintainer will otherwise guess.

## Validation as a gate

The validator covers syntax, required fields, name rules, path rules and each relative plugin's manifest. It does not cover everything a user will hit: a missing source directory passes. Add your own checks in CI for what you care about: directories exist, names are unique, entry names match manifests, versions agree, every plugin has a README and a license, and every plugin passes its own strict validation. Run the directory profile of the validator if you intend to publish to a public catalogue.

## Documenting installation

A marketplace is only useful if people can find and use it. Put the add command, the install commands and a table of plugins with one-line descriptions in the repository README. For project plugins, show the exact settings snippet to commit and the single command each teammate runs once. Say which scope you recommend and why. Note how updates arrive, since that depends on the marketplace's auto-update default, and where to report problems. Documentation is part of the release: a plugin nobody can install is not shipped.

## Migrating a marketplace

Marketplaces change homes: a repository is renamed, or plugins move from relative paths to their own repositories. Because users hold the marketplace's name and source in their settings, a move should be announced, the old location kept working for a transition period, and the new source documented. Keep entry names stable across the move so that installed plugins keep their identity and updates continue to flow.

## Decisions and trade-offs

Monorepo versus many repositories: coordination and review versus independence and access control. Pin versus follow: reproducibility versus freshness. Strict versus non-strict entries: a clear single source of truth versus flexibility that creates conflicts. Descriptions in the entry versus in the manifest: the entry description is what browsers show first, so write it for choosing, and keep it consistent with the plugin's own.

## How it fails

Marketplaces fail through paths relative to the wrong directory, names that do not match, sources that do not exist, unpinned moving references, conflicting component declarations, and silent redirection of an entry to a different source. A reader who cannot install usually sees "not found in marketplace", which has only a few causes, all listed above.

## In production

Teams validate the marketplace in CI, add custom checks for what the validator allows, require review on changes to sources, pin third-party plugins, publish install instructions in a README, commit the marketplace to project settings for project plugins, and keep a changelog per plugin so updates can be reviewed.

## Interview angles

- "What is a plugin marketplace?" A catalogue file listing plugins and where to fetch each, which users add and then install from.
- "What are the source types?" Relative path, GitHub, git subdirectory, git URL, archive, npm and command.
- "Why must the entry name match the manifest name?" The entry name is the install id and the manifest name is the skill prefix; a mismatch makes installs by the manifest name fail.
- "What does the validator miss?" A source directory that does not exist, and duplicate names, which you should check yourself.
- "How do you pin a third-party plugin?" Point the entry at a tag or commit rather than a moving branch.
