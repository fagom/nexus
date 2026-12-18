## 1
### The standing cost

Every plugin you enable charges you a small amount on every turn of every conversation, whether or not any of it is used. The first diagram node is that charge. It is the names and descriptions of the skills and agents it provides, which sit in the context so the model can choose among them, and the tool descriptions of any servers it starts. A plugin with a short list costs little. A plugin with thirty skills, each with a three-line description, can cost thousands of tokens before the user has typed a word.

This is a design constraint, and it is the author's to manage because the user pays it. The CLI can show it: `claude plugin details <name>` prints a plugin's component inventory and its **projected token cost**, and the plugin pages show a context cost for plugins in some marketplaces. Use that number, and treat growth in it as something to review at each release, like binary size.

The first lab task, `context_cost`, estimates it with the common rule of thumb of about four characters per token. It counts each component's name plus its description, rounds up per item, and returns the per-item figures and a total. A rule of thumb is deliberately crude: real tokenisation differs, and the true cost also includes framing text. But the *shape* is right, and it tells you which components are heavy and how the total scales. The check pins down the rounding (a four-character item costs one token, a five-character one costs two) so your estimate does not drift.

#### Ways to spend less

- **Shorter descriptions.** One or two sentences with what and when.
- **Fewer components.** Merge near-duplicate skills.
- **Split the plugin.** Put a rarely used, heavy capability in its own plugin that people opt into, or set it off by default.
- **Move detail to the body.** The body loads only when chosen.
- **Lean servers.** Few, well-described tools instead of many overlapping ones.

#### Beyond the number

Cost is also attention. A crowded list makes choosing harder for the model, which is a quality cost on top of the money. So the right question is not "can I afford this description?" but "does this component earn its place in every conversation?" The in-session skill report, where available, shows which skills actually got used, and an unused one is a candidate for removal.

**Try it.** Run `context_cost` on your plugin's components. Which three items are heaviest, and could each be said in half the words?

## 2
### State that survives updates and mistakes

Hooks and servers often need to remember things: a counter, the time of the last check, a cache of expensive results. Where you put that memory decides whether it survives. The second diagram node is the data directory.

The plugin's installed directory is a **versioned copy**. When the plugin updates, a new copy is installed and the old one is dropped, files and all. Anything you wrote beside the script is gone. So Claude Code gives each plugin a separate directory, referenced as **`${CLAUDE_PLUGIN_DATA}`**, under `~/.claude/plugins/data/`. It is created the first time you refer to it and it **persists across updates**. It is removed when the plugin is uninstalled from its last location, unless the user chooses to keep the data. So: durable across updates, not durable forever, and not a place for the only copy of anything the user would miss. Think of it as a **cache you can rebuild**.

Two rules make state code robust, and the second lab task practises both on an in-memory filesystem so the lab needs no real files.

**Read defensively.** The file may not exist (first run), may be corrupt (a crash, a disk problem, someone's edit) or may hold the wrong shape. `load_state` returns a copy of a default in all three cases and never raises. A hook that crashes because its state file is missing turns a convenience into an outage. Return a **copy** of the default, not the default itself: if every caller gets the same dictionary and one mutates it, the next caller sees the change, a classic and nasty bug that the check pins down with an `is not` assertion.

**Write atomically.** If a hook writes a file and the process is interrupted halfway, the next read finds half a file. Instead write the full content to a temporary file in the **same directory**, then **rename** it over the target. A rename within one filesystem is atomic: readers see the old file or the new one, never a mixture. `save_state` does exactly that, and the check asserts the temporary file is gone afterwards.

#### Concurrency

Several sessions can run at once, and so can several hooks. Atomic rename prevents torn files but not lost updates: two writers can each read, modify and write, and one change vanishes. For counters and similar state, keep the state append-only (one small file per event), use a lock, or accept approximate values. Do not pretend the problem does not exist.

#### Privacy

State lives on the user's machine. Do not store secrets there; use the sensitive option mechanism. Do not store conversation content unless the plugin's purpose requires it and its README says so.

**Try it.** Delete your plugin's state file in a test and run the hook. Does it still work?

## 3
### Versions of stored data

The format of your stored state will change. You add a field, rename one, split a file. Users who installed version 1 have version-1 data, and when they update they will load it with version-3 code. If the code assumes the new format, it breaks on old data, and the breakage appears only for people who upgraded, which is the worst kind to debug. The third diagram node is the chain of migrations.

The standard remedy is to store a **version number** inside the state and **migrate on read**. The harder lab task, `migrate`, shows the shape. A state without a version counts as version 0. A table maps each starting version `n` to a function that turns version `n` into version `n + 1`. The function applies them in order until the state reaches the target, stamping each step, and returns a **new** dictionary so the caller's data is untouched.

Two details matter, and the check pins both. First, **old data must be able to reach the present from any starting point**: the sample migrates from 0, from 1 and from 2 (already current) with the same code. That is why migrations are small single steps rather than one big translation from each old version; with N versions you write N steps, not N-squared paths. Second, **newer data must be refused**. If a user installs version 3, then rolls back to version 2, the stored state is newer than the code understands. Guessing risks corrupting it, so `migrate` raises `state is newer than this plugin`, and a missing step raises `KeyError` naming the version, which is a bug in the plugin that a test should catch before release.

#### Where migrations run

On first read after an update, in whichever hook or server touches the state first. Save the migrated result so the work is done once. Because several processes can race here, make migrations idempotent: running one twice must give the same result as once. Keep the old file until the new one is written, or write the new one atomically as above.

#### Tests

Keep a fixture file for each historical version of your state and a test that migrates every one to the current version. When you change the format, add the next step and the next fixture. That is a small habit that prevents the user-visible failure mode entirely.

#### Common mistakes

- **State beside the script** (lost at update).
- **A crash on a missing or corrupt file.**
- **A shared default dictionary** mutated by callers.
- **Non-atomic writes.**
- **No version in the stored data.**
- **Migrating by overwriting the only copy.**
- **Secrets in state files.**
- **Descriptions that grow with every release**, so the standing cost creeps up.

#### A worked scenario

Rosa's `release-notes` plugin remembers the last tag it summarised, so the next run summarises only newer changes. The first release stored the tag as a bare string in a file beside the script, and a user lost it at every update. Version 0.2 moved it to the data directory and wrote `{"last_tag": "v1.2.0"}`. Version 0.4 wanted a list of tags per repository, so it added `"version": 1` and a migration that wraps the old value. A user who had skipped from 0.1 to 0.4 had no file at all, which the loader treats as default state. Another user downgraded from 0.4 to 0.3 and got the "newer than this plugin" refusal instead of silently corrupted data, and the hook told them to update. At the same time, Rosa checked the standing cost: her five skills' descriptions came to about two hundred tokens, and she cut two near-duplicates so it dropped to a hundred and forty.
