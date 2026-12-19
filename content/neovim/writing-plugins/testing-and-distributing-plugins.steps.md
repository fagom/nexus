## 1
### Run Lua headless

A plugin without tests breaks silently when Neovim changes, when another plugin is installed, or when you refactor. The good news is that Neovim is unusually easy to test, because it can run with no screen:

```text
nvim --headless -u NONE -l test.lua
```

`--headless` means no UI, `-u NONE` means no configuration and no plugins (so the test sees a clean editor), and `-l script.lua` runs a Lua script, then exits. The script has the whole editor available: `vim.api`, `vim.fn`, `vim.cmd`, buffers, windows, everything the previous lessons used. It is the real Neovim, not a mock.

The exit status is how a test run says pass or fail, and the lab's first cell shows the rules: `os.exit(3)` exits with 3, and an uncaught `error('boom')` exits with 1. One detail trips people up: in `-l` mode **`print` writes to stderr**, not stdout. The lab prints `(3, 'to stdout\n', 'print goes to stderr')`: the `io.stdout:write` text arrived on stdout and the `print` text on stderr. A test runner that wants its report on stdout, to capture or pipe, must use `io.stdout:write`. (This is why the task asks for it.)

#### The smallest test runner

You do not need a framework to begin. The runner in the lab and in the first task is about twenty lines:

```lua
local M = { tests = {} }
function M.test(name, fn) M.tests[#M.tests + 1] = { name = name, fn = fn } end
function M.run()
  local failed = 0
  for _, t in ipairs(M.tests) do
    local ok, err = pcall(t.fn)                       -- a failing test must not stop the run
    if ok then io.stdout:write('ok   ' .. t.name .. '\n')
    else failed = failed + 1; io.stdout:write('FAIL ' .. t.name .. ': ' .. tostring(err) .. '\n') end
  end
  return failed
end
return M
```

A test is a function that raises an error when something is wrong, so `assert` is the whole assertion library. `pcall` isolates each test so that one failure does not hide the others. The script ends with `os.exit(t.run())`: zero failures exits 0, and any failure exits non-zero, which is what a CI system watches. The lab runs a test that passes and one that fails, and prints `1` for the exit code with `ok   adds` and `FAIL breaks: ...nope` on stdout.

To make `require('minitest')` and your plugin's modules findable, put their directories on the runtimepath for the run: `nvim --headless -u NONE --cmd "set rtp^=." -l tests/run.lua`, with the plugin root as the current directory. The check for the task does exactly that, in a temporary directory.

#### Real frameworks

Frameworks such as plenary.nvim's busted-style runner and mini.test add test discovery, `describe`/`it` blocks, hooks, nicer reports, and in the case of mini.test, helpers for starting a **child Neovim process** and driving it (as these labs do from Python). They are worth adopting once the suite grows, and every one of them still runs on top of `nvim --headless`.

## 2
### Debounce and lazy require

Plugins feel slow for two reasons: they do too much when Neovim starts, and they do too much too often while the user types. Each has a standard tool.

#### Debounce: run once after the burst

Events such as `TextChanged`, `CursorMoved`, `on_lines` and `WinScrolled` fire again and again. A handler that recomputes something expensive each time makes typing lag. A **debounced** function waits until calls stop for a while and then runs once, with the arguments of the last call:

```lua
local function debounce(fn, ms)
  local timer = vim.uv.new_timer()
  return function(...)
    local args = { ... }
    timer:stop()
    timer:start(ms, 0, vim.schedule_wrap(function() fn(unpack(args)) end))
  end
end
```

Each call stops the pending timer and starts a new one, so only the last call in a burst gets to run, `ms` after it. `vim.uv` is the libuv binding (the same event loop Neovim uses), and the timer's callback runs **outside** the main loop where most `vim.api` calls are forbidden (they raise "E5560: ... must not be called in a lua loop callback"). `vim.schedule_wrap` defers the callback to the main loop, where everything is allowed. Forgetting it is one of the most common timer bugs. The lab shows the safe pattern: a timer that, after 30 ms, sets the current line, with `vim.wait` pumping the loop until it fires.

