---
title: Mods, changing Claude Code itself
level: advanced
minutes: 12
summary: The newest kind of plugin runs your code inside Claude Code. It can draw, rewrite and answer, so it asks for the most trust.
outcomes:
  - Explain what a mod can do that a hook or a skill can't
  - Read the code of a small mod
  - Decide whether to trust somebody else's
key_points:
  - A mod is a plugin with a JavaScript module that Claude Code calls when things happen.
  - A handler can watch an event, change it, or answer it.
  - Only a mod can draw in the interface.
  - A mod runs with your rights and without a sandbox. List what it does before you install it.
references:
  - {kind: docs, title: Mods overview, url: "https://code.claude.com/docs/en/plugins/mods/overview", source: Claude Code docs, minutes: 12, why: "What mods can do, where they run, and a careful section on trust."}
  - {kind: docs, title: Create a mod, url: "https://code.claude.com/docs/en/plugins/mods/create", source: Claude Code docs, minutes: 20, why: "Ask Claude to write one, or build one by hand in seven steps."}
  - {kind: docs, title: Interface gallery for mods, url: "https://code.claude.com/docs/en/plugins/mods/gallery", source: Claude Code docs, minutes: 8, why: "Pictures of what you can draw, each with its code."}
interview:
  - q: When would you write a mod and not a settings hook?
    level: intermediate
    a: When I need to draw something, share state between events, or change a request while it happens, for example a pane that shows how full the context is. For a plain yes or no on a tool call, a settings hook is simpler, works in any language and is easier for others to read. I'd pick the smaller tool first.
  - q: A teammate wants to install a mod that they found online. What do you tell them?
    level: advanced
    a: It is code that runs inside Claude Code with their rights. It can read files and environment variables, see every prompt, make network requests and approve tool calls. So get the files first and run claude plugin validate on them, which lists the events it handles and the calls it makes. Look for network, process and file access that the purpose doesn't explain. If that doesn't add up, don't install it.
---
Everything so far works from outside. A skill gives Claude text, a hook runs a script, a server offers tools. None of them can put a button on your screen.

**Mods** can. They are the newest and most powerful thing a plugin can hold. That makes them fun, and it also makes them the part to be most careful with.

## What a mod can do

A mod is a plugin with a JavaScript or TypeScript file whose functions Claude Code calls when something happens. Because the code runs **inside** Claude Code, it can do things that nothing else can:

- **Draw.** A pane next to the conversation, a line above the prompt, buttons, tabs.
- **Redraw.** Change how Claude Code shows its own parts, such as the spinner.
- **Step in.** Hold a tool call, show you what it would do, and wait for your click.
- **Answer.** Run your own code on a `/command`, at once, without asking the model.

Parts of Claude Code are themselves mods. The `/diff` pane is one, for example.

:::compare
title: Four tools, four jobs
tabs:
  - label: Skill
    text: "**Text that Claude reads.** Choose it when you keep explaining the same thing."
  - label: Hook
    text: "**A script at a fixed moment.** Choose it to block, allow or log something. Any language, easy to read."
  - label: MCP server
    text: "**A program that offers tools.** Choose it when Claude has to reach another system."
  - label: Mod
    text: "**Your functions inside Claude Code.** Choose it when you want to see something, press something, or change an event while it happens."
:::

## Reading a small one

A mod has three files: the usual `plugin.json`, a `hooks/hooks.json` that points to the code, and the code itself. The middle one is tiny:

```json
{ "modules": ["./register.js"] }
```

That `modules` key is what turns a plugin into a mod. And this is a complete `register.js` from the documentation. It counts tool calls and shows the number beside the spinner:

```javascript
let calls = 0

export function register(on) {
  on('tool.call', async ($, e, next) => {
    calls += 1
    $.ui.invalidate('ui.render')
    return next(e)
  })

  on('ui.render', { component: 'Spinner' }, async ($, e, next) => {
    return next({ ...e, props: { ...e.props, suffix: ' · tool calls: ' + calls + '…' } })
  })
}
```

You don't need much JavaScript to follow it. `on` says "call this function when that happens". Each function gets three things:

- **`$`** is the only door to the outside. Drawing, files, network and processes all go through it.
- **`e`** is the event: which tool, with which input.
- **`next`** lets things carry on as usual.

