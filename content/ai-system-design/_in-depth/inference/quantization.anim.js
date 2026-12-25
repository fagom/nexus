anim("Quantization", (a) => {
  const h = ["16-bit", "8-bit", "4-bit"];
  const names = h.map((s, i) => a.text(200, 150 + i * 130, s, { size: 34, weight: 700, mono: true }));
  const bars = [1, 0.5, 0.25].map((v, i) => a.bar(330, 150 + i * 130, 640, { value: 0, h: 56, color: ["req", "data", "ping"][i] }));
  const gb = ["140 GB", "70 GB", "35 GB"].map((s, i) => a.text(1100, 150 + i * 130, s, { size: 34, mono: true }));
  const ex = a.text(640, 520, "", { size: 30, mono: true });
  a.say("A model's weights are billions of numbers. A **70-billion** model at 16 bits needs about 140 GB.");
  a.show([names[0], bars[0]]); a.grow(bars[0], 1); a.show(gb[0]);
  a.say("That is more than one GPU holds. **Quantization** stores each number with fewer bits.");
  a.show(ex); a.set(ex, "0.7231 → 0.72");
  a.say("At **8 bits** the model is half the size and usually behaves almost the same.");
  a.show([names[1], bars[1]]); a.grow(bars[1], 0.5); a.show(gb[1]);
  a.say("At **4 bits** it fits on a single large GPU, with some loss of quality.");
  a.show([names[2], bars[2]]); a.grow(bars[2], 0.25); a.show(gb[2]);
  a.say("Smaller also means **faster**, because generation is limited by how fast memory can be read.");
  a.set(ex, "fewer bytes to move per token", { color: "res" });
  a.say("The damage is uneven, often hitting reasoning and rare languages first. **Measure on your own tasks.**");
  a.set(ex, "test before you ship", { color: "ping" });
});
