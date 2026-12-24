---
title: Servers, tools and user settings
level: intermediate
minutes: 13
summary: Connect the plugin to the outside world, ask each user for what differs, and keep their secrets out of files.
outcomes:
  - Choose between an MCP server, a small command-line tool and a script
  - Ask for settings with userConfig and store secrets properly
  - Explain what starts on a user's machine because of your plugin
key_points:
  - A server is for systems with sign-in and state. A script or small tool is often enough.
  - Ask for values in the manifest. Never ask people to edit files in your plugin.
  - Mark tokens as sensitive, so that they go to the credential store.
  - Each server you add starts in every session and shows its tools to Claude.
references:
  - {kind: docs, title: "Add components: MCP servers and settings", url: "https://code.claude.com/docs/en/plugins/components", source: Claude Code docs, minutes: 12, why: "The exact file formats, tool names and settings dialog."}
  - {kind: docs, title: Connect Claude Code to tools with MCP, url: "https://code.claude.com/docs/en/mcp", source: Claude Code docs, minutes: 30, why: "Transports, sign-in and scopes, if servers are new to you."}
  - {kind: article, title: Writing effective tools for agents, url: "https://www.anthropic.com/engineering/writing-tools-for-agents", source: Anthropic Engineering, minutes: 18, why: "How to design the tools inside a server so that a model uses them well."}
interview:
  - q: When is a command-line tool in bin better than an MCP server?
    level: intermediate
    a: When the job is a single action with text in and text out, needs no session or sign-in, and people could run it by hand too. It costs nothing until it is used, while a server starts with each session and presents its tools. I'd choose a server when there is authentication, state between calls, or structured results from a remote system.
  - q: A plugin needs an API token. Walk me through a safe way to handle it.
    level: advanced
    a: Declare it in userConfig with sensitive set to true. Claude Code then masks the input and stores it in its credential store, not in the settings file. The server gets it through its env block. I don't put it into a skill's text, where it would enter the context, and I don't print it in logs or errors. In the description I ask for a token with the smallest rights that work.
---
So far `release-kit` lives inside the repository. Real releases touch other systems: the issue tracker, the chat channel, the status page. A plugin can bring those connections with it. The question is how heavy the connection has to be.

## Three ways to give Claude an ability

:::compare
title: From light to heavy
tabs:
  - label: A script in a skill
    text: |
      A file in the skill's own folder. The skill says when to run it.

      **Cost:** nothing until the skill runs.

      **Use it for** exact steps that belong to one task, such as "list what was merged since the last tag".
  - label: A tool in bin/
    text: |
      A small program that Claude can call by name from anywhere, as long as the plugin is on.

      **Cost:** nothing until it is called. But Claude only knows about it if a skill mentions it.

      **Use it for** something several skills need, and that a person might run by hand too.
  - label: An MCP server
    text: |
      A running program, or a remote address, that offers a set of tools with descriptions.

      **Cost:** it connects in every session, and Claude is told about its tools.

      **Use it for** systems with a sign-in, with state, or with structured data.
:::

Reach for the lightest one that does the job. Many servers do nothing but send three web requests, and a script would have been enough.

## Adding a server

Put an `.mcp.json` at the top level of the plugin. For a remote service it can be very short:

```json
{
  "mcpServers": {
    "tracker": {
      "type": "http",
      "url": "https://tracker.example.com/mcp"
    }
  }
}
```

For a program that you ship inside the plugin, say how to start it:

```json
{
  "mcpServers": {
    "status": {
      "command": "node",
      "args": ["${CLAUDE_PLUGIN_ROOT}/server/status.js"]
    }
  }
}
```

Load the plugin, type `/mcp`, and you'll see it as `plugin:release-kit:status`.

Prefer the remote kind when the service offers it. There's nothing to install and nothing to keep running on the user's machine. And on claude.ai only remote servers work.

:::slides
title: What starts when a session starts
nodes:
  s: llm 0,1.5 Session
  p: blob 3.6,1.5 release-kit
  l: server 7.4,0 status | local program
  r: gateway 7.4,3 tracker | remote
  c: doc 0,4 Context
