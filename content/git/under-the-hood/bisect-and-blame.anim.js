anim("Bisect and blame", (a) => {
  const row = [];
  for (let i = 0; i < 8; i++) row.push(a.box(110 + i * 150, 180, { label: String(i + 1), color: i < 5 ? "green" : "rose", w: 100, h: 62, size: 24 }));
  const tool = a.box(640, 380, { label: "git bisect", sub: "test the middle", color: "violet", w: 260, h: 90 });
  const note = a.text(640, 520, "", { size: 26, mono: true, weight: 700 });
  a.say("Something worked at commit 1 and is broken at commit 8. Eight commits, one bug.");
  a.show(row); a.show(note);
  a.say("`git bisect` tests the **middle** commit. Commit 4: good. The bug is in 5 to 8.");
  a.show(tool); a.pulse(row[3]); a.dim(row.slice(0, 4)); a.set(note, "range: 5 – 8", { color: "res" });
  a.say("Test commit 6: bad. The range halves again, to 5 and 6.");
  a.pulse(row[5]); a.dim(row.slice(6)); a.set(note, "range: 5 – 6", { color: "res" });
  a.say("Commit 5 is good, so **commit 6 is the first bad commit**. Three tests, not eight.");
  a.pulse(row[4]); a.paint(row[5], "rose"); a.pulse(row[5]); a.set(note, "first bad: commit 6", { color: "err" });
  a.say("`git bisect run <command>` does it all for you: exit 0 is good, 1 to 127 bad, 125 skip.");
  a.set(note, "bisect run ./check.sh", { color: "ping" });
  a.say("Then `git blame` says who last touched a line, and `git log -S` when a string first appeared.");
  a.set(note, "blame · log -L · log -S", { color: "res" });
});
