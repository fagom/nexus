anim("Backtracking: all subsets", (a) => {
  const Y = [100, 220, 340, 470];
  const nodes = [];
  const links = [];
  const build = (level, x, span, set, parent) => {
    const node = a.box(x, Y[level], { label: set || "{ }", color: level === 3 ? "teal" : "slate", w: level === 3 ? 120 : 130, h: 62 });
    nodes.push(node);
    const link = parent ? a.link(parent, node, { arrow: false }) : null;
    if (link) links.push(link);
    const kids = level < 3 ? [build(level + 1, x - span, span / 2, set + String(level + 1), node), build(level + 1, x + span, span / 2, set, node)] : [];
    return { node, link, kids };
  };
  const root = build(0, 640, 290, "", null);
  const found = a.text(640, 545, "", { size: 28, mono: true, weight: 700 });
  a.say("List every subset of {1, 2, 3}. For each number there are two choices: **take it or leave it**.");
  a.show(root.node); a.show(found);
  const out = [];
  const visit = (t, depth) => {
    t.kids.forEach((k, i) => {
      a.show([k.link, k.node], { dur: 0.25 });
      if (depth === 2) { out.push(k.node.label.textContent.replace("{ }", "∅")); a.set(found, out.join("  ")); a.paint(k.node, "green", { dur: 0.2 }); }
      visit(k, depth + 1);
      if (depth === 0 && i === 0) a.say("The branch is finished. **Undo** the choice of 1, and explore without it.");
    });
  };
  a.say("Go down one branch to the end, record the result, then **step back** and try the other.");
  visit(root, 0);
  a.say("Three yes-or-no choices give 2³ = **8 subsets**. With n items it is 2ⁿ, so n must be small.");
  a.say("The template is always: choose, explore, **un-choose**. Pruning cuts branches that cannot succeed.");
});
