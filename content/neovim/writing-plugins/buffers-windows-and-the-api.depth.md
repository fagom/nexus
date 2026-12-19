## How the API is organised

The API is defined once, in C, as a list of functions with typed parameters and return values, and the same definitions are exposed to Lua, to RPC clients and to Vimscript. That is why every function is named `nvim_<object>_<action>` and why they behave the same wherever you call them: `nvim_buf_set_lines` is the same operation from a Lua plugin, from a Python script driving a headless editor, and from a remote UI. The API has a version (`api_level`), functions are marked deprecated before removal, and new functions are added without changing old ones, which is why a plugin written against it keeps working across releases better than one that relies on `:normal` and options with changing defaults. `:help api-contract` states the promises, and `vim.fn.api_info()` lists every function with its `since` and `deprecated_since` fields, which is the quickest way to find whether something exists in the Neovim you target.

Buffers and windows are **handles** (small integers). A handle names the object, not its content, and it is only valid while the object exists. Window ids are unique for the lifetime of the session, buffer numbers are reused only after a wipe, and both can be invalid by the time a deferred callback runs. Calls with an invalid handle raise a Lua error, which is why defensive plugins check with `*_is_valid` or wrap fragile calls in `pcall`.

## Edits, undo and events

Every API edit goes through the same machinery as typed edits. It fires `TextChanged`-family autocommands when the editor next processes input, calls `on_lines` and `on_bytes` callbacks immediately, adjusts marks and extmarks, and enters the undo history, though several changes made within one call from the user's input are grouped as one undo step, and a plugin that wants finer control uses `:undojoin` or sets `undolevels` around its edits. Edits to a buffer that is not displayed work without loading a window. Edits to a buffer that is `nomodifiable` fail, and edits in a buffer with `readonly` or no file name still work, since those restrict writing, not changing.

`nvim_buf_set_lines` replaces a range as a unit and is cheap for a handful of lines. For large edits, or edits that should keep the cursor, extmarks and folds in place, it is better to change only what differs, using `vim.diff` to find the changed hunks and then applying them back to front. This is what formatter integrations do, and it is the reason a well-written format-on-save does not reset your view.

## Decisions and trade-offs

**API calls or Ex commands.** Use the API for anything that has a function: it is precise and independent of user settings. Use `vim.cmd` for things that exist only as commands (`:write`, `:wincmd`, `:edit`), and prefer the table form (`vim.cmd.edit(path)`) which escapes arguments. Use `:normal!` (with the bang, so mappings are ignored) only when you really need the behaviour of a key.

**Scratch buffer or real file.** A scratch buffer is correct for output the user will not save: lists, previews, results. A real buffer with a name is right when the content should be saved or opened again. Setting `buftype` appropriately (`nofile`, `acwrite` for content that you save yourself, `prompt` for an input line, `help`) makes Neovim treat it correctly: no swap file, no "unsaved changes" prompt, sensible `:q` behaviour.

**Floating window or split.** Floats suit transient things (a picker, a hover, a confirmation) and do not disturb the layout, but they can obscure text and are awkward for long-lived content. A split suits something you work in (a terminal, an outline, a results list). Many plugins offer both.

**Callback on every change or on settled changes.** `on_lines` is exact but runs on each keystroke; autocommands such as `TextChanged` and `CursorHold` fire after pauses, and a debounced timer gives control of the delay. The right choice depends on whether being one keystroke late is acceptable.

**Position units.** The API uses byte columns, and some LSP and display code uses UTF-16 units or screen cells. Convert explicitly (`vim.str_utfindex`, `vim.str_byteindex`, `vim.fn.strdisplaywidth`) when positions cross a boundary between those systems.

## How it fails

Off-by-one errors from mixing one-based and zero-based positions are the first and most common failure. Next are **stale handles** (the buffer or window is gone), **textlock errors** from editing inside a callback that Neovim forbids it in, **forgetting `modifiable`**, **leaked scratch buffers** that never get wiped, **floats that go off-screen** because the size or position was computed without the editor's dimensions, **callbacks that are never detached** and keep running on closed buffers, and **column confusion** with multi-byte text, where a byte offset in the middle of a character produces an error or garbled text. Edits from the end of a line to the start avoid shifting positions, and applying a list of hunks from the last to the first for the same reason is a rule of thumb that prevents a whole class of bugs. If a plugin "works in my tests but not for users", suspect options and mappings of the user's that your code depended on, which the API usually does not.

## In production

Plugin authors keep a small set of helpers: one to open a scratch float of a given size with a title and close keys, one to safely replace a range, one to defer work with a validity check, and a convention for converting positions. Reviewing other people's plugins is easier once you know this vocabulary: you can see where it reads, where it writes, where it shows, and which callbacks stay alive. For debugging, `:lua =vim.api.nvim_buf_get_lines(0, 0, -1, false)` and `:lua =vim.api.nvim_win_get_config(0)` show the state, and `vim.print(vim.api.nvim_buf_get_option(...))`-style probes find option surprises. Testing by driving a headless editor, as these labs do, is the most reliable way to check an API-heavy plugin, because the test and the plugin use the same interface.

## Interview angles

Candidates are asked to describe how they would build a small feature: "a popup that lists items and lets you jump to one", "a command that wraps the word under the cursor", "something that reacts when a buffer changes". The answer to each is a short composition of the pieces in this lesson, with the right conventions called out: scratch buffer and float, a buffer-local mapping, zero-based edits made back to front, validity checks, and a debounced callback. Interviewers listen for whether you know why `:normal` is the wrong tool in a plugin, how you avoid disturbing the user's state, and what you would do about performance (do little in `on_lines`, defer the rest). Mentioning `vim.fn.api_info()` and the API's stability promise shows you also care about compatibility.
