## 1
### Packages and the runtimepath

A **plugin** is a directory laid out like your own configuration directory. It may contain `plugin/` (files sourced at startup), `lua/` (modules you `require`), `ftplugin/` (per filetype), `doc/` (help files), `colors/` (colour schemes), `after/` and more. Neovim does not have a separate concept of "installed": a plugin is loaded when its directory is on the **runtimepath**, the ordered list of directories Neovim searches for all of those names. `:echo &runtimepath` or `:lua vim.print(vim.api.nvim_list_runtime_paths())` shows it. Your configuration directory is on it, and so are the editor's own runtime files.

So "loading a plugin" has exactly two meanings: put its directory on the runtimepath, and source its `plugin/` files. Everything else (a manager, a lockfile, lazy loading) is built on those two steps.

#### Packages: the built-in way

Neovim's built-in answer is **packages**. Any directory of the form

```text
<data dir>/site/pack/<group>/start/<plugin>     loaded at startup
<data dir>/site/pack/<group>/opt/<plugin>       loaded on demand with :packadd
```

is a package. `<data dir>` is `stdpath('data')`, usually `~/.local/share/nvim`, and `<group>` is any folder name you like. The first lab cell creates one of each and starts Neovim: the `start` plugin has already run (`g:eager_loaded` is true) and is on the runtimepath, while the `opt` plugin has not run and is not on the runtimepath. After `:packadd lazyone` both are true and its command exists. That is the whole mechanism. You could manage plugins with `git clone` into those directories and nothing else, and some people do.

Two details help. A Lua module inside a plugin (`lua/lazyone/init.lua`) can be `require`d only once the plugin is on the runtimepath, which is why the lab's `require('lazyone')` comes after `packadd`. And `:packadd!` with a bang adds the directory to the runtimepath but leaves sourcing the `plugin/` files to the normal startup phase, which is useful inside `init.lua` when you want a plugin's Lua modules available to your own configuration code.

