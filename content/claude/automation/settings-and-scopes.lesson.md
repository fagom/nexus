---
title: Settings, scopes and a team setup
level: intermediate
minutes: 11
summary: Know which file wins when settings disagree, what to share with your team, and how to set limits nobody can switch off.
outcomes:
  - Put each setting in the right file
  - Predict the result when two files disagree
  - Design a sensible shared setup for a team
key_points:
  - "From strongest to weakest: managed, command line, project local, shared project, user."
  - Single values override each other. Lists, such as permission rules, are combined.
  - Commit the settings the team needs and keep personal taste out of the repository.
  - Use /status to see which files were loaded before you start guessing.
references:
  - {kind: docs, title: Settings files and precedence, url: "https://code.claude.com/docs/en/settings", source: Claude Code docs, minutes: 15, why: "The rules in full, with worked examples."}
  - {kind: docs, title: All settings, url: "https://code.claude.com/docs/en/settings-reference", source: Claude Code docs, why: "Look up any key, with its default value and an example."}
  - {kind: docs, title: Security, url: "https://code.claude.com/docs/en/security", source: Claude Code docs, why: "The protections built in, and what remains your job."}
interview:
  - q: A developer adds an allow rule to their own settings, but the command is still blocked. Why?
    level: intermediate
    a: Permission lists from all files are combined, and deny wins over allow wherever it comes from. So a deny in the project's or the organisation's settings still applies. They can see every rule and its source with /permissions.
  - q: What would you put in the shared settings of a repository with 20 developers?
    level: advanced
    a: Allow rules for the safe commands everyone runs, deny rules for secrets and production, the formatting hook, and the plugins the project relies on. I would leave out models, themes and personal shortcuts. Limits that must hold for everyone go in managed settings, since anyone can override project settings on their own machine.
---
At some point you'll set something and nothing happens. Usually another file has a stronger opinion. Five minutes spent on how settings combine will save you hours of guessing, and it tells you what to share with your team.

## Four files

Settings are JSON. Where you put them decides who they apply to.

| Scope | File | Applies to |
|---|---|---|
| **User** | `~/.claude/settings.json` | You, everywhere |
| **Shared project** | `.claude/settings.json` | Everyone on the project, through git |
| **Project local** | `.claude/settings.local.json` | You, in this project only |
| **Managed** | Set up by an administrator | Everyone in the organisation |

You can edit these files, or use `/config` for the common choices and `/permissions` for rules.

:::sort
prompt: Where does it belong?
buckets: [User, Shared project, Project local, Managed]
items:
  - {text: "Your preferred colour theme", into: User, why: "Personal taste, the same in every project."}
  - {text: "A hook that formats code the way the project wants it", into: Shared project, why: "Everyone needs the same result."}
  - {text: "Trying out a new hook before you suggest it to the team", into: Project local, why: "Only you are affected, and git ignores the file."}
  - {text: "Nobody in the company may use bypass mode", into: Managed, why: "It must hold even for people who'd rather not."}
:::

## Who wins?

When the same setting appears twice, the stronger file wins.

:::slides
title: From weakest to strongest
nodes:
  u: user 0,4 User
  p: doc 2.6,3 Shared project
  l: note 5.2,2 Project local
  c: tool 7.8,1 Command line
  m: lock 10.4,0 Managed
frames:
  - title: Your user settings are the base
    text: They apply wherever nothing else speaks up.
    hot: [u]
  - title: The project overrides you
    text: If the team's file sets a value, that value counts in this project. It keeps the team consistent.
    links: ["u -> p"]
  - title: Your local file overrides the project
    text: An escape hatch for your own machine. Your teammates won't notice.
    links: ["p -> l"]
  - title: The command line overrides files
    text: "`claude --settings '{…}'` counts for one session. Useful for a quick test."
    links: ["l -> c"]
  - title: Managed settings beat everything
    text: Whatever your organisation sets, you can't override. That's the point of it.
    links: ["c -> m"]
    all: true
