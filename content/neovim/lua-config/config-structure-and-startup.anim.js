anim("Configuration structure and startup", (a) => {
  const order = a.cells(190, 120, ["init.lua", "plugin/", "start packages", "after/"], { color: "blue", w: 230, h: 60, gap: 14, size: 21 });
  const note = a.text(640, 230, "", { size: 24, mono: true });
  const req = a.box(250, 340, { label: "require('x')", sub: "first call runs the file", color: "violet", w: 240, h: 76 });
  const cache = a.box(640, 340, { label: "package.loaded", sub: "cached result", color: "teal", w: 230, h: 76 });
  const again = a.box(1030, 340, { label: "require('x')", sub: "returns the cache", color: "green", w: 240, h: 76 });
  const bars = a.cells(250, 500, ["fast", "medium", "slow"], { color: "slate", w: 120, h: 44, gap: 10, size: 20 });
  a.say("Where a file lives decides **when** it runs: `init.lua`, then `plugin/`, then `start` packages, then `after/`.");
  a.show(order); a.show(note); a.set(note, "init,plugin,package,after", { color: "res" });
  a.pulse(order[0]); a.pulse(order[1]); a.pulse(order[2]); a.pulse(order[3]);
  a.say("`require` runs a module once and keeps the result, so a second call is free until the cache is cleared.");
  a.show([req, cache, again, a.link(req, cache), a.link(cache, again)]);
  a.send(req, cache, { color: "data", label: "store" }); a.send(cache, again, { color: "res", label: "reuse" });
  a.say("`pcall(require, name)` turns a failing module into a value, so the rest of the file still runs.");
  a.set(note, "local ok, err = pcall(require, 'broken')", { color: "ping" }); a.paint(cache, "orange");
  a.say("To speed things up, measure first: time each `require` with `vim.uv.hrtime()` and look at the slowest.");
  a.show(bars); a.set(note, "nvim --startuptime out.txt", { color: "res" });
  a.paint(bars[2], "orange"); a.pulse(bars[2]); a.paint(bars[0], "green");
});
