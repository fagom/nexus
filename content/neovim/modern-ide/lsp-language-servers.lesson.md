---
title: The expert on the phone
level: intermediate
minutes: 12
summary: "The editor doesn't understand Python. But it knows somebody who does, and that person's sitting next door on the phone. \"Where's this defined?\" \"Line 40 in cart.py.\" This phone line has a standard, and that's why the same expert works for every editor. Setting it up takes three lines these days."
outcomes:
  - Explain what a language server is
  - Set one up with vim.lsp.config and vim.lsp.enable
  - Use the built-in keys
  - Work out why nothing's happening
key_points:
  - A server is its own program. Neovim's the client.
  - "Install the server, describe it, switch it on. Since 0.11 without a plugin."
  - "grn renames, grr references, gra actions, K documentation."
  - The root directory decides what the server knows.
  - ":checkhealth vim.lsp is always the first answer."
references:
  - {kind: docs, title: "LSP client", url: "https://neovim.io/doc/user/lsp/", source: Neovim, minutes: 30, why: "The section \"Quickstart\" and the list of default keys."}
  - {kind: code, title: "nvim-lspconfig", url: "https://github.com/neovim/nvim-lspconfig", source: Neovim, minutes: 10, why: "Ready-made settings for hundreds of servers. Read the note on the old way at the top."}
  - {kind: docs, title: "Language Server Protocol", url: "https://microsoft.github.io/language-server-protocol/", source: Microsoft, minutes: 15, why: "The standard itself. Interesting for understanding what's possible at all."}
interview:
  - q: What problem does the LSP solve?
    level: intermediate
    a: "Without a standard, every editor would need its own support for every language, so M times N. With the protocol, each language writes one server and each editor one client, M plus N. That's why a small editor can have the same code intelligence as a large one."
  - q: The language server doesn't start. How do you proceed?
    level: intermediate
    a: "checkhealth vim.lsp first, it shows whether the configuration's switched on and whether it's connected to this buffer. Then the three usual causes: the program isn't in the PATH, the file type isn't in the list, or no root marker was found. If it's running and still says strange things, the log, and most of the time it's the wrong virtual environment."
---
You're a translator, and a medical text arrives. You don't know medicine. But next door there's a doctor. You ring: "What does this word mean? Where else does it occur?" You translate, the doctor knows.

That's how your editor does it. It's good at text and knows **no** programming language. For that there's a second program next to it: the **language server**. They talk to each other in a fixed form, the *Language Server Protocol*.

:::slides
title: A conversation
nodes:
  n: panel 0,1.4 Neovim | client
  s: service 10,1.4 pyright | server
frames:
  - title: "Neovim introduces itself"
    text: "\"I've opened this project. This is what I can do.\" The server reads the project."
    links: ["n ~> s: initialize"]
    hot: [n]
  - title: "You type"
    text: "After every change, Neovim sends it. Without saving."
    links: ["n ~> s: didChange"]
    hot: [s]
  - title: "The server gets in touch by itself"
    text: "\"Line 12: this can be None.\" Those are **diagnostics**."
    links: ["s ~> n: diagnostics"]
    hot: [n]
  - title: "You ask"
    text: "`Ctrl-]`: where's that defined? The answer's a file and a position."
    links: ["n ~> s: definition?", "s ~> n: cart.py, line 40"]
    hot: [n, s]
:::

One server per **language**, not per editor. Pyright works in VS Code, Neovim, Helix, Emacs. Before, every editor had to teach itself each language.

## Setting it up

```lua
-- Neovim 0.11+
vim.lsp.config('pyright', {
  cmd = { 'pyright-langserver', '--stdio' },
  filetypes = { 'python' },
  root_markers = { 'pyproject.toml', '.git' },
})
vim.lsp.enable('pyright')
```

Three questions, three lines: **how** do I start it, **for which** files, **where** does the project begin?

You needn't write the first part yourself. The plugin **nvim-lspconfig** contains it for hundreds of servers. Then only this remains:

```lua
-- Neovim 0.11+, with nvim-lspconfig installed
vim.lsp.enable({ 'pyright', 'gopls', 'ts_ls', 'lua_ls' })
```

You install the server itself like any other program (`npm i -g pyright`, `go install …`, your package manager), or in the editor with the plugin mason.nvim.

:::note
kind: warning
title: Be careful with old instructions
text: "`require('lspconfig').pyright.setup({})` is the way from before 0.11 and is being removed. The plugin's still useful, but as a collection of settings. If a tutorial begins with this line, look at the date."
:::

:::quiz
questions:
  - q: "Pyright's running but underlines every `import requests`. In the terminal the program runs. What's the reason?"
    options: ["The server's looking in the wrong Python environment and doesn't find the package", "Pyright's broken", "requests is out of date", "Neovim's too old"]
    answer: 1
    why: "The most common Python question. Start Neovim with the environment activated, or enter it in `pyproject.toml` under `[tool.pyright]` (`venvPath`, `venv`)."
  - q: "You open a single file in `/tmp`. The server knows hardly anything. Why?"
    options: ["/tmp is forbidden", "Too small", "No root marker, so no project. It only sees this one file", "No colours"]
    answer: 3
    why: "The root directory determines what the server reads in."
