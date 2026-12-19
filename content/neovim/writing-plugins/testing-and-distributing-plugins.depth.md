## What `-l` mode does

`nvim -l script.lua` starts the editor without a UI, runs the script as a Lua chunk with `...` set to the extra arguments (also available as the global `arg`), and exits when it finishes. It is the intended way to run Lua scripts with the editor's API, and it behaves like a scripting host: `os.exit(n)` sets the status, an uncaught error prints a traceback to stderr and exits with 1, and `print` writes to stderr because stdout is reserved for data that other programs may consume. Because it loads the user's configuration unless told not to, tests pass `-u NONE` (no config, no plugins) or `-u minimal_init.lua` (a controlled configuration), and usually `--noplugin` when they want to load only the code under test. A test run is therefore reproducible and starts in a few tens of milliseconds.

Two other process-level tools matter. `nvim --headless +"lua ..." +qa` is the older way to run a command and quit, useful in shell scripts. And for tests that need real UI behaviour (the cursor after a key sequence, a floating window layout) a **child Neovim** can be started with `--embed` and driven over RPC from the test, which is what these labs do from Python and what mini.test does from Lua. This makes tests as realistic as manual use, with the cost of being slower than pure function tests.

## Timers, scheduling and the event loop

`vim.uv` exposes libuv. Timer, process, filesystem and network callbacks run in the **fast event context**, where most API functions are disallowed because they could re-enter the editor at an unsafe moment. `vim.schedule(fn)` queues `fn` to run on the main loop soon, and `vim.schedule_wrap(fn)` returns a function that does so. In tests, `vim.wait(timeout, condition, interval)` runs the event loop until the condition holds or the time runs out, which is how a script waits for a scheduled callback without sleeping blindly. A timer that is never closed keeps a handle alive; call `timer:stop()` and `timer:close()` when finished, and guard against calling them twice.

Debouncing has a design choice hidden in it: trailing edge (run after the quiet period; what the task builds), leading edge (run on the first call, ignore the rest for a while), or both. Trailing is right for "recompute after typing"; leading suits "respond instantly, then throttle".

## Decisions and trade-offs

**Own runner or a framework.** A twenty-line runner has no dependencies, and the test file is runnable anywhere Neovim is. A framework gives structure and tooling for a larger suite, at the cost of a dependency in CI and a style to learn. Many authors start with their own and move once they need discovery, hooks or child-process helpers.

**Unit tests or child-process tests.** Pure functions (option merging, parsing, formatting) are tested directly and quickly. Behaviour that depends on the editor (mappings, windows, autocommands) is tested by driving a real editor. A healthy suite is mostly the first kind with a few of the second kind covering the integration points.

**Support window.** Supporting many Neovim versions widens your audience and forces compatibility code and a bigger CI matrix. Supporting only the latest stable keeps the code small but excludes users on distribution packages. State the policy and keep it.

**Debounce delay.** Short delays (20 to 50 ms) feel instant and still collapse bursts; long ones (300 ms and more) suit expensive work like linting or network calls. Make it an option.

**Lazy loading by the plugin or by the manager.** Plugins that already do nothing at load time gain little from manager lazy-loading, which adds configuration and edge cases. Plugin-level laziness (`require` in callbacks) works with any manager and is the first thing to do.

## How it fails

Test suites fail by **depending on the author's configuration** (a test passes locally and fails in CI because a setting was missing), by **leaking state** between tests (a global, an option, a buffer left open), by **timing assumptions** (a fixed `sleep` instead of `vim.wait` on a condition), by **printing to stderr and capturing stdout** (the `print` surprise), by **exit codes that are not propagated** (a script that catches errors but exits 0), and by **only testing the happy path**. Debounce bugs include **calling API functions inside a timer callback without scheduling**, **creating a new timer per call** so each call runs, **closing a timer twice**, and **dropping the last call's arguments**. Lazy proxies fail when code **iterates the proxy** (`pairs` on an empty table shows nothing; load the module first) or compares it with the module. Release failures include **breaking changes in a minor version**, **removing options without a deprecation period**, and **a changelog that omits what users must do**.

## In production

Maintained plugins have a `tests/` folder, a `Makefile` or script with a `make test` target running the headless command, a CI matrix on stable and nightly, a linter and formatter configuration, and a release process: update the changelog, tag, and let users pull the tag. They also include a minimal reproduction config. For performance they profile with `nvim --startuptime` and the `:profile` command, keep the startup path trivial, and treat any work in a frequent event as a budget item. Telemetry is not collected, errors are surfaced with `vim.notify` and a clear message, and failures in optional features are caught with `pcall` so that one broken integration does not break the editor.

## Interview angles

Interviewers use this topic to see whether you ship software, not only write it. Expect "how do you test a Neovim plugin?" (headless `-l`, exit codes, `assert`, child processes for UI behaviour, CI matrix), "why is `print` missing from the output?" (stderr in `-l` mode), "how do you stop a handler from running on every keystroke?" (debounce with a `vim.uv` timer and `vim.schedule_wrap`, and why scheduling is required), "how do you keep startup fast?" (nothing in `plugin/`, lazy `require`, measure with `--startuptime`), and "how do you release safely?" (semantic versions, changelog, deprecation, supported-version gating). Naming a concrete failure you have seen, such as a timer callback calling an API function, shows real experience.
