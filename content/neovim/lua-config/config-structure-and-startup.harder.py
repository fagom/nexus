# %% [task] Harder: time your requires
# Write `init_lua()` that defines a global function `load_timed(names)`. It requires each module in `names` and **returns** a list of `{ name = ..., ms = ... }`, one per module, with the **slowest first**.
# Measure with `vim.uv.hrtime()` (nanoseconds).
# %% [starter]
def init_lua():
    return ""
# %% [hint]
# Take `t0 = vim.uv.hrtime()` before each `require`, then `(vim.uv.hrtime() - t0) / 1e6` for milliseconds. Sort the result with `table.sort(list, function(a, b) return a.ms > b.ms end)`.
# %% [solution]
def init_lua():
    return """
function _G.load_timed(names)
  local out = {}
  for _, name in ipairs(names) do
    local t0 = vim.uv.hrtime()
    require(name)
    out[#out + 1] = { name = name, ms = (vim.uv.hrtime() - t0) / 1e6 }
  end
  table.sort(out, function(a, b) return a.ms > b.ms end)
  return out
end
"""
# %% [check]
import nexus_lab
cfg = {"init.lua": init_lua(), "lua/fast.lua": "return {}\n", "lua/slow.lua": "vim.uv.sleep(80)\nreturn {}\n", "lua/medium.lua": "vim.uv.sleep(30)\nreturn {}\n"}
t = nexus_lab.Nvim("x\n", config=cfg)
res = t.lua("return load_timed(...)", ["fast", "slow", "medium"])
assert [r["name"] for r in res] == ["slow", "medium", "fast"], f"Got {[r['name'] for r in res]}"
assert res[0]["ms"] >= 60, f"slow should take about 80 ms, got {res[0]['ms']}"
