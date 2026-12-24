---
title: Language servers and monitors
level: intermediate
minutes: 11
summary: Two parts that keep Claude informed without being asked. One points out broken code, the other watches the world.
outcomes:
  - Give Claude live error checking for a language
  - Watch a log or a deployment without polling
  - Judge when background information helps and when it distracts
key_points:
  - A language server tells Claude about a type error right after the edit that caused it.
  - The plugin only describes the connection. The user installs the server program.
  - A monitor is a command that runs all session long. Every line it prints reaches Claude.
  - Print little. A chatty monitor fills the context and hides what matters.
references:
  - {kind: docs, title: Code intelligence plugins, url: "https://code.claude.com/docs/en/plugins/code-intelligence", source: Claude Code docs, minutes: 10, why: "Ready-made plugins for thirteen languages and what Claude gains from them."}
  - {kind: docs, title: "Add components: LSP servers and monitors", url: "https://code.claude.com/docs/en/plugins/components", source: Claude Code docs, minutes: 10, why: "The file formats, and what happens when a server is slow or missing."}
  - {kind: docs, title: Language Server Protocol, url: "https://microsoft.github.io/language-server-protocol/", source: Microsoft, minutes: 10, why: "The open standard behind it. The overview is short and explains why editors share servers."}
interview:
  - q: What does a language server give an agent that running the compiler doesn't?
    level: intermediate
    a: Speed and precision. The errors arrive right after the edit, for the files that changed, without a full build. The agent can fix a wrong type while the change is still fresh. It can also ask where a symbol is defined or used, and get an exact answer, where a text search returns every place that has the same word. The compiler and the tests are still the final check.
  - q: You want Claude to react when a deployment fails. How would you design the monitor?
    level: advanced
    a: A script that polls the deployment status quietly and prints one line only when the state changes, with the name, the new state and where to look. It starts when the deploy skill first runs and not in every session. It mustn't print secrets or raw logs, since the output reaches the model, and I'd treat text from outside as untrusted.
---
Skills and hooks wait for something to happen in the conversation. The two parts in this lesson work the other way round. They bring in news from **outside**, at the moment it matters.

## Feedback at the speed of an editor

Your editor underlines a mistake while you type. Behind that line works a **language server**, a program that understands one programming language and reports problems. The protocol is an open standard, so one server serves many editors. And also Claude Code.

Without one, Claude edits ten files, runs the build and gets a list of errors about things it did a while ago. With one, it hears about each mistake straight after making it.

:::slides
title: A mistake, with a language server
nodes:
  c: llm 0,1.5 Claude
  f: doc 4,0 order.ts
  l: server 8,1.5 Language server
frames:
  - title: Claude edits a file
    text: It calls a function with a number where the function wants text.
    links: ["c ~> f: edit"]
  - title: The server notices
    text: It reads the changed file, compares the types and finds the problem. No build was needed.
    links: ["f ~> l: changed"]
  - title: Claude hears about it at once
    text: The report arrives right after the edit, with the file, the line and the reason. The fix takes one step.
    links: ["l ~> c: line 14, wrong type"]
  - title: And it can ask questions
    text: “Where is this function used?” The server gives exact places. A text search would return every line with the same word.
    links: ["c <-> l: who calls this?"]
:::

### You probably don't have to write one

Anthropic's marketplace has ready plugins for thirteen languages, among them TypeScript, Python, Go, Java, Rust, C# and PHP. Installing one takes two steps, and people forget the first:

1. Install the **server program** itself. For TypeScript that's `npm install -g typescript-language-server typescript`.
2. Install the **plugin**, such as `typescript-lsp@claude-plugins-official`.

The plugin contains only the description of how to start the program. Without step 1, you'll find `Executable not found in $PATH` on the Errors tab of `/plugin`.

If your language isn't on the list, the description is a small file, `.lsp.json`:

```json
{
  "gopls": {
    "command": "gopls",
    "args": ["serve"],
    "extensionToLanguage": { ".go": "go" }
  }
}
```

