## The problem LSP solves

Understanding a language (types, references, errors) used to be built into each editor for each language. The Language Server Protocol splits it: a **server** per language, a **client** in each editor, and a standard conversation between them. Neovim has the client built in.

## Starting a server

`vim.lsp.start({ name = 'x', cmd = { 'server-binary' }, root_dir = ... })` starts the program and attaches the current buffer. You usually call it from a `FileType` autocommand so that it runs for each buffer of that language, and Neovim reuses the running server for buffers in the same project.

## Using it

Diagnostics arrive from the server and are shown by `vim.diagnostic`. Requests such as `vim.lsp.buf.hover()` ask the server a question about the cursor position. Define keymaps in an `LspAttach` autocommand so they are local to buffers that have a server.
