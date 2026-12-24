---
title: Debugging a plugin that doesn't work
level: advanced
minutes: 12
summary: Five questions, always in the same order, that lead you to the cause without guessing.
outcomes:
  - Find out at which stage a plugin is stuck
  - Explain why something works for you and fails for others
  - Fix the usual problems with skills, hooks and servers
key_points:
  - Ask in order. Is it on, on disk, loaded, chosen, and doing the right thing?
  - The Errors tab in /plugin and claude plugin list answer most questions.
  - Works for me usually means a path, a missing program or a missing setting.
  - Test the way your users install, and not only with --plugin-dir.
references:
  - {kind: docs, title: Troubleshoot plugins, url: "https://code.claude.com/docs/en/plugins/troubleshooting", source: Claude Code docs, why: "Search this page for the exact message that you see. It's sorted by stage."}
  - {kind: docs, title: Debug your configuration, url: "https://code.claude.com/docs/en/debug-your-config", source: Claude Code docs, minutes: 10, why: "The commands that show what a session has really loaded."}
  - {kind: docs, title: "Create a plugin: test and debug", url: "https://code.claude.com/docs/en/plugins/create", source: Claude Code docs, minutes: 8, why: "The checks in the order the docs recommend."}
interview:
  - q: A plugin works with --plugin-dir and fails after a marketplace install. What are the usual causes?
    level: advanced
    a: With --plugin-dir the original folder is used, and after an install a copy in the cache. So anything outside the plugin's folder is missing, such as a shared script one level up. Fixed paths point to the wrong place. Files that git ignores, like built code or node_modules, were never published. And a setting may not have been asked for, because a shell install doesn't open the form.
  - q: How do you tell a skill that isn't loaded from a skill that isn't chosen?
    level: intermediate
    a: I type its full name. If the command exists, it is loaded and the problem is the description. If it isn't in the list, it is a loading problem, and I look at the Errors tab, the folder structure and the validation output. They look the same to a user, since in both cases Claude just doesn't use it, but the fixes have nothing in common.
---
"The plugin doesn't work." You'll get this message, and it will contain nothing else. The good news is that a plugin passes through the same stages every time, so you can find the broken one by asking **five questions in order**.

## The five questions

:::slides
title: Where is it stuck?
nodes:
  a: doc 0,1.5 1. On? | settings
  b: cache 3.2,1.5 2. On disk? | cache
  c: llm 6.4,1.5 3. Loaded? | session
  d: search 9.6,1.5 4. Chosen? | description
  e: tool 9.6,4 5. Right result?
frames:
  - title: "1. Is it switched on?"
    text: "`claude plugin list` shows each plugin with its status. Perhaps it's disabled in this project, or on for another scope."
    links: []
    hot: [a]
  - title: "2. Is it on this machine?"
    text: The project's settings may say “on” while nobody has installed it here. The list shows that too.
    links: ["a ~> b: install"]
  - title: "3. Did the session load it?"
    text: Type `/plugin`. The **Installed** tab shows the parts that were found, and the **Errors** tab says what failed and why.
    links: ["b ~> c: /reload-plugins"]
  - title: "4. Does Claude choose it?"
    text: Type the skill's full name. If that works and ordinary requests don't, the description is the problem.
    links: ["c ~> d: request"]
  - title: "5. Does it do the right thing?"
    text: Only now look at the content, meaning the steps in the skill and the logic of the script.
    links: ["d ~> e: run"]
:::

People like to start at question 5 and rewrite the prompt for an hour, for a skill that was never loaded. Starting at 1 takes one minute.

:::sort
prompt: Which question does each symptom belong to?
buckets: ["On or on disk", Loaded, Chosen, Right result]
items:
  - {text: "“path not found” on the Errors tab", into: Loaded, why: "The plugin is there, but one of its parts couldn't be read."}
  - {text: "A new colleague doesn't see it at all in this repository", into: "On or on disk", why: "The project setting came with git, but the files didn't. They have to install it."}
  - {text: "`/release-kit:notes` works, but plain requests are ignored", into: Chosen, why: "It's loaded. The description doesn't match how people ask."}
  - {text: "The notes list internal changes", into: Right result, why: "Everything works except the instructions."}
:::

## “It works for me”

The most common report from others, and the cause is nearly always the same. **You run your folder. They run a copy.**

