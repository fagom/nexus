---
title: The control room behind the editor
level: intermediate
minutes: 11
summary: "Up to now you've driven the car. Now you open the bonnet. Behind it there's Lua, a small language that you can learn in an evening, and one single table called vim, through which you reach everything. Afterwards you'll understand every configuration you see on GitHub."
outcomes:
  - Read and write Lua well enough for a configuration
  - Find your way around the vim table
  - Use modules and catch errors
  - Avoid the typical traps
key_points:
  - Lua has one data structure, the table, and counts from 1.
  - "vim.o for options, vim.g for variables, vim.fn for old functions, vim.api for the core."
  - "local always. Without it, everything's global."
  - "require loads a file once and remembers the result."
  - "Only nil and false are false. 0 is true."
references:
  - {kind: docs, title: "Using Lua in Nvim", url: "https://neovim.io/doc/user/lua-guide/", source: Neovim, minutes: 25, why: "The official introduction, and the best. Read it once from top to bottom."}
  - {kind: article, title: "Learn Lua in Y Minutes", url: "https://learnxinyminutes.com/lua/", source: Learn X in Y Minutes, minutes: 15, why: "The entire language in one commented file."}
  - {kind: docs, title: "Lua engine", url: "https://neovim.io/doc/user/lua/", source: Neovim, minutes: 30, why: "The standard library vim.*: strings, tables, iterators, files."}
interview:
  - q: What's the difference between vim.fn, vim.api and vim.cmd?
    level: intermediate
    a: "vim.fn calls functions from Vimscript, such as expand or getline, positions there usually count from 1. vim.api is the core API, typed and stable, also reachable from other languages, there you mostly count from 0. vim.cmd runs a command as if I'd typed it after the colon. For plugins I take the API as far as it goes."
  - q: Why does my change in a Lua module have no effect until I restart?
    level: intermediate
    a: "Because require loads a file once and keeps the result in package.loaded. Calling it again returns the same table. For trying things out you can set package.loaded of the name to nil, or restart, since 0.12 there's the command :restart for that."
---
You've driven the car long enough. Now open the bonnet.

Underneath there's **Lua**: a small language, made for being built into other programs (games, routers, nginx, Redis, Neovim). It's got so few rules that one page is enough.

## Lua on one page

```lua
local name = 'Asha'                       -- always write local
local shop = { 'tea', 'rice' }            -- a table as a list
local price = { tea = 20, rice = 60 }     -- the same thing as a dictionary

print(shop[1])               --> tea
print(#shop)                 --> 2
print(price.tea)             --> 20
print('Hello ' .. name)      --> Hello Asha

local function total(items)
  local sum = 0
  for _, item in ipairs(items) do         -- ipairs: lists, in order
    sum = sum + price[item]
  end
  return sum
end
print(total(shop))           --> 80

if name ~= 'Ravi' then print('not Ravi') end   --> not Ravi
```

:::cards
title: What surprises people from other languages
items:
  - {front: "Counting starts at **1**", back: "`shop[1]` is the first. `shop[0]` is `nil`."}
  - {front: "`~=` means \"not equal\"", back: "And `..` joins texts, `#` gives the length."}
  - {front: "Only `nil` and `false` are false", back: "`0` and `''` are **true**! `if count then` doesn't check for zero."}
  - {front: "One structure for everything", back: "The table is a list, a dictionary, an object and a module."}
  - {front: "Without `local` it's global", back: "Across all files and plugins. The most common source of strange errors."}
:::

Try out at once: `:lua print(1 + 1)`, or shorter `:=1 + 1`. `:=vim.o` also shows tables properly.

## One table: vim

:::slides
title: What's behind the bonnet
nodes:
  v: panel 0,1.8 vim
  o: tool 5,0 vim.o | options
  g: db 5,1.2 vim.g | variables
  f: service 5,2.4 vim.fn | old functions
  a: gateway 5,3.6 vim.api | the core
  k: lock 10,0 vim.keymap | keys
  l: doc 10,1.2 vim.lsp, vim.treesitter
  u: tool 10,2.4 vim.system, vim.uv | outside world
frames:
  - title: "Settings"
    text: "`vim.o.number = true` is `:set number`. `vim.bo` for this buffer, `vim.wo` for this window. `vim.g.mapleader` is a global variable."
    links: ["v -> o", "v -> g"]
    hot: [o, g]
  - title: "Two generations of functions"
    text: "`vim.fn.expand('%')`: hundreds of functions from Vim times. `vim.api.nvim_…`: the core of Neovim."
    links: ["v -> f", "v -> a"]
    hot: [f, a]
  - title: "The modern part"
    text: "Written in Lua, pleasant to use. Look here first."
    links: ["v -> k", "v -> l", "v -> u"]
    hot: [k, l, u]
:::

```lua
vim.o.shiftwidth = 2
print(vim.o.shiftwidth)                          --> 2
print(vim.fn.fnamemodify('/a/b/app.py', ':t'))   --> app.py
vim.api.nvim_buf_set_lines(0, 0, -1, false, { 'one', 'two' })
print(vim.api.nvim_buf_line_count(0))            --> 2
print(vim.fn.getline(1), vim.api.nvim_buf_get_lines(0, 0, 1, false)[1])   --> one one
```

