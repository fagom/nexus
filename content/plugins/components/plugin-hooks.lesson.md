---
title: Hooks in a plugin
level: intermediate
minutes: 12
summary: Rules that hold every time, in projects you have never seen. That second half changes how you write them.
outcomes:
  - Ship a hook with a script inside a plugin
  - Write a hook that behaves well in a stranger's project
  - Match your plugin's own server tools correctly
key_points:
  - A plugin's hooks are active in every session, not only when its skills are used.
  - Use a narrow matcher, and leave quietly when the project isn't yours to judge.
  - Quote the path to your script, and make the file executable.
  - A hook runs with the user's full rights. Do as little as possible.
references:
  - {kind: docs, title: "Add components: hooks", url: "https://code.claude.com/docs/en/plugins/components", source: Claude Code docs, minutes: 8, why: "Where the file goes, what the environment holds, and how to quote."}
  - {kind: docs, title: Hooks reference, url: "https://code.claude.com/docs/en/hooks", source: Claude Code docs, why: "Every event and the JSON it sends."}
  - {kind: docs, title: Get started with hooks, url: "https://code.claude.com/docs/en/hooks-guide", source: Claude Code docs, minutes: 25, why: "Working examples to start from, and a section on debugging."}
interview:
  - q: What is different about a hook that you ship to others, compared with one in your own project?
    level: intermediate
    a: It runs in projects I know nothing about, on machines without my tools. So it has to check whether it applies and exit quietly if not, handle a missing program, use the plugin root variable for its path, and never assume a language or a folder. It also runs in every session, so it has to be fast. And since people can't easily edit it, a block needs a message that explains how to go on.
  - q: Your PreToolUse guard depends on jq, which some users don't have. What happens, and what do you do?
    level: advanced
    a: If the script fails with any exit code except 2, the action goes ahead, so the guard silently does nothing. For a guard that is the worst outcome. I'd avoid the dependency, or check for it at the start and exit with 2 and a clear message. For a mere convenience, such as formatting, I'd do the opposite and exit 0.
---
You know hooks from the Claude course: commands that run at fixed moments, whether the model remembers or not. In a plugin they work the same. What changes is **where they run**: in other people's projects, on other people's machines, in every session.

That turns a five-line script into something that needs manners.

## The guard for release-kit

Priya wants one rule to hold without exception: nobody, human or AI, pushes straight to `release/*` from a Claude session. The hook goes in `hooks/hooks.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "\"${CLAUDE_PLUGIN_ROOT}/scripts/guard-branch.sh\""
          }
        ]
      }
    ]
  }
}
```

And the script in `scripts/guard-branch.sh`:

```bash
#!/bin/bash
input=$(cat)

# Not a push? Then this is none of our business.
case "$input" in *"git push"*) ;; *) exit 0 ;; esac

case "$input" in
  *release/*)
    echo "Direct pushes to release branches are off. Push to a normal branch and open a pull request into the release branch." >&2
    exit 2 ;;
esac

branch=$(git branch --show-current 2>/dev/null)
case "$branch" in
  release/*)
    echo "You are on $branch. Make a new branch, push that, and open a pull request." >&2
    exit 2 ;;
esac
exit 0
```

It reads the details from standard input, leaves at once if this isn't a push, and explains what to do **instead** when it blocks. Don't forget `chmod +x scripts/guard-branch.sh`. A script that isn't executable can't run, and a guard that can't run guards nothing.

:::note
kind: insight
title: A net, not a wall
text: "This script reads the text of a command. A push hidden inside another script would slip past. The real protection is a rule on the git server, which nobody can talk their way around. The hook's job is a quick, friendly correction long before that."
:::

## Always on

A common misunderstanding: "the hook runs when someone uses my skill." No. Once the plugin is enabled, its hooks are active **in every session**, whatever the person is doing.

