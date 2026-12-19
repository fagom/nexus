## 1
### A function from context to candidates

Three features make an editor feel like an IDE while you type: **completion** offers what could come next, **formatting** makes the text consistent, and **linting** points out problems. A plugin can do each of them, and plugins are what most people install, but each one is a small idea built from parts you already have. Building them yourself once makes every plugin's options and failures readable. The diagram's three middle boxes are the three ideas, in that order.

#### The built-in completion popup

You used `Ctrl-n` and `Ctrl-x` in Insert mode in an earlier lesson. They are one mechanism with several **sources**. The menu itself is controlled by the `completeopt` option, a list of flags:

```lua
vim.opt.completeopt = { 'menu', 'menuone', 'noselect' }
```

`menu` shows a popup, `menuone` shows it even for a single match, `noselect` does not pre-select the first item (so Enter does not insert something you did not choose), and `noinsert` does not insert text until you confirm. The lab sets them and prints `menu,menuone,noselect`. A source that produces candidates is attached to one of the `Ctrl-x` keys: `completefunc` to `Ctrl-x Ctrl-u` (user completion), `omnifunc` to `Ctrl-x Ctrl-o` (language completion, which a language server fills in when it attaches and offers completion), `dictionary` and `thesaurus` to others.

#### The two-call protocol

A `completefunc` is a function Neovim calls **twice**, with different arguments. The first call, `findstart = 1`, asks "where does the word you are completing begin?", and you return a column (zero-based). The second, `findstart = 0` with `base` set to the text from that column to the cursor, asks "what are the candidates?", and you return a list of strings or of tables (`{ word, abbr, menu, info, kind }`). The lab's function looks at the text before the cursor, returns the length of the line minus the length of the word characters at its end, and then filters a fixed list by prefix:

```lua
function _G.words(findstart, base)
  if findstart == 1 then
    local before = vim.api.nvim_get_current_line():sub(1, vim.fn.col('.') - 1)
    return #before - #before:match('%w*$')
  end
  local out = {}
  for _, w in ipairs({ 'foo', 'foobar', 'baz' }) do
    if vim.startswith(w, base) then out[#out + 1] = w end
  end
  return out
end
vim.bo.completefunc = 'v:lua.words'
```

Typing `foob` and pressing `Ctrl-x Ctrl-u` gives `foobar`, as the lab shows. `v:lua.words` is how you give an option a Lua function: the string means "call the global Lua function named `words`", so it must be a **global** (or reachable through `v:lua.require'mod'.fn`). The harder task is this exact function with a different word list, and its check calls it both directly (`mycomplete(1, '')` must return 2 for the cursor after `x fo`) and through the keys.

There is also `vim.fn.complete(column, list)`, which you call from an Insert-mode mapping to show a menu of your own list at once, without the two-call protocol. It is the simplest way to build a custom picker for the text you are typing.

#### Completion plugins

Plugins such as **nvim-cmp** and **blink.cmp** are better at one thing: they run *automatically* as you type, call many sources at once (the language server, words in the buffer, file paths, snippets), merge and rank the results, and show documentation next to the popup. Their sources are functions like the one above. The plugin tells the language server what it supports by extending the client's `capabilities`, so a completion setup has two halves: the plugin on the client side and the server's own answer. Choose by features and by how actively each is maintained; both are normal.

#### Snippets

A **snippet** is a template with places to jump between, such as `for ${1:item} in ${2:items}:` where `$1` and `$2` are tab stops and the text after the colon is a default. Neovim 0.10 can expand the LSP snippet syntax itself: `vim.snippet.expand('for ${1:item} in ${2:items}:')` inserts the text and enters a mode where `vim.snippet.jump(1)` moves to the next stop (you bind it to a key such as Tab). The lab expands one and prints `for item in items:`. Servers send completions as snippets, and snippet plugins supply libraries of templates, but the engine underneath is the same.

## 2
### Text in, text out

A **formatter** is a pure function from text to text: given the file, it prints the same file in a standard layout. That simplicity is what makes a safe integration easy to write, and the lab builds one.

#### Run it as a process

An external formatter (`stylua`, `black`, `prettier`, `gofmt`, `clang-format`; the lab uses `sed`) is a program that reads the text on its standard input and writes the result to its standard output. Neovim's `vim.system` runs a program and can wait for it:

```lua
local res = vim.system({ 'sed', 's/[[:space:]]*$//' }, { stdin = text, text = true }):wait()
-- res.code is the exit status, res.stdout the formatted text, res.stderr the errors
```

`stdin` supplies the input, `text = true` makes the output a string instead of bytes, and `:wait()` blocks until it finishes; `:wait(1000)` gives up after a second, which is the sensible form for anything that runs on every save. Passing a list instead of a string means no shell is involved, so no quoting and no injection risk.

#### Replace the buffer only when it is safe

The task asks for a `format_buffer(cmd)` function with a careful contract, and each rule has a reason:

- **If the exit code is not 0, do nothing and return `false`.** Formatters exit non-zero when they cannot parse the file. Their output is then an error message, and writing it into your buffer would destroy your code. The check runs a command that prints `oops` and exits with 3 and confirms the buffer is unchanged.
- **If the output equals the current text, do nothing.** Setting lines marks the buffer as modified, disturbs marks and extmarks, and adds an undo entry for no reason. Return `false` so the caller knows nothing changed; the check calls it twice and expects `true` and then `false`.
- **Keep the cursor where it was.** Replacing all lines moves the cursor, so save the window view with `vim.fn.winsaveview()` before and restore it with `winrestview()` after.
- **Compare lines, not strings, and handle the final newline.** The buffer is a list of lines; the formatter's output ends with a newline, which produces an empty last item when you split, so drop it.

```lua
function _G.format_buffer(cmd)
  local lines = vim.api.nvim_buf_get_lines(0, 0, -1, false)
  local res = vim.system(cmd, { stdin = table.concat(lines, '\n') .. '\n', text = true }):wait()
  if res.code ~= 0 then return false end
  local out = vim.split(res.stdout, '\n', { plain = true })
  if out[#out] == '' then table.remove(out) end
  if vim.deep_equal(out, lines) then return false end
  local view = vim.fn.winsaveview()
  vim.api.nvim_buf_set_lines(0, 0, -1, false, out)
  vim.fn.winrestview(view)
  return true
end
```

This is, in essence, what the **conform.nvim** plugin does for dozens of formatters, with more care: it applies minimal changes through a diff so that marks and folds survive, handles timeouts, lets you chain formatters, and can fall back to the language server.

#### Other ways to format

`gq` formats text using the options `formatprg` (an external program, run like the above) or `formatexpr` (a function; the language server sets one when it attaches), and falls back to the built-in text formatter that wraps lines at `textwidth`. `=` re-indents with `equalprg` or `indentexpr`. And `vim.lsp.buf.format` asks the server, as in the previous lesson. Pick one formatter per language and use the **same** one in your editor, in a pre-commit hook and in CI, with the configuration file in the repository. Two formatters that disagree make every save rewrite the other's work.

## 3
### Output lines become diagnostics

A **linter** analyses code without changing it and reports problems. It is a program that prints something like:

```text
src/app.py:12:5: E501 line too long
src/app.py:30:1: W291 trailing whitespace
```

The shape `file:line:col: message` is so common that the editor has a name for it, the **errorformat**, and the whole idea of integrating a linter is to turn those lines into data the editor can show.

#### Into diagnostics

The task's `lint(cmd)` runs the command, matches each output line with a Lua pattern, and builds a list of diagnostics:

```lua
{ lnum = line - 1, col = col - 1, message = msg, severity = vim.diagnostic.severity.WARN }
```

Note the subtraction: the tool counts lines and columns from 1, and `vim.diagnostic` from 0, which is the zero-based convention of the API once more. Then:

```lua
local ns = vim.api.nvim_create_namespace('mylint')
vim.diagnostic.set(ns, 0, list)
```

A **namespace** is what makes this safe to run repeatedly. Each source owns a namespace, and setting a new list for it replaces the old one, so running the linter again after you fixed things clears the fixed items. The check does this: a second run with no output must leave zero diagnostics. Lines that do not match the pattern (the `noise` line in the check) are simply ignored. Diagnostics from a linter then look and behave exactly like those from a language server: virtual text, signs, `]d`, the floating window and `vim.diagnostic.setqflist()`. That is the design of **nvim-lint**, a plugin that runs a linter (you call it from an autocommand such as `BufWritePost`) and sets diagnostics this way.

#### Into the quickfix list

The older route goes through `errorformat`, a compact description of the line shape: `%f` is a file name, `%l` a line number, `%c` a column and `%m` the message. With `vim.fn.setqflist({}, ' ', { lines = ..., efm = '%f:%l:%c: %m' })` Neovim parses each line and fills the quickfix list, which the lab prints as `[[2, 1, 'style problem'], [3, 3, 'worse']]`; the numbers are the one-based lines and columns of the original text. The same format drives `:make`: set `makeprg` to a command and `errorformat` to its output shape, run `:make`, and every error is in the quickfix list for `:cnext`. The quickfix route works for anything that prints errors, including compilers and test runners, and needs no plugin at all.

#### Where each tool runs

Lint **on save** or on a short timer, not on every keystroke, unless the linter is fast and reads from standard input. Run it **asynchronously** (`vim.system` with a callback instead of `:wait()`) so that a slow tool does not freeze the editor, and be careful that the callback arrives off the main loop, so wrap anything that touches the buffer in `vim.schedule`. Decide who owns which message: if both a language server and a linter report the same problem, you see it twice, so turn one off.

#### Putting it together

A complete setup is these three pieces behind your keys: completion from the language server (and from words, paths and snippets through a plugin if you want automatic popups), formatting by one tool on save, and diagnostics from the server plus the linters the project uses. The same tools should run in CI, so that the editor shows exactly what the pipeline will say. In the lab you write a completion function, run a formatter with the four safety rules, and turn linter output into diagnostics, all against a real editor, and the checks try the failure cases (a formatter that fails, a second run that must clear, a function called both directly and through keys) as well as the happy path.