Look at the last line: `getline(1)` and `get_lines(0, 0, 1)` fetch the **same** line. The old functions count from 1, the API from 0. Hardly anything produces so many off-by-one errors.

:::quiz
questions:
  - q: "`local n = 0; if n then print('yes') end`. What comes out?"
    options: ["Nothing", "An error", "0", "yes: in Lua 0 is true"]
    answer: 4
    why: "Write `if n > 0`. The same with an empty text: `if s ~= ''`."
  - q: "`vim.g.colors = {'red'}`, then `vim.g.colors[1] = 'blue'`. What's in it now?"
    options: ["blue", "nil", "red: vim.g gives you a copy. Change the copy and assign it back", "An error"]
    answer: 3
    why: "`local c = vim.g.colors; c[1] = 'blue'; vim.g.colors = c`."
:::

## Helpers for everyday use

```lua
print(vim.split('a,b,c', ','))                              --> { "a", "b", "c" }
print(vim.trim('  hi  ') .. '!')                            --> hi!
print(vim.tbl_deep_extend('force', { a = 1, b = { c = 1, d = 2 } }, { b = { c = 9 } }).b)   --> { c = 9, d = 2 }
print(vim.iter({ 1, 2, 3, 4 }):filter(function(n) return n % 2 == 0 end):totable())          --> { 2, 4 }
```

You meet `vim.tbl_deep_extend` in nearly every plugin: put the user's options on top of the default ones.

:::compare
title: Modules and errors
tabs:
  - label: A module
    text: |
      A file `lua/greet.lua` that returns a table:

      ```lua
      local M = {}
      function M.hello(name) return 'Hello ' .. name end
      return M
      ```
      `require('greet').hello('Asha')`. No path, no ending, a dot for a subfolder.
  - label: Only once
    text: |
      `require` runs the file the **first** time and remembers the result. That's quick, and the reason why changes only take effect after a restart.
  - label: Catching errors
    text: |
      ```lua
      local ok, result = pcall(require, 'perhaps_not_there')
      print(ok)    --> false
      ```
      `pcall` doesn't let the error through, but gives it to you. For optional plugins.
:::

:::sort
prompt: "Where do you look?"
buckets: [vim.o, vim.fn, vim.api, vim.system]
items:
  - {text: "Switch on line numbers", into: vim.o, why: "An option."}
  - {text: "Name of the current file", into: vim.api, why: "`nvim_buf_get_name(0)`. Or `vim.fn.expand('%:p')`."}
  - {text: "Run `git status` and get the output", into: vim.system, why: "Runs next to the editor instead of blocking it."}
  - {text: "Does an environment variable or a file exist?", into: vim.fn, why: "`vim.fn.filereadable(path) == 1`. Careful, it returns 0 or 1, and 0 is true!"}
:::

:::order
prompt: "You find a line of Lua on the internet"
items:
  - "`:h` and the function name: what does it do?"
  - "Which version is it for? (`:version`)"
  - "Try it with `:lua …`"
  - "Good? Into the configuration, with a comment why"
why: "Many instructions are three years old. Something that needed a plugin then is often built in today."
:::

:::note
kind: insight
title: And Vimscript?
text: "It goes on working, all of it, and `vim.cmd([[ … ]])` runs it from Lua. For new things take Lua: quicker, with real functions, and all current documentation uses it. (Neovim runs LuaJIT, so Lua 5.1 with additions. Some things from newer Lua books don't exist here.)"
:::

:::video
youtube_id: CuWfgiwI73Q
title: "Everything You Need To Start Writing Lua"
channel: TJ DeVries
minutes: 28
why: "The language, from the first line to modules, by somebody who develops Neovim."
:::

:::think
prompt: |
  This function's supposed to count the non-empty lines, and always returns too much. Find both errors. `function count() lines = vim.api.nvim_buf_get_lines(0, 1, -1, false); n = 0; for _, l in ipairs(lines) do if #l then n = n + 1 end end; return n end`
answer: |
  1. **`if #l then`**: the length of an empty line is 0, and 0 is **true** in Lua. So every line's counted. Right: `if #l > 0 then`, or `if l ~= '' then`.
  2. **`nvim_buf_get_lines(0, 1, -1, …)`**: the API counts from 0. With `1` the first line's missing. So it's too much because of error 1, and at the same time one too few.

  And two things that don't affect the result today but will tomorrow:

  3. `count`, `lines` and `n` have no `local`. They're visible in the whole editor, and some plugin that also has a global `lines` will be surprised.
  4. Lines containing only spaces: do they count as empty? `l:match('%S')` asks: "is there anything visible in it?" That's probably what's meant.

  ```lua
  local function count()
    local n = 0
    for _, line in ipairs(vim.api.nvim_buf_get_lines(0, 0, -1, false)) do
      if line:match('%S') then n = n + 1 end
    end
    return n
  end
  ```

  Two errors that partly cancel out are the nastiest kind: with a file whose first line's empty, and with no other empty lines, it would've been right by chance. Hence test with at least one example where you know the answer.
:::