The order of loading, shown in the last lesson of this module, is: `init.lua`, then the `plugin/` files on the runtimepath (your configuration's own first), then `start` packages, then `after/` directories.

#### Why you want a manager

Packages place and load files. They do not download anything, record versions, handle a plugin that needs another plugin, build a plugin that compiles code, update, roll back, or show you what is installed. Doing those by hand across several machines becomes tedious, and **reproducibility** matters: a plugin's `main` branch can break you on the day you set up a new laptop. That is the job of a plugin manager.

## 2
### Specs, opts and the lockfile

**lazy.nvim** is the most widely used manager. It is a plugin itself, installed with a few lines at the top of `init.lua` that clone it if it is missing and put it on the runtimepath. Its documentation at `lazy.folke.io` gives the current bootstrap snippet; its shape is:

```lua
local lazypath = vim.fn.stdpath('data') .. '/lazy/lazy.nvim'
if not vim.uv.fs_stat(lazypath) then
  vim.fn.system({ 'git', 'clone', '--filter=blob:none', '--branch=stable',
                  'https://github.com/folke/lazy.nvim.git', lazypath })
end
vim.opt.rtp:prepend(lazypath)

require('lazy').setup({
  { 'folke/tokyonight.nvim', lazy = false, priority = 1000, opts = {} },
  { 'nvim-telescope/telescope.nvim', cmd = 'Telescope', dependencies = { 'nvim-lua/plenary.nvim' } },
})
```

The labs cannot reach the network, so they do not run lazy.nvim itself. They build the same behaviour from local packages, so that you see what the manager does for you. Everything below is how you *describe* plugins to it.

#### A spec is a table

Each entry is a **spec**: a table whose first element is the repository (`'owner/repo'`) and whose other fields say how to treat it. The ones to know:

```text
dependencies   other plugins that must be loaded first
opts           a table passed to the plugin's setup() function
config         a function to run after the plugin loads (instead of opts, when you need code)
init           a function that runs at startup, always, even if the plugin is lazy
build          a command or function to run after install or update (for example compiling)
version/branch/tag/commit   which revision to follow
enabled / cond              turn a plugin off, or load it only when a condition holds
priority       load order among start plugins (colour schemes use a high number)
lazy           true or false, to force the choice
event / cmd / ft / keys     lazy-loading triggers (the next step)
```

`opts` is the one you will write most. When a spec has `opts` and no `config`, lazy.nvim calls `require('<plugin module>').setup(opts)` for you, and it **merges** the `opts` of several specs for the same plugin. That makes a configuration modular: a spec in one file can add a few options to a plugin that another file declared. The lab's `setup(opts)` cell shows the underlying call: a plugin's `lua/<name>/init.lua` returns a table with a `setup` function, which is how most plugins accept their settings.

Specs can also live in separate files. If `init.lua` calls `require('lazy').setup('plugins')` (or `{ { import = 'plugins' } }`), lazy.nvim loads every file under `lua/plugins/`, each returning a spec or a list of specs, so one file per plugin or per topic is a natural layout.

#### The lockfile

lazy.nvim writes a file called `lazy-lock.json` in your configuration directory. It records the exact commit of every installed plugin. Commit it to Git with the rest of your configuration. `:Lazy update` moves plugins to their newest revisions and rewrites the lockfile, and `:Lazy restore` puts the plugins back to the revisions in the file, so a new machine, or a bad update, is fixed by a command. `:Lazy` opens a window that lists plugins, their state and how long each took to load, and `:Lazy sync` installs, updates and cleans in one go. `:Lazy profile` and `:Lazy log` show timings and what changed.

#### Alternatives, and a security note

Older managers exist (`packer.nvim` is no longer maintained, `vim-plug` still works for Vim and Neovim), `mini.deps` is a small Lua one, and recent Neovim releases are adding a built-in manager (`vim.pack`; check `:help vim.pack` in your version, because the labs run 0.10 and it is not in it). The concepts transfer: a list of plugins, a lockfile, a way to load on demand.

A plugin is **code that runs inside your editor with your permissions**: it can read your files, run shell commands and use the network. Treat a plugin the way you would a dependency in a build. Prefer well known, maintained ones, read what a new one does before installing it, pin versions with the lockfile, and be wary of "starter" lists of fifty plugins that you do not understand.

## 3
### Load on event, command, filetype or key

Every plugin you load at startup costs time and memory, even if you do not use it until much later. **Lazy loading** means leaving a plugin unloaded until something needs it. lazy.nvim does this when a spec has a trigger:

```text
cmd = 'Telescope'                  load when the command is first run
ft = { 'markdown', 'lua' }         load when a buffer gets one of those filetypes
event = 'InsertEnter'              load on an autocommand event ('VeryLazy' = after startup)
keys = { { '<leader>f', desc = 'Find' } }   load when the key is first pressed
```

It works by creating a **stub** for the trigger. A stub command named `Telescope` is defined at startup; the first time you run it, lazy.nvim removes the stub, loads the plugin (which defines the real command), and runs the command again with your arguments. The first lab task does exactly that, with `nvim_create_user_command` for the stub, `nvim_del_user_command` to remove it, `vim.cmd.packadd('lazyone')` to load, and a re-run:

```lua
vim.api.nvim_create_user_command('LazyOne', function(o)
  vim.api.nvim_del_user_command('LazyOne')   -- remove the stub
  vim.cmd.packadd('lazyone')                 -- the plugin defines the real LazyOne
  vim.cmd('LazyOne ' .. o.args)              -- run what the user typed
end, { nargs = '*' })
```

The check proves each point: nothing loaded at startup, the first run loads and also executes, the second run goes straight to the real command, and the real command is the one that exists afterwards. For a filetype, an autocommand with `once = true` is the stub: on the first `FileType markdown` it runs `packadd` and the plugin's `setup`, and then removes itself. A key trigger defines a stub mapping that loads the plugin, removes itself and replays the keys.

#### The harder task

The last task asks you to write a tiny manager: a function that receives a list of specs and, for each, loads immediately, or on a command, or on a filetype. It is the same three ideas in a loop, with the loading written once in a local function that each trigger calls. If you can write it, you have understood what a lazy-loading manager is: a table of triggers, a stub per trigger, and a function that loads a plugin and then forgets the stub.

#### When lazy loading helps, and when it does not

The gain is startup time and less work for the editor at the beginning. As a rough guide, a configuration that starts in a few tens of milliseconds is comfortable and one that takes hundreds of milliseconds usually has something heavy loaded eagerly. The cost is complexity and some odd behaviour: a lazy command has no Tab completion or help until its plugin loads, a `keys` stub shows the plugin's mappings only after the first use, an error in the trigger shows up far from where you configured it, and a plugin that expected to load at startup (a colour scheme, a statusline, anything that sets up the first screen) flickers or misbehaves when loaded late. So load eagerly the things you need immediately, with `lazy = false` and a `priority` for colour schemes, and lazy load the rest.

Many plugins are already written to do almost nothing until you call them, so lazy loading them gains little. lazy.nvim itself recommends not to worry about it unless you measure a problem. The way to know is to measure (the last lesson shows how) before and after, rather than lazy loading everything on principle.

#### Putting it together

The module so far is: Lua (lesson 1), the configuration file's three pieces (lesson 2), and plugins (this lesson). The labs here use no network: local packages stand in for downloaded plugins, and your own `init.lua` plays the manager. That is deliberate. Once you can write the loader yourself, a lazy.nvim spec reads as a short description of something you understand, and an error such as "plugin not loaded when I pressed the key" becomes a question you can answer: which trigger is defined, what does its stub do, and did the plugin define what the stub re-runs?