The check for the task calls the debounced function three times in a row and expects **one** call with the last argument, then calls it again later and expects a second call: `[3]` then `[3, 4]`. A throttle, a related tool, runs at most once per interval instead of waiting for quiet; use debounce for "after the user stops typing" and throttle for "while the user scrolls".

Always `timer:close()` timers you no longer need (the lab does), and do not leak one timer per call: create the timer once per debounced function, as above.

#### Lazy require: pay when used

`require('heavy')` runs the module's top level. If the module does real work or requires a dozen others, doing it at startup costs every user. A **lazy require** returns a stand-in that loads the module on first use:

```lua
local function lazy_require(name)
  return setmetatable({}, { __index = function(_, key) return require(name)[key] end })
end
local heavy = lazy_require('heavy')   -- nothing loaded yet
heavy.add(2, 3)                       -- loads here, once (require caches)
```

The harder task's check proves each property: a global counter shows the module was loaded **zero** times when the proxy was created, and **once** after two calls. The cost is one function call and a table lookup on each access, which is negligible next to loading a module. The same idea applies to commands (`require` inside the callback) and autocommands (`require` inside the handler). You can measure the effect with `nvim --startuptime out.txt`, and in Lua with `vim.uv.hrtime()` around a `require`.

## 3
### Versions, docs, health and CI

A plugin other people install needs a few things beyond working code.

#### Versioning

Use **semantic versioning** tags (`v1.2.0`). A patch (`1.2.1`) fixes a bug, a minor (`1.3.0`) adds something without breaking users, and a major (`2.0.0`) changes behaviour in a way that may break configurations. Plugin managers can pin to a tag or a version range, so tags are the contract with users who do not want surprises. Keep a **changelog** with the user-facing changes, and mark breaking changes loudly. Deprecate before you remove: keep the old option working for a release, warn with `vim.notify_once` or `vim.deprecate`, then remove it in the next major.

#### Declare and gate versions

State the Neovim versions you support. Gate new APIs: `vim.fn.has('nvim-0.10') == 1`, or `vim.version.ge(vim.version(), {0, 10, 0})`, and fall back where you can (the lab prints `[0, 10, True, True, False]`: major 0, minor 10, at least 0.10, `has('nvim-0.10')` true, `has('nvim-0.11')` false). Using a new function on an old editor produces "attempt to call a nil value" errors that look like your bug to the user, so check and give a clear message instead.

#### Docs and health

Ship `doc/<name>.txt` with a quick start, every option with its default, every command, and every `<Plug>` mapping, plus a `health.lua` that checks the Neovim version and any external tools. A README with a minimal install snippet and a screenshot or recording is what most people read first.

#### Continuous integration

Run your test script on every push with a **matrix** of Neovim versions: the oldest you claim to support, the latest stable, and `nightly` (to catch upcoming breakage). In a workflow file the steps are: check out, install that Neovim version (a setup action or a downloaded release), and run `nvim --headless -u NONE --cmd "set rtp^=." -l tests/run.lua`. A non-zero exit fails the job. Add a linter (`stylua --check`, `luacheck` or `selene`) and, if you document types, a type checker such as lua-language-server in check mode. Cache nothing you do not need; the test run should take seconds.

#### Performance checklist

Before release: confirm that `plugin/` is tiny, that `require` happens in callbacks, that heavy work is debounced, that nothing runs per keystroke without need, that timers and autocommands are cleaned up, and that startup with and without the plugin differs by under a millisecond or two (`nvim --startuptime`). Measure rather than guess: the third module's `load_timed` task already gave you the tool.

#### Distribution

Put the plugin in a public git repository with a clear licence, a README, tags and a changelog. Users install it by adding `'you/hello.nvim'` to their plugin manager's spec, with `opts = {...}` or `config = function() ... end`. If you want more reach, list it in community directories and write the repository description and topics so that it can be found. Respond to issues with `:checkhealth` output and a minimal reproduction using `nvim -u minimal_init.lua`; a reproduction config in the repository is one of the kindest things a maintainer can do.

#### What the tasks check

The runner task checks stdout lines and exit codes for pass and fail runs, and that a failing test does not stop later ones. The debounce task checks that bursts collapse to one call with the last arguments. The lazy-require task checks that nothing loads until a field is read and that the module loads once. Together with the previous lessons, you can now write, test, speed up and ship a Neovim plugin, which is the end of this track.
