## How Lua and the editor are connected

Lua in Neovim runs inside the editor's process, on the main thread, in one shared interpreter state. When you call `vim.api.nvim_buf_get_lines`, Lua calls straight into C, with no message passing. The same functions are exposed over RPC to other programs (the Python client in the labs uses that route), so the API is designed as a stable, versioned contract: new functions are added, and old ones are deprecated before they go away. `vim.fn` calls into the Vimscript evaluator, converting the arguments and the result on each call, so it is slightly slower than the API and is best avoided in tight loops. Neovim also bundles LuaJIT's `bit` library and a few extensions, but the language you write is Lua 5.1, which has no integer division operator (`//`) or bitwise operators (use the `bit` library); code copied from a Lua 5.4 tutorial may not run.

Two restrictions come from the fact that the editor is single-threaded. First, code run from a libuv callback (a timer, a job's output) is in a **fast event** context where most API calls are not allowed; `vim.in_fast_event()` tells you, and `vim.schedule(fn)` defers the work to the main loop. Second, some API calls are blocked while the editor is in a state that must not change (for example while a text lock is held in an autocommand), and they raise an error. Both are the reason plugin code is full of `vim.schedule`.

## Type conversion

Values cross the boundary in both directions. Lua tables with consecutive integer keys become Vimscript lists, other tables become dictionaries, `nil` in a list is a problem, and an empty table is a list unless made with `vim.empty_dict()`. Vimscript booleans are numbers, `v:null` is `vim.NIL`, and functions become references. Because reading `vim.g`, `vim.b` and `vim.w` converts a fresh copy each time, mutation does not write back, and a big table in a global variable costs a conversion on every access. For state, a plain Lua table in a module is faster and has none of the surprises; keep `vim.g` for values that Vimscript or the user must see.

## Decisions and trade-offs

**vim.o or vim.opt.** `vim.o` is simpler and faster to read for single values. `vim.opt` is the right tool for lists and flags, and for building a value from pieces. Mixing them in one file is normal. If you want to read a value, `vim.o.x` and `vim.opt.x:get()` differ in type (string against table).

**vim.api or vim.fn.** Prefer the API where an equivalent exists: its argument order is consistent, it does not convert through Vimscript, and it is what the documentation recommends for new code. Use `vim.fn` for functions that have no API form (`expand`, `fnamemodify`, `getpos`, `system`, `input`), and for anything you find easier to read in Vimscript.

**Lua patterns, vim.regex or the Vim regex through vim.fn.** Lua patterns are quick and good for simple splitting, but they have no alternation and different escapes. `vim.regex` compiles a Vim regular expression to match against text, and `vim.fn.match`/`matchstr` use them on strings. Choose by whether the pattern must behave like the editor's own search.

**A global function or a module.** Everything in a `lua/` file belongs in a module returned as a table. Globals (`_G.name`) are visible everywhere, are not cached or namespaced, and are the cause of most mysteries ("who defined this?"). The labs define two on purpose, because the checks need to call them; real configurations rarely should.

## How it fails

The most common failures are **off-by-one errors** from mixing the one-based Lua and `vim.fn` world with the zero-based API; **truthiness mistakes** with `0` from Vimscript; **copies** of `vim.g` tables; **globals created by accident** because `local` was left off, which can overwrite another script's variable; **an error halting `init.lua`**, so the rest of the file never runs; **confusion between `vim.o` and `vim.bo`** when a setting seems to apply only to the first file you open (it was set buffer-locally, and a new buffer starts from the global value); and **calling the API from a fast-event callback**, which errors with a message about the context. A quieter one is **string patterns taken for regular expressions**: `'a|b'` does not mean alternation in a Lua pattern. When something is wrong, `:lua vim.print(...)` on the intermediate values and `:messages` for the error text find the cause faster than staring at the code.

## In production

Real-world Lua in Neovim is mostly small: options and keymaps in a configuration, a few helper functions, and calls into plugins. It becomes serious when you write plugins (the last module), but the same habits hold. Keep modules small and return a table. Guard calls to optional dependencies with `pcall`. Use `vim.notify` rather than `print` for messages the user should see, because UI plugins can capture it. Read errors from `:messages` and use `:lua =` to inspect state while exploring. For a team, share a repository of the configuration and keep machine-specific values (paths, tokens) out of it with `vim.env` or a local file that is not committed. When you learn a plugin, open its `lua/` directory: the setup function and options table usually fit on a screen, and reading them teaches you more than the README.

## Interview angles

Questions at this level are usually short: "How do you set an option in Lua?", "What is the difference between `vim.o`, `vim.bo` and `vim.opt`?", "How do you call a Vimscript function?". The strong answers name the scope of each (global, buffer, window), mention that tables from `vim.g` are copies, and say how you would discover the answer in the editor (`:help`, `:lua =`). A deeper follow-up is why Neovim chose Lua: it is small, embeddable and fast with LuaJIT, it lets plugins and core share one well-understood language, and it keeps Vimscript compatibility for existing plugins. Being able to name the one-based/zero-based boundary and the fast-event restriction shows that you have written real code against the API rather than copied snippets.
