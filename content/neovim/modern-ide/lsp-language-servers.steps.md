## 1
### One editor, many languages

An editor that understands code needs to answer questions like "what does this name refer to?", "where is it defined?", "what are the errors here?", "what can go after this dot?". Answering them well needs a deep model of one language: its type system, its modules, its build configuration. Writing that model for every language inside every editor would multiply the work by the number of editors. The **Language Server Protocol** (LSP) removes the multiplication. A **language server** is a separate program that understands one language (Lua, Python, TypeScript, Go, Rust, C) and answers questions about a project. An editor needs only a **client** that speaks the protocol, and Neovim has one built in. In the diagram, the second box is Neovim's client, the third is the server, and the fourth is the project they both look at.

The conversation is **JSON-RPC**: JSON messages over the server's standard input and output (or a socket), each preceded by a `Content-Length` header. There are three kinds of message. A **request** has an id and expects a response (`textDocument/hover`: "what is at this position?"). A **notification** has no response (`textDocument/didChange`: "the file now has this text"). And the server can send notifications of its own, the most important being `textDocument/publishDiagnostics`: "these are the problems in this file".

The first message is always `initialize`. The client says what it can do, and the server answers with its **capabilities**: whether it supports hover, definition, formatting, completion, rename and so on. Neovim shows them to you as `client.server_capabilities`, and the first lab cell prints `[True, True, True]` for hover, definition and formatting. A feature a server does not announce is simply unavailable, which is why two servers for the same language can feel so different.

#### A real server, no download

The labs cannot download language servers, and installing one would hide how this works. So they run a small real one, `nexus_lab.TODO_LSP_SERVER`, which is a Python script of about a hundred lines. It speaks exactly the protocol described above and implements four things: a warning diagnostic on every `TODO`, hover that reports the word under the cursor and its length, go to definition for names declared with `function x`, `def x` or `x =`, and whole-file formatting that removes trailing whitespace. Neovim starts it the same way it would start `lua-language-server` or `pyright`: a command, a root directory and a buffer. Everything you do with it in the labs works unchanged with a production server.

#### Where servers come from

You install servers like any other program: with your system's package manager, with `npm`, `pip` or `cargo`, or with **mason.nvim**, a plugin that downloads and manages them in Neovim's data directory. Common choices are `lua-language-server`, `pyright` or `basedpyright` (types) with `ruff` (lint and format) for Python, `typescript-language-server`, `gopls` for Go, `rust-analyzer`, and `clangd` for C and C++. The **nvim-lspconfig** plugin is a collection of ready-made configurations: for each server it knows the command, the filetypes and how to find the project root. It is convenient, but it adds nothing you cannot do with the call in the next step, and understanding that call makes its errors readable.

## 2
### vim.lsp.start and LspAttach

Starting a server is one function call:

```lua
vim.lsp.start({
  name = 'todo-ls',                                  -- a label, also used to find an existing client
  cmd = { 'python3', vim.fn.getcwd() .. '/server.py' },   -- the program to run, as a list
  root_dir = vim.fn.getcwd(),                        -- the project root
})
```

`vim.lsp.start` starts the program if needed and attaches the **current buffer** to it. If a client with the same `name` and `root_dir` is already running, it is reused, so opening a second Lua file in the same project does not start a second server. Other fields you will meet are `settings` (configuration sent to the server), `capabilities` (what your client announces, which completion plugins extend), `init_options`, and `on_attach`, a function called when the buffer attaches.

#### From a FileType autocommand

You do not call `vim.lsp.start` by hand. You call it when a file of the right type is opened, which is a `FileType` autocommand, the one you wrote in the autocommands lesson:

```lua
vim.api.nvim_create_autocmd('FileType', {
  pattern = 'lua',
  callback = function()
    vim.lsp.start({ name = 'todo-ls', cmd = { ... }, root_dir = vim.fn.getcwd() })
  end,
})
```

That is the first task. Its check opens a Lua file, waits for the client, waits for the diagnostics, and then opens a *text* buffer and confirms that no Lua server is attached to it. In a real configuration, `root_dir` is not the working directory but the nearest folder that contains a project marker, found with `vim.fs.root(0, { '.git', 'pyproject.toml', 'package.json' })`, so that a file in a subfolder still resolves to the project's root. A server that starts with the wrong root often works but cannot see the project's settings or imports, which is a frequent cause of "it finds nothing".

The server runs asynchronously, so right after `:edit` there may be no client yet. Scripts and tests wait with `vim.wait(timeout, predicate)`, as the labs do; in normal use you just keep working and the first diagnostics appear a moment later. The same applies to anything a server tells you: it can be late, partial or missing while it indexes.

#### LspAttach: buffer-local keys

When a client attaches to a buffer, Neovim fires the `LspAttach` event. The idiomatic use is to create the key mappings there, so they exist only in buffers with a server:

