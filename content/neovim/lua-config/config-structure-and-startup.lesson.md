---
title: A drawer for everything, and quick in the morning
level: advanced
minutes: 10
summary: "At some point your init.lua has 600 lines, and you search for longer than you change. Neovim already has drawers with labels: whatever's in ftplugin/python.lua only applies to Python, without a single line of glue. And if it starts slowly, you measure instead of guessing."
outcomes:
  - Divide a configuration into files
  - Explain the order at startup
  - Make it robust against missing parts
  - Measure and improve the startup time
key_points:
  - The location of a file decides when it's run.
  - "init.lua, then plugin/, then after/. ftplugin/ and lsp/ by themselves when needed."
  - "Protect optional things with pcall."
  - "nvim --startuptime shows what takes how long."
  - Your configuration belongs in Git.
references:
  - {kind: docs, title: "Starting Nvim", url: "https://neovim.io/doc/user/starting/", source: Neovim, minutes: 20, why: "The exact sequence during the start, step by step."}
  - {kind: docs, title: "Lua engine: vim.loader", url: "https://neovim.io/doc/user/lua/", source: Neovim, minutes: 5, why: "The cache for Lua files, one line for the beginning of the init.lua."}
  - {kind: code, title: "kickstart.nvim", url: "https://github.com/nvim-lua/kickstart.nvim", source: nvim-lua, minutes: 20, why: "Shows both: everything in one file, and how you divide it up later."}
interview:
  - q: In which order does Neovim load a configuration?
    level: advanced
    a: "First init.lua. Then the plugin directories of everything on the runtimepath, the packages from start, and at the very end after/plugin. ftplugin only when a buffer gets the file type, after/ftplugin after that. That's why settings that a plugin overwrites go into after. And require loads from lua exactly when it's called."
  - q: Your Neovim takes 600 ms to start. How do you proceed?
    level: advanced
    a: "Measure: nvim --startuptime with a file, sort by self time. Compare with --clean, then I know what the editor itself needs. Usually it's two or three things, such as a plugin that calls an external program at the start, for example node or git. I load those later, or do the call only when needed. Measure again afterwards."
---
A workshop with one large drawer. In the beginning it's practical: everything's in it. After a year you search for the screwdriver for five minutes.

Neovim already has **drawers with labels**. You only have to know what's written on them.

## The place decides when