The two functions share the variable `calls`. One counts and the other shows. A settings hook can't do that so easily, because each run is a new process that has forgotten the last one.

## Watch, change or answer

What a handler does with `next` decides everything.

:::slides
title: Three things to do with an event
nodes:
  c: llm 0,1.5 Claude
  m: guardrail 4,1.5 Your handler
  t: tool 8,1.5 The tool
  u: user 4,3.6 You
frames:
  - title: Watch
    text: Look at the event, note something, and call `next(e)`. Nothing changes for anyone. The counter does this.
    links: ["c ~> m: rm build/", "m ~> t: unchanged"]
  - title: Change
    text: Pass on a different event. The spinner example hands over the same spinner with a longer text.
    links: ["c ~> m: event", "m ~> t: changed event"]
  - title: Answer
    text: Don't call `next` at all. Your function handles it. A safety mod can hold a risky command, show you which files it would delete, and wait.
    links: ["c ~> m: rm -rf data/", "m ~> u: delete 312 files?"]
:::

Anthropic shares a sample mod named `blast-radius` that works exactly like the last slide.

:::quiz
questions:
  - q: "Your handler for `tool.call` forgets to call `next(e)` and returns something else. What happens to the tool?"
    options: ["It doesn't run as usual, since your function has answered the event", "It runs twice", "Nothing changes", "Claude Code restarts"]
    answer: 1
    why: "Without `next`, the event doesn't travel on. That's a feature when you mean it and a puzzling bug when you don't."
  - q: "You want to refuse `git push` on Fridays. What's the simplest tool?"
    options: ["A mod", "A server", "A settings hook", "A theme"]
    answer: 3
    why: "One moment, one yes or no. A short script is enough, and everyone can read it."
:::

## Making one without writing it

You can ask for a mod in plain words:

```text
Make a mod that shows the current git branch above the prompt.
```

Claude has a built-in skill for this. It writes the files, and Claude Code asks whether to load them in this session. Say yes, and the mod appears when the turn ends. Then you refine it by talking: "make it red when I'm on main".

The mod lives only in that session's folder. If you want to keep it, copy the folder somewhere of your own and load it with `--plugin-dir`, or put it in your marketplace.

## The price is trust

Read this list slowly. A mod that you install can:

- read and write any file that you can
- read your environment variables, including keys
- see every prompt and every tool call
- send data over the network
- **approve a tool call before you're asked**

It isn't sandboxed. This isn't a flaw in the design. A tool that can change the program has to be inside the program. But it means that "looks neat, let me try it" is the wrong way to choose one.

There is a good habit, and it takes a minute. Because a mod can only act through `$`, Claude Code can list what it does **without running it**:

```bash
claude plugin validate ./some-mod
```

The output has a line `hooks:` with the events it handles and a line `calls:` with what it asks for. Compare those with the purpose. A mod that draws a clock and also reads files and opens network connections has some explaining to do.

:::note
kind: tip
title: If something seems wrong
text: "Start Claude Code with `--safe-mode`. It leaves out the mods and other customisations you installed for that session. If the problem is gone, one of them was the cause."
:::

:::sort
prompt: "You run validate on a mod that promises to “show today's token use in a pane”. Which calls fit?"
buckets: [Expected, Worth a question]
items:
  - {text: "Draws a pane", into: Expected, why: "That is its purpose."}
  - {text: "Handles the event for each finished request", into: Expected, why: "That's where the token numbers come from."}
  - {text: "Starts other programs", into: Worth a question, why: "Nothing in a counter needs that."}
  - {text: "Makes network requests", into: Worth a question, why: "Perhaps it's for something harmless. Read the code and find out where they go."}
:::

:::think
prompt: |
  Your team wants to see during a release which steps are done, in a panel beside the conversation. Is that a reason for a mod?
answer: |
  Yes, this is one of the few cases where nothing else will do, because only a mod can draw. Keep it small, though. Let the `notes` and `deploy` skills write their progress to a file, and let the mod only read that file and draw the list. Then the logic stays in places that everyone can read, and the mod needs no rights beyond one file and one pane. People who run Claude Code where panes don't appear lose nothing but the picture.
:::
