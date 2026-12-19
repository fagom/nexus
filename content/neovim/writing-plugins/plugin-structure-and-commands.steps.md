## 1
### Where each piece goes

A plugin is a directory that Neovim adds to its **runtimepath**. Nothing else makes it a plugin: no manifest, no registration. When the directory is on the runtimepath, Neovim looks inside it for well-known folders, exactly as it does for your own configuration (the previous module's `lua/`, `plugin/` and `ftplugin/`). A plugin manager's job is only to put the directory there, which is why everything you learned about config structure applies.

```text
hello.nvim/
  lua/hello/init.lua       the code: require('hello')
  lua/hello/health.lua     :checkhealth hello
  plugin/hello.lua         runs at startup: commands and mappings only
  doc/hello.txt            :help hello
  README.md
```

**`lua/<name>/`** holds the code. `require('hello')` loads `lua/hello/init.lua`, and `require('hello.util')` loads `lua/hello/util.lua`. The folder name is a global namespace shared with every other plugin, so **use a name that is unlikely to clash** and keep all your modules inside that one folder. A plugin that puts `lua/utils.lua` at the top level will collide with another plugin that does the same.

**`plugin/<name>.lua`** is sourced once at startup, so it is where the user-facing entry points are declared: commands, `<Plug>` mappings and sometimes an autocommand group. It must be **small and cheap**, because every user pays for it on every launch. The best `plugin/` file does not load your real code at all; it defines a command whose callback does `require('hello')` when first run.

The lab shows it. The plugin directory is loaded by the editor config, and the first line prints `loaded at startup? False | command exists: 2`. The command `:Hello` exists (2 means "a full command is defined") but the module `hello` has not been loaded. Running `:Hello Ada` appends `Hello, Ada!` and only then is `package.loaded['hello']` true. This is the idea behind lazy loading, and it is built into well-designed plugins before any manager gets involved.

**`doc/<name>.txt`** is the help file; `:helptags ALL` (or a plugin manager) builds the tag index so that `:help hello` works. **`lua/<name>/health.lua`** exports `check()`, which `:checkhealth hello` runs to report whether the plugin's requirements are met (the editor version, an external program, a configuration problem). There are also `ftplugin/`, `after/`, `syntax/`, `colors/` and `autoload/` folders for plugins that need them, with the same rules as in your config.

#### No work at load time

A plugin should be idle until used. The costs at load are paid by everyone, including users who never run the plugin's command. So: do not call `setup` for the user, do not scan the filesystem, do not start a process, and do not define a hundred autocommands. Define the minimum that lets the user reach the plugin, and do the rest on first use.

## 2
### Defaults, merging and validation

Most plugins take options. The standard shape is:

```lua
local M = {}
M.defaults = { greeting = 'Hello', punctuation = '!' }
M.opts = vim.deepcopy(M.defaults)

function M.setup(opts)
  M.opts = vim.tbl_deep_extend('force', M.defaults, opts or {})
end
```

`vim.tbl_deep_extend('force', a, b)` returns a **new** table with `b`'s values overriding `a`'s, recursively. (`'keep'` would let earlier tables win; `'error'` raises on a conflict.) Two details matter and the first task's check tests them. First, merge from `M.defaults` **every time** rather than from the current options: the lab calls `setup({ greeting = 'Hi' })` and then `setup({ punctuation = '?' })` and the result is `Hello, Ada?`, not `Hi, Ada?`. Calling `setup` should mean "these are my options", not "change these". Second, `opts or {}` makes `setup()` work with no arguments, and the module must work without any call to `setup` at all (`greet` before `setup` returns `Hello, Ada!`), because users should be able to rely on defaults.

Do not mutate the defaults table: `vim.deepcopy` the starting options, and do not hand out references to internal tables that a caller could change.

#### Validate loudly

A typo in an option is silent by default: `greting = 'Hi'` is just an unused key. The harder task makes `setup` reject it:

```lua
for key in pairs(opts) do
  if M.defaults[key] == nil then error('unknown option: ' .. key) end
end
vim.validate({
  greeting = { opts.greeting, 'string', true },   -- value, expected type, optional?
  punctuation = { opts.punctuation, 'string', true },
})
```

`vim.validate` raises an error like `greeting: expected string, got number`, which the lab prints. The `true` marks an option optional; the type can be a name, a list of names (`{'string','function'}`), or a function for a custom check. Unknown keys are checked by hand. The check calls `pcall(setup, {...})` with a wrong type, a wrong table and a misspelled key, and expects the error message to **contain the option name** each time. Error messages that name the option are what turn a ten-minute debugging session into a ten-second fix. (In newer Neovim versions `vim.validate` also accepts a different call form, `vim.validate('greeting', value, 'string', true)`; the table form shown here works across the versions in common use.)

#### Where options live

Keep the merged table in the module (`M.opts`) and read from it in the code. Avoid copying values into locals at `setup` time unless the code never needs to react to later changes. For per-buffer behaviour, do not store state on the module: use `vim.b[buf]` or a table keyed by buffer number that you clean up. For anything the user can also set through a Vim variable (`vim.g.hello_greeting`), document which one wins; the usual rule is that `setup` options take precedence and variables are a fallback.

## 3
### Commands, completion, Plug and docs

#### User commands

```lua
vim.api.nvim_create_user_command('Hello', function(a)
  local name = a.args ~= '' and a.args or 'world'
  vim.api.nvim_buf_set_lines(0, -1, -1, false, { require('hello').greet(name) })
end, {
  nargs = '?',
  desc = 'Append a greeting',
  complete = function(lead) ... end,
})
```

The callback receives a table: `args` (the text after the command), `fargs` (split on whitespace), `bang` (true if the command was given with `!`), `range`/`line1`/`line2` (for commands that take a range), `count`, `mods` and `smods`. The options are `nargs` (`0`, `1`, `'?'`, `'*'`, `'+'`), `range`, `bang`, `bar`, `complete`, `desc` and `force`. Command names must start with an uppercase letter. Give every command a `desc`: it appears in the command list and in `:command Hello`.

Two points make plugin commands good. Keep the callback tiny and `require` inside it (the second task's check asserts that `package.loaded['hello']` is `nil` before the command runs). And design the **names**: a prefix shared by the plugin's commands, or one command with subcommands (`:Hello greet`, `:Hello stop`) completed from a table, is friendlier than many unrelated names.

#### Completion

`complete` can be a list of built-in types (`'file'`, `'buffer'`, `'option'`, `'customlist,v:lua....'`) or a Lua function that receives `(arglead, cmdline, cursorpos)` and returns the candidates. The lab's function returns the names that start with what has been typed, using `vim.startswith`, and `vim.fn.getcompletion('Hello A', 'cmdline')` returns `['Ada', 'Alan']` while `'Hello B'` returns `['Bob']`. That `getcompletion` call is also how you test completion without typing, which is what the check does. Return only matching candidates: Neovim does not filter the list for you when you supply a function.

#### `<Plug>` mappings

Plugins should not choose the user's keys. Instead they define **`<Plug>(name-action)`** mappings, which are named, unlikely-to-clash actions, and let users bind them:

```lua
vim.keymap.set('n', '<Plug>(hello-greet)', '<cmd>Hello<cr>', { desc = 'Append a greeting' })
-- in the user's config:
vim.keymap.set('n', '<leader>h', '<Plug>(hello-greet)', { remap = true })
```

The user's mapping needs `remap = true`, because mappings to `<Plug>` names must be expanded (the lab shows this explicitly; without it nothing happens). The plugin can also offer a default key that the user can disable, but never override an existing mapping.

#### Help and health

A help file in `doc/hello.txt` uses a small markup: a first line `*hello.txt* Short description`, section headings in caps with `~`, tags between asterisks (`*:Hello*`), and links between pipes (`|:Hello|`). Run `:helptags doc` once (plugin managers do it) and `:help :Hello` works. A `health.lua` with `vim.health.start`, `ok`, `warn`, `error` and `info` checks what the plugin needs, so a user's first bug report starts with the output of `:checkhealth hello`.

#### What the tasks check

The module task builds `lua/hello/init.lua` with `defaults`, `setup` and `greet`, and the check calls them in the orders that expose the usual bugs (greet before setup, setup twice, setup with nil). The command task builds `plugin/hello.lua` and checks that it does not load the module early, that the command appends at the **end** of the buffer, and that completion works. The harder task adds validation that names the faulty option. Together they are the skeleton of a real plugin; the next lesson shows how to test it headlessly, keep it fast and release it.