frames:
  - title: The plugin loads
    text: Claude Code reads the server list. The user has done nothing yet.
    links: ["p ~> s: loaded"]
  - title: Servers connect
    text: The local program starts on the user's machine, with the user's rights. The remote one is contacted over the network.
    links: ["p ~> l: start", "p ~> r: connect"]
  - title: Claude learns about the tools
    text: Tool names reach the context. With many tools, Claude Code can hold back the details and look them up when needed.
    links: ["l ~> s: 2 tools", "r ~> s: 9 tools", "s -> c"]
:::

:::note
kind: warning
title: Every server is there every day
text: "Someone who installed your plugin for its release notes now runs your server while fixing a CSS bug. If only one skill in five needs it, consider a separate plugin for that part."
:::

## Asking the user

Priya's team uses one tracker address and yours uses another. The clumsy way is a README that says "open `config.json` in the plugin folder and edit line 4". That edit is lost with the next update, because every version gets a fresh folder.

The plugin should ask. Declare the questions in the manifest:

```json
{
  "name": "release-kit",
  "userConfig": {
    "tracker_url": {
      "type": "string",
      "title": "Tracker address",
      "description": "For example https://tracker.example.com",
      "required": true
    },
    "tracker_token": {
      "type": "string",
      "title": "Tracker token",
      "description": "A read-only token is enough",
      "required": true,
      "sensitive": true
    }
  }
}
```

When someone installs the plugin inside a session, a small form appears. The answers are kept outside the plugin, so they survive updates. To change them later: `/plugin configure release-kit`.

`"sensitive": true` does something important. The input is hidden while typing, and the value goes into Claude Code's **credential store** and not into a settings file that might be committed or shared.

## Using the answers

Where a value is needed, refer to it:

```json
{
  "mcpServers": {
    "tracker": {
      "type": "http",
      "url": "${user_config.tracker_url}/mcp",
      "headers": { "Authorization": "Bearer ${user_config.tracker_token}" }
    }
  }
}
```

The same form works in the text of a skill, but only for values that aren't sensitive. A token there would be replaced by a placeholder. That's deliberate: whatever stands in a skill enters the context, and a secret has no business there.

In hooks you read an environment variable instead, such as `CLAUDE_PLUGIN_OPTION_TRACKER_URL`. Claude Code refuses to paste user settings directly into a shell command, because a value with the wrong characters in it could turn into a command of its own.

:::quiz
questions:
  - q: "Where does a value marked as sensitive end up?"
    options: ["In the plugin's folder", "In `.claude/settings.json`", "In Claude Code's credential store", "In the skill's text"]
    answer: 3
    why: "It's kept apart from the settings files, and it isn't written into skills either."
  - q: "Which one really needs a server?"
    options: ["Reading and updating tickets in a tracker with sign-in", "Counting the lines in the changelog", "Turning a version number into a tag name", "Checking the spelling of a file"]
    answer: 1
    why: "Sign-in, structured data and several related actions. The others are a script's work."
  - q: "Someone installs your plugin from the shell with `claude plugin install`, and the server doesn't connect. What's a likely reason?"
    options: ["Servers only work for one user", "The shell command never asks for settings", "The plugin must be public", "The token expired during the install"]
    answer: 2
    why: "The form opens only inside a session. From the shell, pass values with `--config`, or run `/plugin configure` afterwards. Say so in your README."
:::

:::sort
prompt: Script, tool in bin, or server?
buckets: [Script, Tool in bin, Server]
items:
  - {text: "Search and comment on tickets, signed in as the user", into: Server, why: "Sign-in and several related actions."}
  - {text: "List merged changes since a tag, for one skill", into: Script, why: "One task, one place."}
  - {text: "Convert dates to the company calendar, used by four skills", into: Tool in bin, why: "Shared by several skills, and handy for people too."}
  - {text: "Ask the analytics system for structured numbers", into: Server, why: "A remote system with its own access rules."}
:::

:::think
prompt: |
  Your plugin only needs to *read* tickets, but the tracker's server also offers tools to delete projects. What can you do about that?
answer: |
  Start with the token. Ask in the settings for a read-only one, and explain why. Then even a confused model can't delete anything, because the tracker itself refuses. That's the only protection that doesn't depend on good behaviour. If the tracker has no such tokens, look for a read-only address of the server, or ship a small server of your own that offers just the two tools you need. You can also block the dangerous tool with a hook in the plugin. Saying “never delete projects” in the skill is fine as a hint, but it isn't protection.
:::