:::slides
title: One plugin, two projects
nodes:
  h: guardrail 4,1.5 Your hook
  a: blob 0,0 Your product | has release branches
  b: blob 0,3 A holiday photo app | has none
  r: llm 8,1.5 Claude
frames:
  - title: In your product
    text: Claude tries to push to a release branch. The hook blocks it and explains.
    links: ["a ~> h: push release/2.4", "h ~> r: exit 2"]
  - title: In a private project, the same evening
    text: The same person, the same plugin, enabled at user scope. Each shell command starts your script here too.
    links: ["b ~> h: npm test"]
  - title: What a polite hook does
    text: It sees that this has nothing to do with it and leaves within milliseconds, without a word.
    links: ["b ~> h: npm test", "h ~> r: exit 0"]
:::

So write for the stranger's project first:

- **Narrow the matcher.** `Bash` instead of everything, `Edit|Write` instead of every tool.
- **Leave early.** Test the cheapest condition first and exit.
- **Look before you act.** A formatter hook should check that the project *uses* that formatter, for example by looking for its config file. Nobody forgives a plugin that reformats their whole codebase.
- **Cope with missing tools.** `command -v prettier` tells you whether a program is there.

:::quiz
questions:
  - q: "Your formatting hook needs `prettier`, and a user doesn't have it. What should the hook do?"
    options: ["Exit with 0 and do nothing", "Exit with 2, so the user installs it", "Install it for them", "Print a warning on each edit"]
    answer: 1
    why: "It's a convenience. Blocking all edits over a missing formatter would be absurd, and installing software unasked is worse."
  - q: "Your guard script crashes and exits with code 1. What happens to the push?"
    options: ["It's blocked", "Claude asks the user", "The session stops", "It goes ahead"]
    answer: 4
    why: "Only code 2 blocks. A guard has to turn its own failures into a 2, or it fails open without anybody noticing."
:::

Those two answers point in opposite directions, and that's the heart of it. **A convenience should fail quietly. A guard should fail loudly.** Decide which one you're writing.

## Matching your own tools

Suppose the plugin also brings a server, and you want a hook on one of its tools. The full name of such a tool is long:

```text
mcp__plugin_release-kit_tracker__create_issue
      └ plugin ┘└ plugin name ┘ └server┘  └ tool ┘
```

The matcher has to fit that whole name. A matcher that says only `tracker` never fires. If a hook on a server tool seems dead, check this first.

## Settings from the user

Your script may need a value that differs from team to team, such as the pattern for release branches. The plugin can ask the user for it, and the next lesson shows how. In a hook it arrives as an environment variable, so a setting named `branch_pattern` becomes:

```bash
pattern="${CLAUDE_PLUGIN_OPTION_BRANCH_PATTERN:-release/*}"
```

The part after `:-` is a fallback for people who never set it.

:::cards
title: When the hook doesn't fire
items:
  - {front: "Is the plugin loaded?", back: "Look in /plugin, on the Installed and Errors tabs. After an edit, run /reload-plugins."}
  - {front: "Is the script executable?", back: "chmod +x, and commit that change. Git remembers it."}
  - {front: "Does the matcher fit?", back: "Tool names are case-sensitive, and server tools need their long name."}
  - {front: "Did it run without your noticing?", back: "A hook that exits with 0 shows nothing. Start with claude --debug and read the log."}
:::

:::think
prompt: |
  A teammate wants a `Stop` hook in the plugin that refuses to finish until all tests pass. In the team's own repository that works well. Should it go in the plugin?
answer: |
  Probably not in this form. The plugin runs in other projects too, where the test command is different, takes twenty minutes or doesn't exist. And the wish to refuse is a strong one to impose on someone else's work. It's better in the settings of that one repository, where it belongs and where the team can see it. If several repositories want it, make it something a project opts into: the hook looks for a small file, say `.release-kit.json`, with the test command in it, and leaves quietly if there is none. Then installing the plugin changes nothing until a project says yes.
:::