:::compare
title: What's different on their side?
tabs:
  - label: Files are missing
    text: |
      Only the plugin's own folder is copied. `../shared/util.sh` doesn't come along.

      And whatever git ignores was never published: compiled code, `node_modules`, a local `config.json`.

      **Fix:** keep everything inside the plugin. Commit what users need, or install it on first start.
  - label: The path is wrong
    text: |
      You wrote `/Users/priya/…` or `./scripts/…`. The second is searched in the **user's project** and not in your plugin.

      **Fix:** `${CLAUDE_PLUGIN_ROOT}/scripts/…`, in quotes.
  - label: A program is missing
    text: |
      `jq`, `prettier`, a language server. You installed it two years ago and have forgotten about it.

      **Fix:** check for it in the script, and list it in the README.
  - label: A setting is missing
    text: |
      They installed from the shell, where no form appears.

      **Fix:** tell them to run `/plugin configure release-kit`.
:::

One test finds all four before your users do. Install the plugin **from the marketplace**, on another machine or in a clean container, with a user account that has nothing set up. Ten minutes there saves thirty people an hour.

:::quiz
questions:
  - q: "A hook's command is `./scripts/guard.sh`. It works in your plugin's folder and nowhere else. Why?"
    options: ["The script isn't executable", "The relative path is looked up in the project that is open", "Hooks need absolute paths to `/usr/bin`", "The matcher is wrong"]
    answer: 2
    why: "While developing, you had the plugin's own folder open, so it happened to fit. Use the plugin root variable."
  - q: "You edited a hook in a running session, and nothing changed. What's the first thing to try?"
    options: ["Reinstalling Claude Code", "Raising the version", "Deleting the cache", "`/reload-plugins`"]
    answer: 4
    why: "The session still has the old definition. Reload first, and then look at the Errors tab."
:::

## Typical patients

**The skill isn't there.** Is it at `skills/<name>/SKILL.md`, at the top level and not inside `.claude-plugin`? Is the file name in capitals?

**The hook never fires.** Is the script executable? Does the matcher fit, with capital letters and the long names for server tools? Remember that a hook that exits with 0 shows nothing at all. Start with `claude --debug` to see whether it ran.

**The server doesn't connect.** Type `/mcp`. Then run the server's command by hand in a terminal, and you'll see the real error at once. If it speaks over standard output, make sure that nothing else prints there. A single friendly `console.log("started")` breaks the protocol. Send such messages to standard error.

**It's an old version.** See the last lesson. The number wasn't raised, or updates are off.

**Everything's odd.** Start with `claude --safe-mode`, which leaves your customisations out. If the problem is gone, one of your plugins causes it. Then switch half of them off, see if it persists, and halve again. With 16 plugins you'll find it in four rounds.

:::order
prompt: A user writes “your hook doesn't do anything”. What do you ask, and in which order?
items:
  - "What does `claude plugin list` show for it?"
  - "Is there anything on the Errors tab of `/plugin`?"
  - "Which tool call did you expect it to react to?"
  - "What does the debug log say when that happens?"
  - "What does the script print when you run it by hand with the same input?"
why: "From the outside to the inside. The first two answers settle most cases, and anyone can give them without knowing your code."
:::

## Make it easy for the next person

Every support question tells you something is missing in the plugin. Three small things prevent most of them:

- A **README** with the needed programs, the settings and one example that shows success.
- **Messages that help.** "release-kit needs `jq`. Install it with `brew install jq`" instead of "command not found".
- A **check in CI**: `claude plugin validate --strict`, and an install from a clean container.

:::note
kind: tip
title: Let Claude read the log
text: "Run a session with `--debug`, reproduce the problem, and then ask Claude in a second session to read the log and explain it. Logs are long and dull, and models are patient readers. Ask it to quote the line that proves its explanation."
:::

:::think
prompt: |
  Five people have the plugin, and for one of them the branch guard lets a push through. The Errors tab is empty, and the version is right. What do you suspect?
answer: |
  The plugin is loaded, so think about the script. It ran and failed with a code other than 2, or it decided that nothing was wrong. A missing program is the classic cause: if the script uses `jq` and this person doesn't have it, the script stops with code 127, and the push goes ahead without a message. The debug log shows this. The repair has two halves. Help this person now, and change the script so that a guard that can't do its check **blocks** and says why. Otherwise the next one won't even notice.
:::
