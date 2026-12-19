## 1
### Options, variables and the leader key

When Neovim starts it looks in its **configuration directory** for a file named `init.lua` and runs it before anything else. On Linux and macOS that directory is `~/.config/nvim` (more exactly `$XDG_CONFIG_HOME/nvim`), and `:echo stdpath('config')` prints the real path on your machine. Everything in this lesson goes in that file. The labs build the same thing in a temporary directory and load it into a headless editor, so the code you see run is the code you would put in your own `init.lua`.

An `init.lua` is just a script. A first one looks like this:

```lua
vim.g.mapleader = ' '          -- the key that <leader> stands for
vim.g.maplocalleader = '\\'    -- the same for buffer-local maps (rarely needed)

vim.opt.number = true          -- show line numbers
vim.opt.relativenumber = true  -- ... relative to the cursor
vim.opt.ignorecase = true      -- search ignores case ...
vim.opt.smartcase = true       -- ... unless the pattern has a capital
vim.opt.expandtab = true       -- spaces instead of tabs
vim.opt.shiftwidth = 2
vim.opt.scrolloff = 8          -- keep 8 lines visible above and below the cursor
vim.opt.splitright = true      -- new vertical splits open on the right
vim.opt.undofile = true        -- keep undo history across sessions
vim.opt.termguicolors = true
```

You learned most of these options in earlier lessons as `:set` commands, and you can see why a configuration file is mostly a list of them. Neovim's defaults are good (`hidden`, `incsearch`, `hlsearch` and `autoindent` are already on, as the buffers lesson noted), so the options you add are the ones that match how *you* work. A sensible habit is to add one only when you notice you keep typing a `:set` by hand, and to leave a short comment about why.

#### The leader key

A **leader key** is a prefix that is yours. Neovim and plugins use most of the unshifted keys for their own commands, so your own mappings start with a key that is deliberately left free, written `<leader>` in mappings. The usual choices are the space bar and the comma. The one rule is that **you must set `mapleader` before you create any mapping that uses it**, because `<leader>` is replaced by its current value at the time the mapping is defined. If you set it afterwards, those mappings keep the old leader, which is a backslash by default, and the symptom is a mapping that "does nothing". The lab sets it on the first line of the file, and shows `<leader>x` triggered by typing a space and an `x`.

#### Checking that it worked

When a setting does not seem to apply, ask the editor. `:set shiftwidth?` shows an option's value, `:verbose set shiftwidth?` tells you **which file last set it**, which is the fastest way to find a plugin or a filetype script that overrides you, and `:lua =vim.o.shiftwidth` does the same from Lua. `:echo $MYVIMRC` shows which file was loaded as your configuration.

## 2
### vim.keymap.set

A **mapping** makes one key sequence do the work of another. In Lua you create one with a single function:

```lua
vim.keymap.set(mode, lhs, rhs, opts)
```

`mode` is `'n'`, `'i'`, `'v'`, `'x'`, `'o'`, `'t'` or `'c'` for Normal, Insert, Visual-or-Select, Visual only, operator-pending, Terminal and Command-line mode, or a list of them: `{ 'n', 'v' }`. `lhs` is the keys the user types (`'<leader>w'`, `'jk'`, `'<C-s>'`), and `rhs` is what they do. The right side is either a **string** of keys or a command, or a **Lua function**:

```lua
vim.keymap.set('n', '<leader>w', '<cmd>write<cr>', { desc = 'Save file' })
vim.keymap.set('i', 'jk', '<Esc>', { desc = 'Leave Insert mode' })
vim.keymap.set('n', '<leader>x', function()
  vim.api.nvim_put({ 'hello' }, 'l', true, true)
end, { desc = 'Say hello' })
```

The first line is the classic: `<cmd>write<cr>` runs the command without leaving the current mode and without showing it on the command line, which makes it better than `:write<CR>` in a mapping. The second line shows why mappings and Insert-mode habits go together: typing `jk` quickly leaves Insert mode, and in the lab `ifoojk` ends with the buffer `foo` in Normal mode. (If you have been using `Esc` or `Ctrl-[`, you may not want this at all; it is shown because it is so common.)

#### The options table

The fourth argument is a table of options. The ones you will use:

```text
desc      a description. Shown by :map, by help pickers and by which-key style plugins. Always set it.
silent    don't echo the command
buffer    make the mapping local to a buffer (true for the current one, or a number)
expr      treat the right side as an expression that returns the keys to use
noremap   (default true here)
remap     set to true if you want the right side to trigger other mappings
```

**Non-recursive is the default** in `vim.keymap.set`, which is the behaviour you almost always want: the right side is read as built-in commands and does not expand your other mappings, so mappings cannot trigger each other in loops. With the old `:map` family you had to remember `noremap`; here you would have to ask for recursion with `remap = true`. The same function also takes a **count** into account: inside a function mapping, `vim.v.count1` is the count the user typed (or 1), and the harder task uses it, so `3<leader>d` duplicates a line three times. Because a mapping is only "typed" keys, you can test one as the labs do, by feeding the keys to the editor and looking at the result.

