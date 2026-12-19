## How extmarks are stored

Extmarks are kept in a balanced tree per buffer, indexed by position, so lookups, insertion and the adjustments after an edit are efficient even with tens of thousands of marks. When text is inserted or deleted the editor adjusts every mark after the change in one pass; this is why extmarks are the preferred way to remember positions, and why they are cheap enough for diagnostics on every line of a large file. The adjustment rules are defined by gravity: a mark at the exact insertion point either stays before the new text (`right_gravity = false`) or moves after it (`true`). A range's end has its own setting. For a highlight you typically want the start to stay left and the end to stay right-gravity-false so that text typed at the edges is not absorbed, and the defaults (`right_gravity = true`, `end_right_gravity = false`) do this.

Marks are not part of the undo history in the sense of being text, but undo does restore the text and then the marks follow it. A mark whose text was deleted can be removed (when `invalidate` or `undo_restore` options say so) or collapsed to a point. A plugin that needs a mark to survive deletions sets the relevant options and checks that the mark still exists when it reads it.

## Rendering

Decoration is applied when a window is drawn. For each visible line the editor consults the marks and the active decoration providers, merges highlights by priority, and draws virtual text, signs and lines in their places. Because this is part of the redraw, extmark-based decoration is smooth and does not disturb the cursor or the text. The cost is proportional to the visible lines and the marks on them, not to the file size, which is why a file with thousands of diagnostics is fine and a plugin that recomputes everything on each keystroke is not.

Highlight groups are resolved at draw time by name, so a mark that refers to `Search` is recoloured immediately when the colour scheme changes. Groups you define yourself are cleared by `:highlight clear` and by most colour schemes, which is why plugins re-create them in a `ColorScheme` autocommand or link them to standard groups with `default = true`.

## Decisions and trade-offs

**Extmarks, signs, matches or text properties.** Use extmarks: they are buffer-based, move with the text, support virtual text and signs, and are namespace-scoped. The older `matchadd` is window-local, does not move with the text, and has no virtual text; the sign API is superseded by `sign_text`. Use `matchadd` only for something that is genuinely tied to a window, such as a temporary highlight of the current search.

**Permanent marks or ephemeral ones.** Permanent marks are simple and survive across redraws, but you must keep them correct. Ephemeral marks, drawn from a decoration provider, are rebuilt on each redraw for the visible lines only, which is far cheaper for something like per-bracket colours on a large file, at the cost of a more complex implementation and the rule that provider callbacks must be fast and must not change the buffer.

**Virtual text or real text.** Virtual text is non-destructive and cannot be selected, searched or copied. That is a feature for hints and annotations and a problem if the user needs to act on it. If the information should be copyable, show it in a float or a split.

**Highlight by group or by colour.** Groups adapt to the scheme; fixed colours can clash or become unreadable in a light theme. Link to semantic groups (`DiagnosticWarn`, `Comment`, `Search`) unless the colour carries its own meaning.

**Draw on every change or on idle.** Drawing at once feels instant but costs a lot on big files; drawing after a short delay feels slightly late but is cheap. A short debounce (tens of milliseconds) is a common balance, with a longer one for expensive computations.

## How it fails

Frequent failures are **forgetting to clear**, so decoration accumulates; **clearing a namespace that is not yours**; **drawing at a position that is out of range** (`strict = true` is the default and raises; `strict = false` clamps); **one-based positions** passed to a zero-based API; **marks that vanish** when the text they cover is replaced wholesale, which a re-draw on `on_lines` fixes; **flicker** from clearing and redrawing in separate steps across event-loop turns; **colours that disappear** after a colour scheme change; **performance collapse** from recomputing a whole large buffer on each keystroke; and **virtual text that overlaps** or pushes content off-screen on narrow windows, since it takes real screen cells. For float-based pickers, **leaving the origin window id stale** (it may be closed by the time of the action), **an unfocused float** that does not receive keys, and **mappings that leak** because they were not buffer-local, are the usual bugs.

## In production

In real plugins the extmark code is a small module with three functions: `clear(buf)`, `set(buf, row, ...)` and `redraw(buf)`, a namespace held in a local, and a debounced trigger. Users see it as quick, smooth decoration. In review, the questions to ask are: is the namespace unique, is clearing scoped to it, does redraw run only when needed, and does it handle buffers being closed (stale ids) and windows being resized. When you debug someone's decoration, `:lua =vim.api.nvim_buf_get_extmarks(0, -1, 0, -1, { details = true })` lists every extmark from every plugin in the buffer, which is often the quickest way to find who drew something, and `:Inspect` shows which highlight groups apply at the cursor.

## Interview angles

A good interview question is "how would you show the number of references above each function?" or "how would you highlight all TODOs?". The answer has the structure of this lesson: a namespace, a function that clears and redraws, extmarks with `virt_lines` or `hl_group`, a trigger on `TextChanged` or `LspAttach` with a debounce, and care to limit work to what is visible. Follow-ups probe correctness: what happens when lines are inserted above (the marks move, so you do not recompute positions), what happens when the buffer is closed (stale ids), and why you used extmarks and not `matchadd`. A candidate who also mentions highlight links and `ColorScheme` is thinking about users, not only code.