It says which program to start and which files it is responsible for. Each file extension gets one server. If two plugins both claim `.go`, the first one wins.

:::note
kind: tip
title: The best first plugin for a typed language
text: "If you install only one plugin from this course, make it the one for your main language. It needs no practice and no change of habits, and Claude simply makes fewer mistakes that you have to point out."
:::

:::quiz
questions:
  - q: "You installed the Python plugin, but Claude never mentions any type errors. What do you check first?"
    options: ["Whether your Python code is correct", "Whether the language server program itself is installed", "The version of the plugin", "Your plan"]
    answer: 2
    why: "The plugin only describes the connection. The Errors tab names the missing program."
  - q: "Do you still need tests when a language server is running?"
    options: ["No, it finds all errors", "Only in Python", "No, if the types are strict", "Yes, since it checks the form of the code and not its behaviour"]
    answer: 4
    why: "It knows that a function returns a number. It doesn't know that the number is wrong."
:::

## Watching something

You deploy, and then ask "is it done yet?" every two minutes. A **monitor** does the waiting. It's a command that runs in the background for the whole session, and **every line it prints reaches Claude** as a notification.

```json
[
  {
    "name": "deploy-status",
    "command": "\"${CLAUDE_PLUGIN_ROOT}/scripts/watch-deploy.sh\"",
    "description": "Tells you when the state of the deployment changes",
    "when": "on-skill-invoke:deploy"
  }
]
```

This goes in `monitors/monitors.json`. The last line is worth noticing. Without `when`, the monitor starts with every session. With it, the script starts the first time someone runs the `deploy` skill, and nobody else ever pays for it.

## Say little

A monitor writes into Claude's context. So the art is in what you **don't** print.

:::compare
title: Two scripts that watch the same deployment
tabs:
  - label: Noisy
    text: |
      ```text
      12:01:05 checking… state=running 12%
      12:01:10 checking… state=running 14%
      12:01:15 checking… state=running 15%
      ```

      Hundreds of lines, no news. Claude is interrupted again and again, and the one line that matters drowns.
  - label: Useful
    text: |
      ```text
      Deploy 2.4.1 FAILED at step "migrate". See: deployctl logs 8812 --step migrate
      ```

      One line, printed only when the state changes. It says what happened and where to look.
:::

Print on **change**, never on a timer. Give the next step, not the whole log. If Claude wants the log, it can fetch it.

:::note
kind: warning
title: Text from outside is not an instruction
text: "A log can contain anything, including text that a stranger typed into your web form. If your monitor passes such lines on, that text lands in front of the model. Filter for the lines you expect, and never copy raw user input into a notification."
:::

There are limits to know about. Monitors run only in interactive sessions, so they don't help in CI. They run outside the sandbox with the user's full rights. Both parts belong to an experimental area of the manifest or have version requirements, so check the documentation page when you build one.

:::sort
prompt: Monitor, hook, or neither?
buckets: [Monitor, Hook, Neither]
items:
  - {text: "Tell Claude when the test server crashes", into: Monitor, why: "It happens outside the conversation, at a time nobody can predict."}
  - {text: "Format a file after Claude edits it", into: Hook, why: "It belongs to something Claude does."}
  - {text: "Report the CPU load every ten seconds", into: Neither, why: "It isn't news. It would only fill the context."}
  - {text: "Notice when the pull request's checks turn red", into: Monitor, why: "An outside event, worth one line when it changes."}
:::

:::think
prompt: |
  Priya wants a monitor that follows the application's error log during a release. The log produces about 30 errors a minute, most of them old and harmless. What should the script do?
answer: |
  Not forward the log. Passing on 30 lines a minute would fill the context and teach Claude to ignore the notifications. The script should remember the kinds of error it saw before the release, and print a line only for a **new** kind, or when a known one becomes much more frequent. Something like: “New error since 2.4.1: PaymentTimeout, 14 times in 2 minutes. First one: request 9f3c”. It should drop personal data and never repeat text that users typed. And it should start with the release skill, not in each session.
:::
