---
title: Bought tools, and who keeps the list
level: intermediate
minutes: 11
summary: "At some point you'll want bought tools as well. A plugin is just a folder in the right place. A manager fetches them, remembers the exact version, and brings you back when an update breaks something. Since 0.12 Neovim has its own. When it's enough, and when you still take lazy.nvim."
outcomes:
  - Explain how Neovim finds a plugin
  - Manage plugins with vim.pack or lazy.nvim
  - Use the lockfile to undo an update
  - Judge a plugin before you install it
key_points:
  - A plugin is a folder on the runtimepath.
  - "vim.pack has been built in since 0.12 and is enough for most."
  - lazy.nvim additionally loads on demand and has an interface.
  - The lockfile belongs in Git.
  - A plugin's foreign code with all your rights.
references:
  - {kind: docs, title: "Packages and vim.pack", url: "https://neovim.io/doc/user/pack/", source: Neovim, minutes: 20, why: "How loading works, and all commands of the built-in manager."}
  - {kind: article, title: "A Guide to vim.pack", url: "https://echasnovski.com/blog/2026-03-13-a-guide-to-vim-pack", source: Evgeni Chasnovski, minutes: 20, why: "By the author of vim.pack: usage, hooks, and when lazy loading is worth it."}
  - {kind: docs, title: "lazy.nvim", url: "https://lazy.folke.io/", source: folke, minutes: 15, why: "Installation, plugin spec and lazy loading."}
interview:
  - q: How does Neovim find plugins?
    level: intermediate
    a: "Through the runtimepath, a list of directories. If a folder's on it, the files in plugin are run at the start, lua can be loaded with require, ftplugin per file type and so on. Packages under pack/anything/start are put on it automatically, those under opt only with packadd. A plugin manager basically does nothing but clone the folders and put them on the path at the right moment."
  - q: What's the lockfile for?
    level: intermediate
    a: "It holds the exact commit of each plugin. If it's in Git with the configuration, I get the same state on every computer, and if something breaks after an update, I restore the old file and set the plugins back to it. Without a lockfile, a new installation is always the newest state of everything."
---
You've made your hammer yourself. But not the drill. At some point you buy tools, and then you need somebody who keeps the list: what do we have, in which version, from where?

## What a plugin is

Nothing special: **a folder**, laid out like your own configuration.

:::slides
title: How a folder becomes a plugin
nodes:
  g: db 0,1.6 GitHub | the folder
  s: panel 4.8,0 pack/x/start/ | loaded at once
  o: panel 4.8,3.2 pack/x/opt/ | loaded on call
  r: queue 9.6,1.6 runtimepath | list of folders
  n: service 14.4,1.6 Neovim
frames:
  - title: "Get it"
    text: "`git clone` into a certain directory. That's all that \"install\" is."
    links: ["g ~> s", "g ~> o"]
    hot: [s, o]
  - title: "Onto the path"
    text: "`start` always, `opt` only with `:packadd name`."
    links: ["g -> s", "g -> o", "s ~> r", "o ~> r"]
    hot: [r]
  - title: "Run"
    text: "`plugin/*.lua` is run at the start. `lua/` is waiting for a `require`."
    links: ["g -> s", "g -> o", "s -> r", "o -> r", "r ~> n"]
    hot: [n]
:::

You could do that by hand. A manager takes over: fetching, updating, remembering versions, taking away.

## Two managers

:::compare
title: Which one do you take?
tabs:
  - label: "vim.pack (built in, 0.12+)"
    text: |
      ```lua
      -- Neovim 0.12+
      vim.pack.add({
        'https://github.com/lewis6991/gitsigns.nvim',
        'https://github.com/ibhagwan/fzf-lua',
      })
      require('gitsigns').setup()
      ```
      Nothing to install beforehand. `:packupdate` (0.13) shows what's coming in a window: `:write` accepts, `:quit` rejects. `:packdel` takes away.

      Loads everything at the start. Up to about 20 plugins you hardly notice.
  - label: lazy.nvim
    text: |
      ```lua
      -- not run here: needs lazy.nvim
      require('lazy').setup({
        { 'lewis6991/gitsigns.nvim', event = 'BufReadPre', opts = {} },
        { 'ibhagwan/fzf-lua', keys = {
          { '<leader>f', '<cmd>FzfLua files<cr>', desc = 'Files' } } },
      })
      ```
      Loads on demand: at an event, a key, a command. Has an interface (`:Lazy`) and a profiler. Most instructions on the internet use this form.
:::

**My advice (end of 2026):** if you're starting fresh, `vim.pack`. If your configuration's running with lazy.nvim, stay with it. It's maintained, and moving gains you little.

