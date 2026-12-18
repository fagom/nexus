## Migration without regression

Converting a working setup is a refactor, and the rule for refactors holds: keep behaviour identical, then change one thing. Convert files first with no edits, confirm the plugin behaves like the original in a clean directory, and only then improve names, descriptions and structure. The main risk is double loading: the original and the plugin both active, so a test that passes proves nothing about which one ran. Test in a directory without the originals, or remove them first.

## Hooks are the sharp edge

Hooks execute code on events and often gate actions, so their conversion deserves the most care. The wrapper key, the three-level nesting and the root variable are mechanical. The subtler issue is path semantics: a script that assumed it ran from the project directory may break when invoked through an installed path. Resolve everything the script touches from the project directory variable or from its own arguments, and keep state in the persistent data directory, never beside the script.

## Validation as a gate

`claude plugin validate` encodes the loader's rules plus a layer of completeness checks, so it catches in seconds what would otherwise surface as a silent no-op. Treat errors as blocking, warnings as review items and `--strict` as the CI default. The directory profile is a useful preview of publication requirements even if you never publish there: a README, a license and an explicit network declaration are good practice anyway.

## Testing hooks without a session

A hook is a program that receives a JSON description of an event on standard input and answers through its exit code and output. That makes it testable without starting Claude Code at all: pipe a sample event into the script and check what comes back. Keep a few sample events in the repository (a Bash tool call that should be blocked, one that should pass) and run them in CI. This catches path mistakes, missing executable bits and wrong exit codes long before a colleague meets them. Remember to test the script through the same path form the plugin uses, with the root variable expanded to your working copy.

## State and the persistent directory

Hook scripts and servers often need to remember something: a counter, a cache, a timestamp. The installed plugin directory is replaced when the plugin updates, so anything written there disappears. The persistent data directory, referenced by the data variable, is created on first use and survives updates; it is removed when the plugin is uninstalled from its last location unless the user asks to keep it. Put caches and state there, keep them small and tolerate their absence, because users can delete them.

## Cleaning up after conversion

After converting, the project may still hold the original files. Decide per file: delete the copy that the plugin now provides, keep project-specific items (a project agent that depends on fields plugin agents ignore, project memory, permissions), and record the change in the repository README so the next person knows where each thing lives. Leaving both active is the most common source of double-running hooks and confusing slash menus.

## Decisions and trade-offs

Convert in place versus start clean: converting preserves proven behaviour; starting clean lets you redesign. Moving every piece versus leaving some in the project: project-specific agents and memory often belong where they are. Hooks in a plugin versus project settings: plugin hooks travel with the plugin and are versioned, project hooks are visible to everyone who clones the repository without an install step.

## How it fails

Typical failures are an unwrapped hooks file, a hook script path that is wrong after install, a script without the executable bit, a duplicate hook from the original configuration, agent fields that the plugin form ignores, and a manifest warning dismissed until it mattered. Each has a cheap preventive check.

## In production

Teams convert once, validate in CI with `--strict`, test hooks by feeding them sample event JSON, record the plugin's version in a changelog and keep the original project configuration only for what is genuinely project-specific.

## Interview angles

- "How do you turn a project's .claude setup into a plugin?" Create the manifest, move skills, commands and agents to the root folders, put hooks in `hooks/hooks.json` under a `hooks` key, switch script paths to the plugin root variable, and validate.
- "What goes wrong with hooks?" A missing wrapper, paths that assume the project directory, scripts that are not executable, and duplicates from the old configuration.
- "Where should a plugin keep state?" In the persistent data directory, because the root directory is replaced on update.
- "What does validate do?" Checks manifest, hooks, skills and agents, and with `--strict` fails on warnings.
