### What this is about
Testing, speeding up and releasing a plugin. You run Lua with `nvim --headless -u NONE -l`, read exit codes, build a tiny test runner, write a debounce with a libuv timer and a lazy `require`, and learn what a release needs. The labs run the real `nvim -l`.

### What you need to know
- `nvim --headless -u NONE -l script.lua` runs a script and exits with `os.exit(n)`; an uncaught error exits 1. In `-l` mode `print` goes to stderr, so use `io.stdout:write` for a report.
- Timer callbacks run outside the main loop: wrap them with `vim.schedule_wrap` before touching the API. `vim.wait(ms, cond)` pumps the loop in scripts.
- Lazy `require` via a metatable `__index` defers loading; tag releases with semantic versions and test on stable and nightly.

### What you'll do
Run the cells to see exit codes, a runner reporting a failure, a timer firing and version checks. Then write the runner, a debounce and a lazy require.

## Task 1
Write `runner_source()` returning `lua/minitest.lua` with `test(name, fn)` and `run()`. `run` runs each test under `pcall`, writes `ok   <name>` or `FAIL <name>: <error>` to stdout (one line each) and returns the number of failures.

## Task 2
Write `lua_code()` returning Lua that returns `debounce(fn, ms)`: the new function schedules `fn` once, `ms` after the last call, with the last call's arguments, using a `vim.uv` timer and `vim.schedule_wrap`.

## Task 3
Write `lua_code()` returning Lua that returns `lazy_require(name)`: a proxy that does not load the module when created and loads it once on first field access.