:::slides
title: What happens when, at the start
nodes:
  i: doc 0,1.6 init.lua
  p: panel 4.6,1.6 plugin/*.lua | yours and those of plugins
  a: panel 9.2,1.6 after/plugin/
  f: tool 13.8,0 ftplugin/python.lua
  l: tool 13.8,3.2 lsp/pyright.lua
frames:
  - title: "1. init.lua"
    text: "The first thing of yours that runs. The leader goes here, and whatever has to be there early."
    hot: [i]
  - title: "2. plugin/"
    text: "Everything in it is run, alphabetically, **by itself**. `plugin/keymaps.lua`, `plugin/options.lua`: no `require` needed."
    links: ["i ~> p"]
    hot: [p]
  - title: "3. after/"
    text: "Last. For putting right what a plugin has overwritten."
    links: ["i -> p", "p ~> a"]
    hot: [a]
  - title: "Only when needed"
    text: "`ftplugin/python.lua` when a Python file's opened. `lsp/pyright.lua` when this server's switched on."
    links: ["i -> p", "p -> a", "a ..> f", "a ..> l"]
    hot: [f, l]
:::

`lua/` is something different: nothing in it's ever run by itself. Only through `require`.

:::compare
title: Three sizes
tabs:
  - label: One file
    text: |
      Up to about 300 lines. Honest, quick to search with `/`. **Don't divide it too early.**
  - label: Drawers
    text: |
      ```text
      init.lua                 leader, plugins
      plugin/options.lua
      plugin/keymaps.lua
      plugin/autocmds.lua
      ftplugin/markdown.lua    spelling, wrapping
      ftplugin/go.lua          tabs
      lsp/lua_ls.lua           settings of a server
      ```
      No glue, no `require`. For most people the best one.
  - label: Modules
    text: |
      ```text
      init.lua                 require('asha.options') …
      lua/asha/options.lua
      lua/asha/plugins/git.lua
      ```
      You determine the order yourself. A folder of your own **with your name**, so that `require('options')` doesn't collide with a plugin.
:::

:::sort
prompt: "Where does it go?"
buckets: [init.lua, plugin/, ftplugin/, after/]
items:
  - {text: "`vim.g.mapleader`", into: init.lua, why: "Before everything else."}
  - {text: "Your keymaps", into: plugin/, why: "`plugin/keymaps.lua`"}
  - {text: "In Go: real tabs", into: ftplugin/, why: "`ftplugin/go.lua`, with `vim.bo.expandtab = false`. Better than an autocommand."}
  - {text: "A plugin overwrites your `formatoptions` in every file", into: after/, why: "`after/ftplugin/…` runs after it."}
:::

## Don't let one hole sink the ship

Your configuration runs on every start, on every computer. If there's an error in line 12, everything after it is missing.

```lua
local ok, gitsigns = pcall(require, 'gitsigns')
if ok then gitsigns.setup() end
print(ok)     --> false

if vim.fn.has('nvim-0.12') == 1 then
  vim.o.autocomplete = true
end

if vim.fn.executable('rg') == 0 then
  vim.notify('ripgrep is missing, :grep will be slow', vim.log.levels.WARN)
end
```

Three questions for optional things: is the plugin there? is the version new enough? is the program installed?

:::quiz
questions:
  - q: "In `ftplugin/python.lua` there's `vim.o.shiftwidth = 2`. Then a JavaScript file suddenly has 2 as well. Why?"
    options: ["vim.o also sets the global value. In ftplugin always vim.bo or vim.opt_local", "A bug", "JavaScript always has 2", "Wrong folder"]
    answer: 1
    why: "\"Only here\" has to be said explicitly."
  - q: "`require('options')` loads something completely different from what you expected. How can that be?"
    options: ["Lua's random", "Another plugin also has a lua/options.lua, and was earlier on the path", "The file's too large", "Uppercase"]
    answer: 2
    why: "Hence `lua/asha/options.lua` and `require('asha.options')`."
:::

## Slow? Measure

```text
nvim --startuptime /tmp/start.txt +q && sort -k2 -n -r /tmp/start.txt | head
```

:::bars
title: Where does the time go? (an example)
unit: ms
caption: "A made-up but typical case. The first line's a program that starts Node every time. That's 60% for one single entry."
items:
  - {label: "Plugin that calls node", value: 210}
  - {label: "Colour scheme", value: 22}
  - {label: "treesitter", value: 18}
  - {label: "38 others together", value: 60}
  - {label: "Neovim itself", value: 25}
:::

:::order
prompt: "Make it quicker"
items:
  - "`nvim --clean --startuptime …`: what does the editor need alone?"
  - "With your configuration: sort by time"
  - "Look at the largest entry, only this one"
  - "Load it later, or leave it out"
  - "Measure again, repeat until it's under 100 ms"
why: "`vim.loader.enable()` as the first line in the init.lua additionally stores compiled Lua. One line, often 10 to 30%."
:::

Suspicious at the start: everything that calls an **external program** (`vim.fn.system`, git, node, python). Such a call costs more than 30 well-behaved plugins.

:::cards
title: Tools for searching for errors
items:
  - {front: "`nvim --clean`", back: "Without your configuration. Is the problem still there? Then it isn't you."}
  - {front: "`:scriptnames`", back: "Everything that's been loaded, in order."}
  - {front: "`:checkhealth`", back: "Every plugin says how it's doing and what's missing."}
  - {front: "`NVIM_APPNAME=nvim-test nvim`", back: "A second, completely separate configuration in `~/.config/nvim-test`. For trying things out without risk."}
  - {front: "Halving", back: "Comment out half. Problem gone? It's in there. Like `git bisect`."}
:::

:::note
kind: tip
title: Into Git, today
text: "`~/.config/nvim` as a repository, including the lockfile. A new computer: `git clone`, start, finished. And if you tried something out on Saturday that makes everything strange on Monday: `git stash`."
:::

:::video
youtube_id: skW3clVG5Fo
title: "You Don't Need Plugins: A NeoVim Config for Minimalists"
channel: The Rad Lectures
minutes: 29
why: "What a tidy configuration with few parts can look like."
:::

:::think
prompt: |
  You use Neovim on three devices: laptop (everything), a small server (0.10, no internet, no compiler) and in a container for work (new version, but other rules for formatting). One configuration or three?
answer: |
  **One.** Three would mean fixing every improvement three times, and after two months they've drifted apart, so your fingers have to think about where they are.

  But one that **notices where it is**:

  1. **A core that runs everywhere**: options, keymaps, autocommands. Only built-in things, nothing newer than 0.10 or guarded with `has('nvim-0.12')`. On the server that's all you get, and it's enough for editing a configuration file.
  2. **Plugins only if possible**: `if vim.fn.has('nvim-0.12') == 1 then vim.pack.add(…) end`. Everything that uses them, with `pcall`.
  3. **Local deviations** in a file that isn't in Git: at the end of the init.lua `pcall(require, 'local')`. In the container, for instance, the name of the formatter.

  For the rules for formatting there's an even better place: they don't belong to you but to the **project**. `.editorconfig` in the repository, Neovim reads it by itself, and your colleagues' editors too. If you notice that you're writing "in project X, 2 spaces" in your configuration: wrong place.

  And for the server, the question's allowed whether you need your own configuration there at all. `nvim scp://server//etc/app.conf`, or since 0.13 `:connect ssh://…`, brings the file to your fully furnished workshop, instead of furnishing a second one there.

  Test: `NVIM_APPNAME` with a fresh clone, once every few months. Does it start without errors on an empty computer? If so, it's portable. If not, you'll find out on the evening you need it.
:::