#### Listing and removing

`:nmap` lists Normal-mode mappings (and `:map` all of them), `:verbose nmap <leader>w` shows where one was defined, and `vim.fn.maparg('<leader>w', 'n', false, true)` returns its details as a table, which includes the `desc`. To remove one: `vim.keymap.del('n', '<leader>w')`. Plugins add their own mappings, which is why `:verbose` and `desc` pay off.

#### Choosing keys

Pick keys that do not shadow something useful. A mapping on a key that already has a Normal-mode meaning replaces it, so `vim.keymap.set('n', 's', ...)` takes away the substitute command. Prefix groups with the leader (`<leader>f` for file things, `<leader>g` for git, `<leader>l` for LSP), which keeps your own keys apart from the built-ins, lets a plugin like which-key show the group, and is easy to remember. Keep the **timeout** in mind: if you define both `<leader>f` and `<leader>ff`, Neovim waits for `timeoutlen` (1000 ms by default) after `<leader>f` to see whether another key is coming.

## 3
### Events, groups and user commands

An **autocommand** says "when this event happens, run that". Neovim has many events: `BufReadPost` (after reading a file into a buffer), `BufWritePre` (before writing), `FileType`, `TextYankPost` (after a yank), `InsertEnter`, `VimEnter`, `CursorHold`, `LspAttach` and more. `:help autocmd-events` lists them all.

```lua
local group = vim.api.nvim_create_augroup('trim', { clear = true })
vim.api.nvim_create_autocmd('BufWritePre', {
  group = group,
  pattern = '*',
  callback = function()
    local view = vim.fn.winsaveview()
    vim.cmd([[keeppatterns %s/\s\+$//e]])
    vim.fn.winrestview(view)
  end,
})
```

That is the second task: before every write, strip trailing whitespace. Each part earns its place. The **pattern** (`'*'`, `'*.py'`, `'markdown'` for `FileType`) limits which buffers or files it applies to. The **callback** is a Lua function (or you can give a Vimscript `command`). `keeppatterns` stops the substitute from changing your last search pattern, and `winsaveview`/`winrestview` put the cursor back where it was. The `e` flag makes the substitute silent when there is nothing to remove.

#### Why the group matters

An autocommand without a group is added **every time** the code runs. If you source your configuration again (`:source $MYVIMRC`, or a plugin that reloads), you end up with two copies that each run on every write, then three, and so on. A **named group created with `clear = true`** is emptied at the start of each run, so the code is safe to run any number of times. The lab shows it: the setup is run twice on purpose and `nvim_get_autocmds({ group = 'demo' })` still finds just one. The check for the second task does the same with your `init.lua` and fails if more than one remains. It also makes cleanup easy: `vim.api.nvim_del_augroup_by_name('trim')` removes the whole group.

Other useful options in the table: `once = true` runs the callback a single time and removes itself (the next lesson uses it for lazy loading), `buffer = n` limits it to one buffer, and `desc` documents it. A callback receives a table describing the event, with fields such as `buf`, `file` and `match`. Returning `true` from a callback removes the autocommand.

Some small, valuable examples: highlight text briefly when you yank it (`TextYankPost` with `vim.highlight.on_yank()`), restore the cursor to its last position when a file is opened, set options for one filetype in a `FileType` callback (though a file in `ftplugin/` is the cleaner place, as the last lesson shows), and create a missing directory before writing a file.

#### User commands

A **user command** gives a name to Lua code, so that you can run it from the command line, from a mapping, or from other commands:

```lua
vim.api.nvim_create_user_command('Shout', function(opts)
  vim.api.nvim_set_current_line(string.upper(opts.args))
end, { nargs = 1, desc = 'Replace the current line with upper-case text' })
```

User command names start with a capital letter. `nargs` says how many arguments the command takes (`0`, `1`, `'*'` for any number, `'?'` for none or one, `'+'` for at least one); the callback receives a table whose `args` is the text after the command name, plus `bang`, `range`, `line1`, `line2` and `fargs`. Other options give the command a `range`, a `bang` (`:Command!`), a `complete` function for Tab completion, and `bar` so that it can be followed by `|`. In the lab, `:Shout whisper` turns the line into `WHISPER`. When you have written a useful function in Lua, wrapping it in a command is how it becomes part of your everyday vocabulary, and the next lesson uses user commands as triggers.

#### Putting it together

An `init.lua` of fifty lines made of options, a few keymaps, and a handful of grouped autocommands already gives you a pleasant editor, and none of it needs a plugin. The labs build exactly that: a configuration that sets the leader and some options and maps a key to write the file (checking by typing the keys and reading the file back), a trailing-whitespace autocommand in its own group, and a mapping that is a Lua function using the typed count. In each case the check loads your `init.lua` into a fresh editor, so a typo or a forgotten leader shows up the same way it would in your own setup: as a mapping that does nothing.
