## 1
### One language, two worlds

Neovim has two scripting languages. **Vimscript** is the old one, inherited from Vim, and it still works everywhere. **Lua** is the new one, and it is a first-class citizen: Neovim embeds a Lua interpreter (LuaJIT, which implements Lua 5.1 with a few extras), the editor's own newer features are written in it, and nearly every modern plugin is too. This module teaches Lua because that is where your configuration and the plugins you will read live. You do not need to learn Vimscript to be an expert, though you will meet the odd line of it.

The first box of the diagram is you, the second is a **chunk** of Lua, the third is the `vim` table that connects Lua to the editor, and the fourth is the editor's state: buffers, options, mappings. The whole lesson is about the third box.

#### Running Lua

There are four common ways, from quickest to most permanent:

```text
:lua print(1 + 1)          run one line of Lua
:=1 + 1                    evaluate an expression and print it (short for :lua =...)
:luafile %                 run the whole current file as Lua
:source %                  does the same for a .lua file (and for Vimscript files)
```

The second form is the one you will use most when exploring. `:=vim.o.shiftwidth` prints the value, and `:lua vim.print(some_table)` prints a table in a readable form. Anything you try in the command line you can paste into a file later.

The labs call `e.lua("return ...")`, which runs a chunk and hands the value back to Python. It is the same interpreter that `:lua` uses, so whatever works there works here.

#### A short tour of the language

If you have used any scripting language, Lua will feel small. These are the points that trip people up:

```lua
local name = "nvim"            -- local variables; without local, a variable is global
local list = { "a", "b", "c" } -- a table used as a list: indexes start at 1, not 0
local map  = { key = "value" } -- the same table type used as a dictionary
print(#list, list[1], map.key) -- # is the length; map.key is map["key"]
print("x" .. 1)                -- .. joins strings
if name ~= "vim" and not false then end   -- ~= is "not equal"
for i, v in ipairs(list) do end           -- iterate a list in order
for k, v in pairs(map) do end             -- iterate any table, in no fixed order
local function add(a, b) return a + b end
```

Three details deserve their own sentence. Only `nil` and `false` are false in a condition, so **`0` and the empty string are true**, which matters because Vimscript functions that you call from Lua return `0` or `1`: `if vim.fn.has('nonexistent') then` is always true, so write `== 1`. Tables are the only data structure, and a "list" is just a table with keys 1, 2, 3, so there is no separate array type. And Lua's **patterns** (`string.find`, `string.match`, `vim.split`) look like regular expressions but are a simpler, different language; for Vim's regular expressions use `vim.regex` or `vim.fn.match`.

#### Modules and require

A file in a `lua/` directory on the runtimepath is a module. If your configuration directory has `lua/greet.lua` containing `return { hello = function() print('hi') end }`, then `require('greet').hello()` loads it, runs it once, and returns the table. A dotted name maps to folders: `require('config.options')` loads `lua/config/options.lua`, or `lua/config/options/init.lua`. The result is cached, which the last lesson of the module shows.

## 2
### The vim table

Everything the editor exposes is reachable from one global table named `vim`. These are the parts you need.

#### Options: vim.o, vim.bo, vim.wo, vim.go, vim.opt

Neovim has three kinds of option. Some are **global**, some belong to a **buffer** (`shiftwidth`, `expandtab`, `filetype`), and some to a **window** (`number`, `wrap`). Each style of access exists for them:

```lua
vim.o.shiftwidth = 2        -- like :set shiftwidth=2 (sets the local and the global value)
vim.bo.shiftwidth = 2       -- buffer-local value only
vim.wo.number = true        -- window-local value only
vim.go.shiftwidth           -- the global value only
vim.opt.listchars = { tab = '>-', trail = '.' }   -- a table for a list or map option
vim.opt.formatoptions:remove('t')                 -- change one flag of a flag list
```

The first lab cell shows the difference. After `vim.o.shiftwidth = 2`, reading it through `vim.o`, `vim.bo` and `vim.go` gives `2` three times. After `vim.bo.expandtab = true`, the buffer says `true` and the global value stays `false`. That is exactly what the first task asks for: **change this buffer and leave the default alone**. In a configuration you usually want the global value, so `vim.opt` and `vim.o` are the normal choice there. `vim.bo` is for per-buffer changes, such as in a filetype plugin.

`vim.opt` returns an object, which is why it can take a table (`listchars` above prints as `tab:>-,trail:.`) and offers `:append()`, `:prepend()`, `:remove()` and `:get()` for options that hold lists (`wildignore`, `path`) or flags (`formatoptions`, `shortmess`). For a plain number, string or boolean, `vim.o` is shorter.

#### Variables: vim.g, vim.b, vim.w, vim.t, vim.v, vim.env

```lua
vim.g.mapleader = ' '       -- global variable, like :let g:mapleader = ' '
vim.b.note = 'mine'         -- buffer variable
vim.v.count1                -- read-only variables set by the editor (the count, v:errmsg ...)
vim.env.HOME                -- environment variables
```

