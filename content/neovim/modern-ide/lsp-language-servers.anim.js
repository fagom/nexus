anim("LSP: language servers", (a) => {
  const you = a.box(110, 130, { label: "Neovim", sub: "LSP client", color: "blue", w: 190, h: 84, shape: "client" });
  const srv = a.box(520, 130, { label: "Language server", sub: "one per language", color: "violet", w: 240, h: 84, shape: "server" });
  const proj = a.box(930, 130, { label: "Your project", sub: "files and settings", color: "green", w: 220, h: 84, shape: "doc" });
  const note = a.text(640, 300, "", { size: 24, mono: true });
  const diag = a.cells(250, 420, ["TODO found", "line 5", "warning"], { color: "orange", w: 220, h: 50, gap: 12, size: 20 });
  const maps = a.cells(250, 520, ["K", "gd", "<leader>f"], { color: "teal", w: 150, h: 50, gap: 12, size: 22 });
  a.say("The editor is a **client**. A separate **server** per language understands the project and speaks JSON-RPC.");
  a.show(you); a.show(srv); a.show(proj); a.show(note); a.show([a.link(you, srv), a.link(srv, proj)]);
  a.send(you, srv, { color: "data", label: "initialize" }); a.send(srv, you, { color: "res", label: "capabilities" });
  a.say("`vim.lsp.start` runs the command and attaches the buffer. Edits are sent as `didChange` notifications.");
  a.set(note, "vim.lsp.start({ name, cmd, root_dir })", { color: "res" }); a.send(you, srv, { color: "data", label: "didChange" });
  a.say("The server **pushes** diagnostics. Neovim stores them in `vim.diagnostic`, and `]d` jumps between them.");
  a.send(srv, you, { color: "ping", label: "publishDiagnostics" }); a.show(diag); a.pulse(diag);
  a.say("Requests ask about the cursor position: hover, definition, references, rename, format. The answer arrives later.");
  a.set(note, "vim.lsp.buf.definition()", { color: "res" }); a.send(you, srv, { color: "data", label: "request" }); a.send(srv, you, { color: "res", label: "location" });
  a.say("`LspAttach` is where buffer-local keymaps belong, so they exist only where a server is attached.");
  a.show(maps); a.pulse(maps); a.set(note, "LspAttach -> keymap.set(..., { buffer = args.buf })", { color: "ping" });
});
