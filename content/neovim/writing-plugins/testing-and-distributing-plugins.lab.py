# %% [lab] 45 | Test it, speed it up, ship it
# %%
import nexus_lab, subprocess, tempfile, os

def run_nvim(script, cwd=None, rtp=None):
    """Run a Lua script with the real `nvim -l` and return (exit code, stdout, stderr)."""
    d = tempfile.mkdtemp()
    path = os.path.join(d, "t.lua")
    open(path, "w").write(script)
    cmd = ["nvim", "--headless", "-u", "NONE"] + (["--cmd", f"set rtp^={rtp}"] if rtp else []) + ["-l", path]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=30, cwd=cwd or d)
    return r.returncode, r.stdout, r.stderr

print(run_nvim("io.stdout:write('to stdout\\n'); print('print goes to stderr'); os.exit(3)"))
print(run_nvim("error('boom')")[0], "<- an uncaught error exits with 1")
# %%
# The smallest useful test runner, in plain Lua.
RUNNER = """
local M = { tests = {} }
function M.test(name, fn) M.tests[#M.tests + 1] = { name = name, fn = fn } end
function M.run()
  local failed = 0
  for _, t in ipairs(M.tests) do
    local ok, err = pcall(t.fn)
    if ok then io.stdout:write('ok   ' .. t.name .. '\\n')
    else failed = failed + 1; io.stdout:write('FAIL ' .. t.name .. ': ' .. tostring(err) .. '\\n') end
  end
  return failed
end
return M
"""
d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "lua")); open(os.path.join(d, "lua", "minitest.lua"), "w").write(RUNNER)
code, out, err = run_nvim("""
local t = require('minitest')
t.test('adds', function() assert(1 + 1 == 2) end)
t.test('breaks', function() error('nope') end)
os.exit(t.run())
""", rtp=d)
print(code); print(out)
# %%
# Timers: callbacks run outside the main loop, so schedule anything that touches the editor.
e = nexus_lab.nvim("x\n")
print(e.lua("""
local fired = 0
local timer = vim.uv.new_timer()
timer:start(30, 0, vim.schedule_wrap(function() fired = fired + 1; vim.api.nvim_set_current_line('set from a timer') end))
vim.wait(500, function() return fired > 0 end)
timer:close()
return { fired, vim.api.nvim_get_current_line() }
"""))
# %%
# Version gating: run on the Neovim you have, use the new API only where it exists.
print(e.lua("return { vim.version().major, vim.version().minor, vim.version.cmp(vim.version(), { 0, 10, 0 }) >= 0, vim.fn.has('nvim-0.10') == 1, vim.fn.has('nvim-0.11') == 1 }"))
# %% [task] A test runner
# Write `runner_source()` returning the text of `lua/minitest.lua`. It returns a table with `test(name, fn)` that registers a test, and `run()` that runs every test in order inside `pcall`, writes `ok   <name>` or `FAIL <name>: <error>` for each to **stdout** (use `io.stdout:write`, one line each),
# and returns the number of failures. A script will call `os.exit(t.run())`.
# %% [starter]
def runner_source():
    return ""
# %% [hint]
# Keep a list of `{ name, fn }`. In `run`, `local ok, err = pcall(t.fn)`; count the failures and return the count. Remember the newline after each line, and that `print` goes to stderr in `-l` mode.
# %% [solution]
def runner_source():
    return """
local M = { tests = {} }

function M.test(name, fn)
  M.tests[#M.tests + 1] = { name = name, fn = fn }
end

function M.run()
  local failed = 0
  for _, t in ipairs(M.tests) do
    local ok, err = pcall(t.fn)
    if ok then
      io.stdout:write('ok   ' .. t.name .. '\\n')
    else
      failed = failed + 1
      io.stdout:write('FAIL ' .. t.name .. ': ' .. tostring(err) .. '\\n')
    end
  end
  return failed
end

return M
"""
# %% [check]
import nexus_lab, subprocess, tempfile, os
d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "lua")); open(os.path.join(d, "lua", "minitest.lua"), "w").write(runner_source())
def go(script):
    p = os.path.join(d, "t.lua"); open(p, "w").write(script)
    return subprocess.run(["nvim", "--headless", "-u", "NONE", "--cmd", f"set rtp^={d}", "-l", p], capture_output=True, text=True, timeout=30, cwd=d)
r = go("local t = require('minitest')\nt.test('adds', function() assert(1 + 1 == 2) end)\nt.test('upper', function() assert(vim.fn.toupper('a') == 'A') end)\nos.exit(t.run())\n")
assert r.returncode == 0, f"all tests pass, so the exit code is 0: {r.returncode} {r.stderr}"
assert r.stdout.splitlines() == ["ok   adds", "ok   upper"], f"Got {r.stdout!r}"
r = go("local t = require('minitest')\nt.test('adds', function() assert(1 + 1 == 2) end)\nt.test('breaks', function() error('nope') end)\nt.test('after', function() end)\nos.exit(t.run())\n")
assert r.returncode == 1, f"one failure should exit with 1, got {r.returncode}"
lines = r.stdout.splitlines()
assert lines[0] == "ok   adds" and lines[1].startswith("FAIL breaks:") and "nope" in lines[1] and lines[2] == "ok   after", f"Got {lines}"
# %% [task] Debounce
# Write `lua_code()` returning Lua that **returns** a function `debounce(fn, ms)`. It returns a new function; calling that function (any number of times) schedules `fn` to run once, `ms` milliseconds after the **last** call, with the arguments of the last call.
# Use a `vim.uv` timer and `vim.schedule_wrap`.
# %% [starter]
def lua_code():
    return ""
# %% [hint]
# Make one timer per debounced function: `local timer = vim.uv.new_timer()`. Each call does `timer:stop()` and then `timer:start(ms, 0, vim.schedule_wrap(function() fn(unpack(args)) end))` with the `args` of that call.
# %% [solution]
def lua_code():
    return """
return function(fn, ms)
  local timer = vim.uv.new_timer()
  return function(...)
    local args = { ... }
    timer:stop()
    timer:start(ms, 0, vim.schedule_wrap(function() fn(unpack(args)) end))
  end
end
"""
# %% [check]
import nexus_lab
t = nexus_lab.nvim("x\n")
got = t.lua("""
local debounce = assert(loadstring(...))()
local calls = {}
local f = debounce(function(x) calls[#calls + 1] = x end, 40)
f(1); f(2); f(3)
vim.wait(400, function() return #calls > 0 end)
vim.wait(100)
local after_burst = vim.deepcopy(calls)
f(4)
vim.wait(400, function() return #calls > 1 end)
return { after_burst, calls }
""", lua_code())
assert got == [[3], [3, 4]], f"Expected one call with the last argument per burst, got {got}"