Setting a variable to `nil` removes it. One behaviour causes real bugs: **reading a table out of `vim.g` gives you a copy**. The lab shows it. After `vim.g.list = {1, 2}`, the statement `local l = vim.g.list; l[1] = 99` changes only the copy, and `g:list` is still `[1, 2]`. Assign it back (`vim.g.list = l`) and it becomes `[99, 2]`. The same is true for `vim.b` and `vim.w`. A related detail: converting to Vimscript cannot tell an empty list from an empty dictionary, so `vim.g.x = {}` stores a list, and `vim.empty_dict()` is how you ask for a dictionary.

#### Calling Vimscript: vim.fn and vim.cmd

`vim.fn` gives you every Vimscript function, built in or user-defined, as a Lua function: `vim.fn.toupper('shout')`, `vim.fn.line('$')`, `vim.fn.expand('%:p')`, `vim.fn.getline(1, '$')`. Lists and dictionaries convert to tables, and booleans come back as `0` and `1`, so remember the truthiness warning above. `vim.cmd` runs an Ex command: `vim.cmd('write')`, a multi-line string of commands in `vim.cmd([[ ... ]])`, or the callable form `vim.cmd.packadd('name')`. When you want a command's output, `vim.api.nvim_exec2('echo 1+1', { output = true }).output` returns it as a string.

#### The API: vim.api.nvim_*

The functions in `vim.api` are the editor's stable, typed interface. The same functions are available to any program that talks to Neovim over RPC, which is exactly how the lab's Python client works. They have long names and consistent argument orders:

```lua
vim.api.nvim_get_current_line()
vim.api.nvim_buf_get_lines(0, 0, -1, false)   -- buffer 0 = the current one; start, end, strict
vim.api.nvim_buf_set_lines(0, row, row, false, { 'new line' })
vim.api.nvim_win_get_cursor(0)                -- { row, col }: row from 1, col from 0
vim.api.nvim_create_autocmd(...)  vim.api.nvim_create_user_command(...)
```

The one thing to learn is the **indexing**. In the API, lines and columns are **zero-based** and ranges are end-exclusive, with `-1` meaning "the end", while Lua tables and the `vim.fn` functions (`line()`, `col()`) are one-based. `nvim_buf_get_lines(0, 0, 2, false)` returns the first two lines, and `nvim_buf_get_lines(0, -2, -1, false)` the last one. The cursor is the odd one out: `nvim_win_get_cursor` gives a one-based row with a zero-based column. When a result is off by one, this is nearly always why.

## 3
### Tables, modules and errors

#### Helpers worth knowing

Neovim adds a small standard library on top of Lua, in the `vim` table:

```lua
vim.split('a,b,c', ',')                         --> { 'a', 'b', 'c' }
vim.trim('  x ')  vim.startswith(s, 'he')
vim.tbl_extend('force', a, b)                    -- merge tables (right wins)
vim.tbl_deep_extend('force', a, b)               -- merge nested tables too
vim.iter({ 1, 2, 3 }):map(function(x) return x * 2 end):totable()   --> { 2, 4, 6 }
vim.inspect(t)  vim.print(t)                     -- a readable dump of any value
vim.system({ 'echo', 'hi' }, { text = true }):wait()   -- run a program, get code and stdout
vim.notify('message', vim.log.levels.WARN)       -- show a message the right way
vim.schedule(fn)  vim.defer_fn(fn, 100)          -- run later, on the main loop
vim.uv.hrtime()                                  -- libuv: timers, files, sockets, a clock
```

Notice that `vim.split` takes a Lua pattern as its separator unless you pass `{ plain = true }`, which is why the harder task can use `'%s+'` to split on runs of whitespace. `vim.uv` is the libuv binding (earlier versions call it `vim.loop`, and still accept that name); it gives you a nanosecond clock, which the last lesson uses to time your configuration.

#### Errors are values

Lua has no exceptions in the usual sense. A function signals failure with `error(...)`, and the caller catches it with `pcall`:

```lua
local ok, result = pcall(require, 'maybe.missing')
if not ok then vim.notify('could not load: ' .. result, vim.log.levels.WARN) end
```

`pcall` returns `true` and the results, or `false` and the error message. The lab prints `[False, '[string "<nvim>"]:1: boom']` for `error('boom')`, a message with the place where it happened. In a configuration you wrap the things that may fail (loading an optional module, calling a plugin's `setup`) so that one problem does not stop the whole file from running. A bare error in `init.lua` halts it at that line, and everything after it is skipped, which is the most frequent reason for "half my config does not work".

#### Where to look things up

Neovim documents itself, and the habit of asking it will serve you more than any list. `:help lua-guide` is a tutorial, `:help lua` is the API reference, and `:help vim.keymap.set()` takes you straight to one function. `:help api` lists every `nvim_*` function, and each has a one-line description. If you want to see how a built-in feature is written, the runtime files are Lua under the install's `runtime/lua/vim/`, and reading them is a good way to learn idioms.

#### Putting it together

The labs use all of this on a real editor: they read options three ways, change a buffer-local option without touching the global, store a variable and see the copy effect, call API functions, and use `pcall` on a missing module. The tasks then ask you to set up a buffer, to summarise it with the API (count the lines and find the longest, remembering the zero-based, end-exclusive convention), and to collect the distinct words with a table used as a set. Nothing here is long, and each piece will return in the next lessons: the options and keymaps lesson uses `vim.opt` and `vim.keymap`, the plugin lesson uses `vim.cmd` and `vim.api`, and the last lesson uses `pcall` and `vim.uv`.
