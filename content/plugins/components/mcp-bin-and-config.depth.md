## Plugins as a packaging boundary for capability

Servers, executables and options are what turn a plugin from a set of prompts into a piece of software with dependencies and configuration. That shifts the engineering concerns toward those of a small application: portability across machines, secrets handling, startup cost, least privilege and upgrade behaviour. The questions to ask of a plugin that ships a server are the questions you would ask of any dependency: what does it run, what can it reach, what does it store, and how do you remove it.

## Path hygiene

Every path that leaves the plugin directory is a portability risk. Inside the plugin, use the root variable; for user data, use the data directory; for the user's work, use the project variable; for anything the user must choose, use an option of type directory or file. A plugin that assumes the current working directory, a particular home layout or a globally installed tool will work for its author and nobody else. Test by installing into a clean account or container, with nothing preinstalled.

## Secrets

The credential store exists so that tokens do not land in files that are committed, synced or screen-shared. Use the sensitive flag for every secret, never log resolved secrets (print the masked view), do not pass secrets on command lines where process listings expose them (prefer environment variables), and document where users obtain them and how to revoke them. Rotate on suspicion, not only on schedule. Treat a plugin that asks for a broad token with the suspicion you would give any application asking for broad access.

## Startup and context cost

A stdio server starts a process per session. Slow startup, network calls at launch and large tool lists all tax every session in which the plugin is enabled, including sessions where it is irrelevant. Keep servers lean, make tool descriptions short and precise, expose fewer, better tools, and consider splitting a plugin so heavy parts are opt-in. `defaultEnabled: false` is the lightest opt-in mechanism.

## Executables

A file on the shell path is the simplest extension point and the easiest to abuse. Keep names specific (a collision with a system tool changes behaviour in surprising ways), keep scripts small and auditable, avoid network access unless declared, and prefer interpreters that exist on every supported platform. Remember platform differences: a bash script will not run on a machine without bash.

## Testing a server and its options

Test the server on its own first, outside Claude Code, by starting it and calling its tools with a small client or the protocol inspector. Then test the plugin wrapping: install into a clean account, enable the plugin, supply options, and confirm the tools appear and work. Test the failure paths too: a missing required option, a wrong token, a server that exits at startup. The message a user sees in those cases is part of your product. Log to the data directory while debugging, and never log secrets.

## Upgrading options safely

Once users have supplied values, renaming or removing an option is a breaking change. Add new options with defaults so existing installs keep working, keep old keys for a release if you can map them, and note changes in the changelog. Changing an option's type is the worst case, since stored values no longer fit; add a new key instead.

## Decisions and trade-offs

Server versus executable: a server exposes typed tools the model can discover, at a startup and context cost; an executable is invoked by name from a skill or hook, cheaper but less discoverable. Option versus environment variable: options give a guided prompt and secure storage; environment variables are simpler for automation. Opt-in versus default-on: discoverability versus the cost imposed on everyone.

## How it fails

Plugins fail through absolute paths, missing variables in contexts that do not receive them, secrets in files, servers that cannot start on the user's machine, options with no defaults, keys with invalid characters, undeclared network use, and executables that lost their permissions in packaging.

## In production

Teams test installs on clean machines, keep secrets in the credential store, declare network hosts, keep servers few and lean, pin versions of bundled tools, document every option, and review the plugin's inventory (servers, executables, hosts) at each release.

## Interview angles

- "Why use the plugin root variable?" The install path is not under your control and changes on update.
- "Where does a plugin keep a token?" In a sensitive user option, stored in the credential store.
- "How does a skill call a bundled tool?" By name if it is in `bin/`, which is placed on the Bash path.
- "What is the cost of a bundled server?" A process and a set of tool descriptions in every session where it is enabled.
- "How do you make a heavy plugin opt-in?" `defaultEnabled: false`, or split it out.
