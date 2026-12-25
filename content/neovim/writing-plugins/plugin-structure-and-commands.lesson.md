---
title: From a drawer trick to a product
level: advanced
minutes: 11
summary: "Your 25 lines are useful. A colleague wants them too. Now different questions arise: where does what go, how do they set it, what happens with a typing error in the settings, and why should installing it alone cost nothing? A plugin's a folder with good manners."
outcomes:
  - Lay out a plugin's folders
  - Offer settings with defaults and checks
  - Provide commands with completion, and Plug mappings
  - Load only what's needed
key_points:
  - "plugin/ is run at every start. Keep it tiny."
  - "require inside the command, not at the top of the file."
  - Must work without setup.
  - Say which option's wrong, by name.
  - "Offer Plug mappings instead of taking keys."
references:
  - {kind: docs, title: "Developing Lua plugins", url: "https://neovim.io/doc/user/lua-plugin/", source: Neovim, minutes: 20, why: "The official recommendations: initialisation, lazy loading, keys, configuration. Compulsory reading before your first plugin."}
  - {kind: docs, title: "User commands", url: "https://neovim.io/doc/user/map/", source: Neovim, minutes: 12, why: "Arguments, ranges, completion, preview."}
  - {kind: code, title: "mini.nvim", url: "https://github.com/nvim-mini/mini.nvim", source: Evgeni Chasnovski, minutes: 20, why: "More than 40 small modules with the same structure. Exemplary for reading."}
interview:
  - q: Why should a plugin work without a setup call?
    level: advanced
    a: "Because sensible defaults are enough for most people, and because setup often mixes two things, configuring and starting. If the commands are defined in plugin and everything else is loaded at the first call, it works immediately after installing and costs nothing at startup. setup then only overrides settings, or is dropped entirely in favour of a table in vim.g."
  - q: What are Plug mappings good for?
    level: advanced
    a: "The plugin offers an action under a name that nobody can type, such as <Plug>(todos-open), and the user decides which key goes on it. So the plugin never covers foreign keys, and if it isn't installed, the user's mapping doesn't cause an error."
---
In your drawer there's a trick: a paper clip bent just so opens the stuck cupboard. For you it's enough. If you want to **sell** it, it needs a handle, instructions, and it mustn't scratch anything.

Your `:Todos` from the lesson before last is the paper clip.

## Where goes what

```text
todos.nvim/
├── plugin/todos.lua        run at every start. Tiny!
├── lua/todos/init.lua      the code. Waits for require
├── lua/todos/health.lua    for :checkhealth todos
├── doc/todos.txt           for :help todos
├── tests/
├── README.md
└── LICENSE
```

No registration, no manifest that's required. If the folder's on the `runtimepath`, it's a plugin.

:::slides
title: What's loaded when
nodes:
  s: panel 0,1.6 Start
  p: doc 5,1.6 plugin/todos.lua | 10 lines
  c: tool 10,1.6 :Todos
  l: db 15,1.6 lua/todos/ | 800 lines
frames:
  - title: "At the start"
    text: "Only the small file. It defines the command and nothing else. Cost: about 0.1 ms."
    links: ["s ~> p"]
    hot: [p]
  - title: "The user types :Todos"
    text: "Only **now** `require('todos')`, inside the command."
    links: ["s -> p", "p -> c", "c ~> l"]
    hot: [l]
  - title: "Whoever never uses it pays nothing"
    text: "Lazy loading, built into the plugin. Nobody has to configure it."
    links: ["s -> p"]
    hot: [s]
:::

```lua
-- not run here: this is the file plugin/todos.lua
if vim.g.loaded_todos then return end
vim.g.loaded_todos = true

vim.api.nvim_create_user_command('Todos', function(args)
  require('todos').open(args.fargs[1])           -- load only here
end, {
  nargs = '?',
  complete = function(lead)
    return vim.tbl_filter(function(w) return vim.startswith(w, lead) end, { 'TODO', 'FIXME', 'NOTE' })
  end,
  desc = 'Show TODOs in this file',
})
vim.keymap.set('n', '<Plug>(todos-open)', function() require('todos').open() end)
```

:::quiz
questions:
  - q: "At the top of `plugin/todos.lua` there's `local todos = require('todos')`. What's bad about that?"
    options: ["Syntax error", "The entire code's loaded at every start, even if nobody uses it", "Nothing", "It's only allowed once"]
    answer: 2
    why: "With 30 such plugins, you've got your half second at the start."
  - q: "Should your plugin put `<leader>t` on `:Todos` by itself?"
    options: ["No: the user perhaps already has something there. Offer <Plug>(todos-open) and write a suggestion in the README", "Yes, that's convenient", "Yes, with a warning", "Only at night"]
    answer: 1
    why: "Keys belong to the user."
:::

## Settings

