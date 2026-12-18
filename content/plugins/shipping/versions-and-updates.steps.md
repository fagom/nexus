## 1
### A version is a pin

The `version` field in `plugin.json` looks like documentation and behaves like a control. The first diagram node is the field. It is a string, and Claude Code does not require it to be semantic versioning, but **setting it pins the plugin to that version until you change it**. The consequence is what catches authors out: if you edit a skill, push, and forget to bump the version, installed users see no new version, so they get nothing. The edit is real and invisible.

So the habit is: **every change users should receive comes with a version bump**, and every bump is deliberate. Semantic versioning gives the bump a meaning, and the first lab task, `bump`, implements it strictly. Given `MAJOR.MINOR.PATCH`, a major bump resets minor and patch to zero, a minor bump resets patch, and a patch bump just increments. It raises on anything that is not three non-negative integers, because a sloppy version string is exactly the kind of mistake that silently breaks updates. The check includes `0.9.9` going to `0.10.0` on a minor bump, which catches the classic string-comparison bug where "0.10.0" sorts before "0.9.0".

#### Where versions can live

A version can be written in `plugin.json` and also in the marketplace entry. When both exist and differ, which wins? The CLI states it plainly when you try to release: **`plugin.json` wins at install time**, so it tells you to update the marketplace entry (or remove its version) before tagging. The simplest policy is to set the version in `plugin.json` only and leave it out of the entry, so there is nothing to disagree.

#### How users receive an update

It depends on who runs the marketplace. Auto-update is **on by default** for official marketplaces and claude.ai marketplaces, and **off** for community, third-party and local ones. With it off, a marketplace refresh updates only the listing; installed plugins stay on their current version until the user runs `claude plugin update <plugin>@<marketplace>`, and the update command notes that a restart is required to apply it. For a marketplace served from a local directory, edits are read directly and need no version change at all, which is why local testing feels different from the real thing.

**Try it.** What version is your plugin at, and what is the last change you made without bumping it? Did anyone get it?

## 2
### Check, tag, push

A release is a version plus a commit that you can name later. In git, a **tag** names a commit. For a marketplace repository that holds many plugins, a bare `v1.2.0` is ambiguous, so the convention is **`{name}--v{version}`**, such as `demo-tools--v0.1.0`. The second diagram node is the tag.

Claude Code has a command for it: `claude plugin tag [path]`. I ran it in a scratch git repository. In its dry-run mode it printed the plugin name, the version and where it came from (`plugin.json`), which marketplace entry it matched, the tag it would create and the exact `git tag -a` and `git push` commands it would run, and it created nothing. Its options are small and sensible: `--dry-run`, `--message` for the annotation (with `%s` standing for the version), `--push` to push the tag to a remote, `--remote`, and `--force`.

More importantly, it **refuses** two things, and I triggered both. When I made the marketplace entry say `0.2.0` while `plugin.json` said `0.1.0`, it stopped with a version mismatch error and told me which side to fix. When I left an uncommitted change under the plugin, it stopped and told me to commit first, so that the tag points at the version I intend to release. The `--force` flag skips the dirty-tree and tag-already-exists checks, and the right instinct is to rarely use it.

The second lab task, `release_check`, is the same logic: build the tag from the manifest, then collect errors in a fixed order. No version in `plugin.json` means no tag at all. A marketplace entry that carries a different version is a mismatch; an entry with no version is fine. An existing tag and a dirty tree are errors. Putting it in a function lets you run it in CI before a human reaches for the command.

#### A release routine

1. Make the change and update the changelog.
2. Bump the version in `plugin.json` (and the entry, if it has one).
3. Run `claude plugin validate --strict` on the plugin and the marketplace.
4. Commit.
5. `claude plugin tag <path> --dry-run`, read it, then `claude plugin tag <path> --push`.
6. Tell users, with the capability diff from the safety lesson.

**Try it.** Run `claude plugin tag --dry-run` on a plugin in a scratch repository. What does it tell you that you had not checked?

## 3
### Choosing the bump

Semantic versioning is a promise about breakage. A **patch** says "nothing you rely on changed", a **minor** says "new things, old things still work" and a **major** says "something you might rely on is gone or different". The third diagram node is the decision. For a plugin, the things users rely on are a little different from a library's API, so it helps to say what they are:

- **Component names.** A skill, command or agent that disappears or is renamed breaks anyone who typed it or whose workflow delegated to it. Removal and rename are **major**.
- **Options.** A removed option, or one whose type changed, breaks stored values. A new option **without a default** that is required breaks every existing install until the user answers. Those are **major**. A new optional option with a default is **minor**.
- **New capability.** A new skill, agent, hook or server is **minor**. It changes what the plugin does, which the user may want to review, but nothing existing stops working.
- **Fixes and wording.** A corrected description, a bug fix in a script, an updated instruction: **patch**.

Some changes are judgement calls. Changing a description changes routing, which can change what happens for the same request, so a significant rewording deserves at least a minor and a note. Adding a hook that blocks something new changes behaviour users see, and I would treat it as minor at least, and call it out.

The harder lab task, `suggest_bump`, encodes the rules on inventories with skills, agents, hooks, servers and typed options. Anything that was present and is gone is major; a changed option type is major; a new required option is major; otherwise anything added is minor; otherwise patch. The check includes order-insensitivity (reordering skills is a patch, not a change) and the multi-way case where an option is removed entirely. It is a suggestion: a human decides, since the function cannot see that a skill's behaviour changed completely under the same name.

#### Changelogs

A line per release, written for users: what changed, what they must do, what capability was added. Link to the capability diff. Users decide whether to update based on that line.

#### Common mistakes

- **Changing content without bumping the version.**
- **Different versions in `plugin.json` and the entry.**
- **Tagging with uncommitted changes**, so the tag does not match what shipped.
- **A major change shipped as a patch.**
- **A new required option with no default.**
- **Comparing version strings as text.**
- **Using `--force` to get past a check you do not understand.**

#### A worked scenario

Ines maintains `review-kit` at 1.3.2. A user reports that the `ship` skill is too eager. She tightens its description and fixes a script bug: `suggest_bump` says patch, and she releases 1.3.3. A month later she adds a `deploy` skill and an optional `region` option with a default: minor, 1.4.0. Then she renames `ship` to `release` and removes an old option: major, 2.0.0, with a changelog line telling users what to type now. For each she runs the check function in CI, then `claude plugin tag --dry-run`, then the real tag. A third-party marketplace user who had pinned `review-kit--v1.3.3` is untouched by 2.0.0 until they choose to update, which is the point of pinning.
