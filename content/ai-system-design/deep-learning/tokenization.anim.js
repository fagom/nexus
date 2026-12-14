anim("Tokenization", (a) => {
  const text = a.text(640, 110, "unbelievable prices!", { size: 46, weight: 700, mono: true });
  const box = (x, s, c, w) => a.box(x, 280, { label: s, color: c, w, h: 80, size: 28 });
  const t = [box(300, "un", "blue", 110), box(450, "believ", "green", 160), box(605, "able", "orange", 120), box(770, "·prices", "violet", 180), box(910, "!", "teal", 70)];
  const ids = [403, 6667, 481, 7563, 0].map((n, i) => a.text([300, 450, 605, 770, 910][i], 380, String(n), { size: 26, mono: true, color: "muted" }));
  const note = a.text(640, 490, "", { size: 28 });
  a.say("A model cannot read letters. Text is first cut into **tokens**.");
  a.show(text);
  a.say("Tokens are often **pieces of words**. Common words stay whole, rare ones are split.");
  a.show(t, { stagger: 0.3 }); a.show(note);
  a.say("Each token is looked up as a **number**, and that number picks a vector the model works with.");
  a.show(ids, { stagger: 0.2 });
  a.say("The pieces are learned from data: **byte pair encoding** keeps merging the most frequent pairs.");
  a.set(note, "l + o → lo,  lo + w → low", { color: "ping" });
  a.say("You pay per token, and the context window is measured in them. In English, about **¾ of a word** each.");
  a.set(note, "1,000 tokens ≈ 750 words", { color: "res" });
  a.say("It explains odd mistakes: counting letters is hard when the model sees **chunks**, not letters.");
  a.pulse(t);
});
