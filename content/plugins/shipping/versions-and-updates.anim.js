anim("Versions, tags and updates", (a) => {
  const ver = a.box(130, 250, { label: "plugin.json version", sub: "0.1.0 pins the plugin", color: "blue", w: 300, h: 110, size: 22 });
  const chk = a.box(560, 250, { label: "claude plugin tag", sub: "versions agree, tree clean", color: "violet", w: 300, h: 110, size: 22 });
  const tag = a.box(1000, 130, { label: "demo-tools--v0.1.0", sub: "named commit", color: "green", w: 300, h: 90, size: 22 });
  const upd = a.box(1000, 370, { label: "claude plugin update", sub: "users choose when", color: "orange", w: 300, h: 100, size: 22 });
  const bump = a.text(560, 470, "", { size: 24, mono: true, weight: 700 });
  a.say("The version is a pin. Change content without changing it and installed users get nothing.");
  a.show(ver); a.pulse(ver);
  a.say("The tag command checks that versions agree and the tree is clean, then names the commit.");
  a.show(chk); a.show(a.link(ver, chk, { arrow: true })); a.show(tag); a.show(a.link(chk, tag, { arrow: true })); a.pulse(chk);
  a.say("Pick the bump from what users notice: removals are major, new capability is minor, fixes are patch.");
  a.show(bump); a.set(bump, "removed skill => major", { color: "ping" });
  a.say("Third-party marketplaces do not auto-update, so users update on purpose.");
  a.show(upd); a.show(a.link(tag, upd, { arrow: true }));
});