```lua
local defaults = { words = { 'TODO', 'FIXME' }, width = 50, border = 'rounded' }
local config = vim.deepcopy(defaults)

local function setup(opts)
  opts = opts or {}
  for key in pairs(opts) do
    if defaults[key] == nil then error(("todos: unknown option '%s'"):format(key), 0) end
  end
  vim.validate({ width = { opts.width, 'number', true }, words = { opts.words, 'table', true } })
  config = vim.tbl_deep_extend('force', vim.deepcopy(defaults), opts)
  return config
end

print(setup({ width = 80 }).width, config.border)      --> 80 rounded
print(select(2, pcall(setup, { widht = 80 })))         --> todos: unknown option 'widht'
print(select(2, pcall(setup, { width = 'wide' })):match('width: .*'))   --> width: expected number, got string
```

:::cards
title: Four details that matter
items:
  - {front: "Always start from the defaults", back: "Not from the last configuration. Otherwise a second `setup()` mixes with the first."}
  - {front: "Say the wrong name", back: "`widht`: without a check, simply nothing happens, and somebody searches for an hour."}
  - {front: "Must work without setup", back: "`config` is already filled with defaults. Many users never call it."}
  - {front: "Lists are replaced", back: "`words = {'HACK'}` replaces the list and doesn't extend it. Write that in the documentation."}
:::

(From 0.11 on, `vim.validate('width', opts.width, 'number', true)` is the newer, faster form, one call per value.)

:::compare
title: setup() or vim.g?
tabs:
  - label: "setup()"
    text: |
      `require('todos').setup({ … })`. Everybody knows it.

      Drawback: it loads the module at the start, and people think they've **got to** call it.
  - label: "vim.g"
    text: |
      `vim.g.todos = { width = 80 }`. Loads nothing, the order doesn't matter, also works from Vimscript. The plugin reads it when it's first used.

      The official documentation regards both as good.
  - label: What isn't good
    text: |
      A `setup()` without which *nothing* works, although all the values are defaults.
:::

## Commands

:::sort
prompt: "What's the best form?"
buckets: [Subcommand, "Plug mapping", Lua function]
items:
  - {text: "`:Todos list`, `:Todos next`, `:Todos clear`", into: Subcommand, why: "One name with completion instead of three commands in everybody's list."}
  - {text: "An action for a key", into: Plug mapping, why: "The user decides on the key."}
  - {text: "Other plugins should use the result", into: Lua function, why: "`require('todos').get(buf)` returns data and shows nothing."}
:::

Hence separate **computing** from **showing** in the code: one function that returns the list, and one that displays it. The first can be tested and used by others.

:::order
prompt: "From the drawer to the plugin"
items:
  - "Folder `todos.nvim`, code to `lua/todos/init.lua`"
  - "`plugin/todos.lua` with the command"
  - "Try it: `nvim --clean --cmd 'set rtp+=~/code/todos.nvim'`"
  - "Defaults, checks, `<Plug>`"
  - "README with a picture and installation, `doc/`"
  - "Tests, version, publish"
why: "`--clean` in step 3 is worth a lot: it shows whether your plugin secretly depends on your own configuration."
:::

:::note
kind: tip
title: ":checkhealth"
text: "`lua/todos/health.lua` with a function `check()`: is ripgrep there? is the version new enough? are there unknown options? `vim.health.ok()`, `.warn()`, `.error()`. 15 lines that spare you half of all bug reports."
:::

:::video
youtube_id: fmaGXJdcKEE
title: "Code Your Own Neovim Plugin, Tutorial."
channel: Jonkero
minutes: 24
why: "From the empty folder to a plugin that others can install."
:::

:::think
prompt: |
  Your plugin's got 300 users. You want to rename the option `width` to `max_width`, since `width` was a bad name from the start. How do you do it without 300 people having a broken editor on Monday morning?
answer: |
  First ask: is it necessary? A mediocre name that works beats a good one that breaks 300 configurations. If `width` isn't actually misleading: leave it.

  If it has to be, in two steps:

  **Version 1.4** (nothing breaks):

  - `max_width` is the new one, is in the documentation.
  - `width` goes on working. If it's set and `max_width` isn't, take it over.
  - A note, **once per session**: `vim.deprecate('width', 'max_width', '2.0.0', 'todos.nvim')`. This function exists for exactly this, the user can also find it in `:checkhealth vim.deprecated`.
  - An entry in the CHANGELOG.

  **Version 2.0** (months later): `width` is removed. The check for unknown options now says not just "unknown option 'width'", but: "'width' is called 'max_width' since 2.0". This one sentence costs you a line and spares 300 people the search.

  The larger number says: "Here something breaks." Whoever has installed `version = '1.*'` gets nothing of it until they want to.

  What I would *not* do: quietly interpret `width` differently. "It's now the maximum width instead of the fixed one" with the same name is the worst change of all, since nothing complains, it just looks a bit strange.

  And before the next version 1.0: think about the names for longer. They're the only thing about a plugin that you can't change cheaply.
:::