```lua
vim.api.nvim_create_autocmd('LspAttach', {
  callback = function(args)
    local opts = function(desc) return { buffer = args.buf, desc = desc } end
    vim.keymap.set('n', 'K',  vim.lsp.buf.hover,      opts('Hover'))
    vim.keymap.set('n', 'gd', vim.lsp.buf.definition, opts('Go to definition'))
    vim.keymap.set('n', '<leader>f', function() vim.lsp.buf.format({ async = false }) end, opts('Format'))
  end,
})
```

`args.buf` is the buffer and `args.data.client_id` the client, from which `vim.lsp.get_client_by_id` gives you its capabilities, so you can create a mapping only when the server supports the feature. The second task checks three things the mapping must be: it exists after attach, it is **buffer-local** (`maparg(...).buffer == 1`), and it is gone in a buffer without a server. The check also presses `gd` and expects the cursor to jump from the call on line 5 to the declaration on line 1.

Neovim 0.10, which the labs use, does not create any of these mappings for you (the check on `K` shows it is unmapped), though it does define `]d`, `[d` and `Ctrl-W d` for diagnostics. Newer releases add default LSP mappings and a built-in way to declare servers (`vim.lsp.config`, `vim.lsp.enable`); read `:help lsp` for the version you run, and expect the same concepts under shorter names.

## 3
### Diagnostics, requests and limits

#### Diagnostics

Diagnostics do not belong to LSP alone. Neovim has its own **diagnostic framework**, `vim.diagnostic`, which any source can feed: a language server, a linter plugin, your own code. The server's `publishDiagnostics` lands there, grouped by *namespace*, one per source. In the lab, after the file opens, `vim.diagnostic.get(0)` has one entry, and printing its fields gives `[4, 16, 'TODO found', 'todo-ls', 2]`: line 4 and column 16 (both **zero-based**, like the API), the message, the source, and severity 2, which is `vim.diagnostic.severity.WARN` (`ERROR` is 1, `INFO` 3, `HINT` 4).

You control how they appear with `vim.diagnostic.config({ virtual_text = ..., signs = ..., underline = ..., severity_sort = true, float = { border = 'rounded' } })`. `]d` and `[d` jump between them, `Ctrl-W d` (or `vim.diagnostic.open_float()`) shows the full text at the cursor, and `vim.diagnostic.setqflist()` and `setloclist()` put them in the lists from the Power Editing module, which turns "show me every error in the project" into a `:cnext` loop.

#### Requests

Each `vim.lsp.buf.*` function sends one request for the cursor position and handles the answer:

```text
hover()            documentation and type of the symbol, in a floating window
definition()       jump to where it is defined (the lab: from line 5 to line 1)
references()       every use, into the quickfix list
implementation()   implementations of an interface or abstract method
rename(new)        rename across the project, as a set of edits
code_action()      quick fixes and refactorings the server offers here
signature_help()   the parameters of the call you are typing
format()           ask the server to format, and apply the edits it returns
document_symbol()  an outline of the file
```

They are **asynchronous**: the call returns at once and the result arrives later, which is why `vim.lsp.buf.format` takes `async = false` when you need the text formatted before something else happens, and why the lab waits with `vim.wait` until the cursor has moved after `definition()`. For scripts there is `vim.lsp.buf_request_sync`, which blocks until the answer or a timeout; the hover cell uses it and prints `greet (5 chars)`. Blocking calls freeze the editor if the server is slow, so use a short timeout.

#### Format on save

The harder task combines two things you know: a `BufWritePre` autocommand in a group with `clear = true`, and a synchronous format. The detail that makes it correct is to format **only buffers that have a client able to do it** and to do it *synchronously*. An asynchronous format would let the write finish first, and the file on disk would still contain the unformatted text. The check writes a Lua file with trailing spaces and reads it back clean, then writes a text file that no server handles and confirms it is untouched.

#### Limits and failures

LSP is powerful and fragile in specific ways. A server may not be **installed** (the command fails to start; Neovim reports it, and `vim.lsp.get_log_path()` points to the log file where you can see the detail, after `vim.lsp.set_log_level('debug')`). It may start with the **wrong root**. It may take seconds to **index** a large project, during which results are missing or partial. Two servers for the same language (a type checker and a linter) can both offer hover or formatting, so decide which one handles what. A server can **crash**, and Neovim may restart it or not. Settings the server expects (virtual environments, compiler flags, a `tsconfig.json`) live in the project and not in the editor, so a project with no configuration gives poor results. And everything a server tells you is only as good as its analysis: a diagnostic is a hint to check, not a proof.

Start diagnosing with `:checkhealth vim.lsp`, which lists active clients and their state. When a plugin such as nvim-lspconfig is installed, `:LspInfo` shows the same at a glance.
