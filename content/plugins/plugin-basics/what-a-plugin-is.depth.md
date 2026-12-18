## Why a unit of distribution

Configuration scattered across repositories has no version, no owner and no upgrade path. A plugin turns it into a package: a name, a version, an install command, an enable switch and an uninstall that removes everything it added. The trade is a layer of indirection: the files you edit are no longer the files that run, because installed plugins execute from a cache copy. Teams that treat the plugin like a library, with a source repository and releases, avoid the confusion; teams that edit the installed copy lose their changes at the next update.

## The manifest as an interface contract

The manifest is the contract between author and runtime. Required name, optional everything else, strict validation of paths and reserved names, tolerant stripping of unknown keys. Tolerance helps forward compatibility (a newer manifest loads on an older runtime) but hides typos, which is why `--strict` exists for CI. Set a `version` deliberately: it pins updates, so an author who forgets to bump it ships changes nobody receives, and one who omits it lets every commit count as a new version, depending on the source type.

## Namespacing as collision control

Prefixing by plugin name prevents collisions between plugins and with user configuration, at the price of longer names. It also makes provenance visible. For agents, the prefix appears in transcripts and in places where you might filter by agent name, so naming a plugin well is part of its interface.

## Context cost as a design constraint

Every enabled plugin adds its skill and agent names and descriptions to the context on every turn, whether or not any of them is used. Ten plugins with five skills each mean fifty descriptions competing for attention and tokens in every conversation. The cost is paid by the user, not the author, so authors should treat description length as a budget: say when the skill applies in one or two sentences, avoid listing synonyms, and split a plugin when its parts serve different audiences. `claude plugin details` reports the inventory and projected cost, and the in-session skill report shows which skills were actually used, so unused ones can be removed. A plugin nobody invokes is pure overhead.

## Review and trust

A plugin is code that runs with the user's permissions. Hooks run shell commands on events; MCP servers are processes with network access; executables in `bin/` are placed on the Bash tool's path. Before installing someone else's plugin, read its hooks file and its servers, and check whether it declares the network hosts it contacts. When writing one, do the reader the courtesy of keeping hooks small, naming scripts clearly and documenting in the README what runs and why. A plugin that explains itself is easier to approve than one that does not.

## Evolving a manifest

Start with the fields you need: name, version, description, author, license. Add `engines` when you rely on a feature of a recent Claude Code release, so older installs fail clearly rather than half-working. Add `dependencies` only when another plugin is genuinely required. Resist inventing fields: unknown keys are stripped, so a custom field gives a false sense of configuration, and `--strict` flags it.

## Decisions and trade-offs

One plugin or several: a single plugin is easier to install and version, but it drags its whole context cost into every session where one part is wanted. Splitting by audience (the review tools, the deploy tools) lets people enable only what they use. Skills versus commands: skills carry richer metadata and load by description; commands are flat prompts. Defaults versus manifest paths: defaults are readable by anyone, custom paths are flexible and easy to get wrong.

## How it fails

Plugins fail to load or silently do nothing for a short list of reasons: components placed inside `.claude-plugin/`, paths without `./`, a name that breaks the `name@marketplace` form, a hooks file without its wrapper, a manifest that is not valid JSON, or an `agents` path that replaced the default folder. All are caught by `claude plugin validate`, which is why running it belongs in every contributor's loop.

## In production

Teams keep plugins in a repository with a README, a license, a changelog and CI that runs `claude plugin validate --strict`. They treat the description fields as user interface, keep each plugin's context cost visible with `claude plugin details`, and review hooks and MCP servers in a plugin as they would a dependency, because they run code on the user's machine.

## Interview angles

- "What is a Claude Code plugin?" A directory with an optional manifest that bundles skills, agents, hooks, servers and more, installed and updated as a unit, with its components namespaced by plugin name.
- "Where do the components go?" At the plugin root in default folders; only the manifest belongs in `.claude-plugin/`.
- "What are the costs of an enabled plugin?" Names and descriptions in context every turn, plus any hooks and servers that run in every session.
- "How would you catch a broken plugin before release?" `claude plugin validate --strict` in CI.
- "Why namespace components?" To avoid collisions between plugins and with local configuration, and to show provenance.