:::

There is one big exception. **Lists are combined**, not replaced. If your file allows `npm test` and the project's file allows `npm run lint`, both are allowed. And for permission rules, *deny* beats *allow*, whichever file each one comes from.

:::quiz
title: Predict the result
questions:
  - q: "Your user settings set the model to Sonnet. The shared project file sets Opus. What do you get in this project?"
    options: ["Opus", "Sonnet", "Both, in turns", "An error"]
    answer: 1
    why: "The shared project file is stronger than your user file. To keep Sonnet here, set it in `.claude/settings.local.json`."
  - q: "The shared file denies `Bash(git push *)`. You allow it in your local file. What happens when Claude pushes?"
    options: ["It works, because local is stronger", "You are asked", "It is blocked", "It depends on the order in the file"]
    answer: 3
    why: "Rule lists are combined, and then deny is checked first. Being the stronger file doesn't help."
:::

When a setting has no effect, run `/status` to see which files were loaded. A typing mistake in the JSON makes Claude Code skip a file, so look there first.

## A good team setup

A shared setup should make the right thing easy and the dangerous thing hard. It doesn't need to be large:

```json
{
  "permissions": {
    "allow": [
      "Bash(npm test *)",
      "Bash(npm run lint *)",
      "Bash(git status)",
      "Bash(git diff *)"
    ],
    "ask": ["Bash(git push *)"],
    "deny": [
      "Read(./.env)",
      "Read(./secrets/**)",
      "Bash(kubectl * --context prod*)"
    ]
  },
  "hooks": {
    "PostToolUse": [{
      "matcher": "Edit|Write",
      "hooks": [{ "type": "command", "command": ".claude/hooks/format.sh" }]
    }]
  }
}
```

Along with a short `CLAUDE.md` and two or three skills for shared procedures, that covers most teams.

:::compare
title: How firm is each limit?
tabs:
  - label: A line in CLAUDE.md
    text: "**A strong hint.** The model nearly always follows it. Nothing stops an exception."
  - label: Shared project settings
    text: "**A rule for people who go along with it.** The harness enforces it, but each developer controls their own checkout and could change the file."
  - label: Managed settings
    text: "**A rule for everyone.** Developers can't switch it off on a managed machine."
  - label: The system itself
    text: "**The real wall.** A production database that rejects your developers' logins is safe, whatever any settings file says."
:::

:::note
kind: insight
title: Patterns match text, not intentions
text: |
  `Bash(kubectl * --context prod*)` blocks the obvious command. It won't catch a script that does the same thing. Deny rules prevent accidents. For things that must not happen, make sure the login Claude uses doesn't have the permission.
:::

## Introduce it gently

:::order
prompt: You are introducing Claude Code to a team of twenty. Which order works best?
items:
  - Let a few volunteers use it on real work for two weeks
  - Collect what they typed again and again, and what went wrong
  - Commit a small CLAUDE.md and shared settings based on that
  - Invite everyone, with one session that shows a real task
  - Review the shared setup every few months and delete what nobody needs
why: Rules based on real experience are short and accepted. Rules written in advance are long, and people work around them.
:::

Changes to the shared setup deserve a review like code, since a hook or an allow rule affects everyone's machine. A pull request that changes `.claude/` should get at least as much attention as one that changes the build.

:::think
prompt: |
  A new developer complains: "Claude asks me for permission all the time, so I've switched to bypass mode." What do you do?
answer: |
  Take the complaint seriously, because the annoyance is real. Look at which prompts appear. If they're harmless commands that everyone uses, add them to the shared **allow** list, and `/fewer-permission-prompts` can suggest which. Check that **auto mode** is available, because it was made for exactly this. Then explain why bypass mode on a laptop with real credentials is a bad trade, and block it with managed settings if the company needs that certainty. A safe setup that annoys people doesn't stay safe for long.
:::

This completes the part about using Claude Code. The next module turns to building your own software with the Claude API.