:::

## What you can do with it

These keys are **already there** (0.11 and later), as soon as a server's connected:

:::cards
title: The ones you'll need daily
items:
  - {front: "`Ctrl-]`", back: "To the definition. `Ctrl-o` back."}
  - {front: "`K`", back: "Show documentation. Twice: into the window."}
  - {front: "`grr`", back: "All references, in the quickfix list."}
  - {front: "`grn`", back: "Rename, in the entire project. By meaning, not by text."}
  - {front: "`gra`", back: "Actions: add the import, correct the mistake, extract a function."}
  - {front: "`]d` and `[d`", back: "To the next, previous problem. `Ctrl-w d` shows it in full."}
  - {front: "`gO`", back: "Table of contents of the file."}
  - {front: "`gri`, `grt`", back: "Implementations, type definition."}
:::

By default, the text of the problems isn't shown at the end of the line. Switch it on if you like: `vim.diagnostic.config({ virtual_text = true })`.

If you want your own keys or something special per server, do it when it connects:

```lua
vim.api.nvim_create_autocmd('LspAttach', {
  group = vim.api.nvim_create_augroup('my_lsp', { clear = true }),
  callback = function(ev)
    local client = vim.lsp.get_client_by_id(ev.data.client_id)
    vim.keymap.set('n', 'gd', vim.lsp.buf.definition, { buffer = ev.buf, desc = 'Definition' })
    if client and client.server_capabilities.inlayHintProvider then
      vim.lsp.inlay_hint.enable(true, { bufnr = ev.buf })
    end
  end,
})
```

:::sort
prompt: "Where does the answer come from?"
buckets: [Language server, Neovim itself]
items:
  - {text: "\"This argument's of the wrong type\"", into: Language server, why: "Understands the code."}
  - {text: "That the message is red and underlined", into: Neovim itself, why: "`vim.diagnostic` displays what comes, from whomever."}
  - {text: "Where the list of references appears", into: Neovim itself, why: "Quickfix, or your picker."}
  - {text: "Which places have to be changed when renaming", into: Language server, why: "Neovim carries out the list."}
:::

:::order
prompt: "Nothing's happening. What do you do?"
items:
  - "`:checkhealth vim.lsp`: switched on? connected to this buffer?"
  - "Is the program in the PATH? `:!which pyright-langserver`"
  - "Does the file type fit? `:set filetype?`"
  - "Is the root right?"
  - "`:lsp restart`, and if it's still odd, the log"
why: "After changing a branch or installing packages, a restart of the server is often the whole solution."
:::

## More than one expert

:::compare
title: Several servers at once?
tabs:
  - label: Quite normal
    text: |
      In Python, for example, pyright (or ty, basedpyright) for types and **ruff** for style and formatting. Both are connected, their messages appear together.
  - label: When they contradict each other
    text: |
      Both want to format? Determine who may: `vim.lsp.buf.format({ filter = function(c) return c.name == 'ruff' end })`.
  - label: Agents
    text: |
      Coding agents use the same servers: to find definitions instead of searching for text, and to see errors after a change. What helps you helps them.
:::

:::video
youtube_id: IZnhl121yo0
title: "How To Configure LSP Natively (neovim v0.11+)"
channel: Adib Hanna
minutes: 9
why: "The new way without the old framework, from an empty configuration."
:::

:::think
prompt: |
  A colleague says: "The language server eats 4 GB in our monorepo and takes three minutes before it answers. I've switched it off and work with grep." What would you try before you agree with them?
answer: |
  They've got a point: an expert who thinks for three minutes isn't one you ring. But "off" is the last step.

  1. **What's it reading?** Usually the root directory's too far up. In the monorepo `.git` is right at the top, so the server reads in all 80 projects. Put the nearest marker first: `root_markers = { { 'pyproject.toml', 'package.json' }, '.git' }`. Then it only knows the service that you're working on. This alone often solves it.
  2. **What shouldn't it read?** `node_modules`, generated code, `dist`. Exclude them in the settings of the server (`pyrightconfig.json`, `tsconfig.json`: `exclude`).
  3. **Only open files:** many servers check the entire project by default or by setting. `diagnosticMode = 'openFilesOnly'`.
  4. **A quicker server?** A lot's happening there. For Python and TypeScript there are new ones written in Rust and Go which are many times faster. Look again every half a year.
  5. **Several copies?** With several windows of Neovim in the same project, each starts its own.

  And if none of that helps, a mixture: tree-sitter for structure, ripgrep for searching, and the type check in the pipeline or on the command line. That's a perfectly good way to work. grep is astonishingly good if names are unique.

  You lose renaming by meaning and "who calls this?". In a codebase in which everything's called `process` and `handle`, that's painful. In one with good names, less so. Which is a nice argument for good names.
:::