:::quiz
questions:
  - q: "After an update, completion's broken. You have the lockfile in Git. What do you do?"
    options: ["Reinstall Neovim", "Delete all plugins", "Wait", "Restore the old lockfile and set the plugins back to it. :Lazy restore, or :packupdate ++offline ++lockfile"]
    answer: 4
    why: "Without the file in Git you'd have to guess what it was like yesterday."
  - q: "What does `opts = {}` mean in lazy.nvim?"
    options: ["No options, so nothing", "The plugin's optional", "Call the plugin's setup function with this table", "An error"]
    answer: 3
    why: "Saves writing `config = function() require('x').setup({}) end`."
:::

## Loading on demand: is it worth it?

:::sort
prompt: "Load at once or on demand?"
buckets: [At once, On demand]
items:
  - {text: "Colour scheme", into: At once, why: "Otherwise it flickers."}
  - {text: "Debugger, used twice a week", into: On demand, why: "Large, seldom."}
  - {text: "Status line", into: At once, why: "You see it immediately."}
  - {text: "Picker for files", into: On demand, why: "At the key. The first time costs 20 ms, nobody notices."}
  - {text: "nvim-treesitter", into: At once, why: "It says itself in the README that it doesn't support loading later."}
:::

First **measure** whether it's slow at all (next lesson). Below 100 ms there's nothing to gain.

A well-made plugin does it by itself, by the way: it only defines commands at the start and loads the rest when you call them.

## What do you actually need?

A lot of what everybody had installed five years ago is built in:

:::cards
title: Before and today
items:
  - {front: "Commenting", back: "`gcc`, `gc` and a motion. Since 0.10."}
  - {front: "LSP setup", back: "`vim.lsp.enable('…')`. Since 0.11. nvim-lspconfig now only supplies the settings."}
  - {front: "Completion", back: "`autocomplete` and `vim.lsp.completion`. Since 0.11 and 0.12. blink.cmp for those who want more."}
  - {front: "Plugin manager", back: "`vim.pack`. Since 0.12."}
  - {front: "Undo tree, comparing folders", back: "`nvim.undotree`, `nvim.difftool`, supplied since 0.12, switch on with `:packadd`."}
  - {front: "Multiple cursors", back: "`Q`. Since 0.13."}
:::

What's still really worth it: a **picker** (fzf-lua, telescope, mini.pick or snacks), **gitsigns**, **conform** for formatting, **nvim-treesitter** for further languages. That's a complete setup.

:::order
prompt: "Before you install a plugin"
items:
  - "Is it built in already? `:h`"
  - "When was the last commit, how many open problems?"
  - "Read the README, the size and which other plugins it needs"
  - "Install it, **alone**, and use it for a week"
  - "Not used it? Out"
why: "Five new ones on one evening and then an error: which of them was it?"
:::

:::note
kind: warning
title: Foreign code with your rights
text: "A plugin can read every file that you can read, also `~/.ssh`. There's no fence around it. So: well-known authors, few plugins, look at the changes when updating (both managers show the commits), and don't update everything blindly every day."
:::

:::video
youtube_id: UE6XQTAxwE0
title: "NeoVim 0.12 Finally Gives You a Real Plugin Manager"
channel: Marco Peluso
minutes: 15
why: "vim.pack in use, compared with lazy.nvim."
:::

:::think
prompt: |
  Your configuration has 64 plugins. It starts in 90 ms, so everything's fine. Every two weeks something's broken after an update, and it takes you an hour. How do you get to a calmer state without starting again?
answer: |
  Startup time's the wrong measurement. What costs you is **maintenance**: 64 projects, each with its own idea of when something may change.

  1. **Go through the list, once.** Next to each: have I used it in the last month? (`:Lazy profile` shows what's been loaded at all.) From experience about a third are out at once.
  2. **What's built in by now?** Commenting, LSP configuration, perhaps completion. Another five or so.
  3. **Three plugins that do the same.** Two pickers, a file tree you never open.
  4. **Combine:** mini.nvim or snacks.nvim contain many small modules by one author, who changes them together. One project instead of ten.

  Then 25 are left, let's say.

  And change the update behaviour:

  - Not every two weeks and not on Monday morning, but once a month, on purpose, when you've got time.
  - Lockfile in Git. If something breaks: back to the old state within a minute, **go on working**, and look into it at the weekend.
  - For the important ones, fix a version (`version = '1.*'` or a tag) instead of the newest commit.

  The interesting question behind it: does each plugin save you more time than it costs? A picker, a hundred times a day: certainly. An animation when scrolling: well. It's allowed to be fun. But then it's a hobby, and you do it on Saturday and not five minutes before the meeting.
:::
