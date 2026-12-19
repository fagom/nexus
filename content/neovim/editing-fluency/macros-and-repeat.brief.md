### What this is about
Recording a sequence of keys once and replaying it, and running Normal-mode keys over a range of lines. You use real macros and `:normal` in a headless Neovim.

### What you need to know
- `qa` starts recording into register `a`, `q` stops, `@a` plays, `@@` repeats, and `3@a` plays three times. One `u` undoes a whole playback.
- A macro should start from a known position (`0`, `^`) and end where the next run begins (`j`). If any command fails, the playback stops.
- `:%normal A;` runs `A;` on every line; `:2,4normal I// ` on lines 2 to 4.
- A macro can call itself with `@a` inside the recording. Empty the register first with `qaq`.

### What you'll do
Run the cells to record, inspect register `a`, replay with `@a`, `@@` and a count, and apply keys to a range. Then do the tasks: quote every line with a macro, prefix a range with `:normal`, and write a self-calling macro.

## Task 1
Write `keys()` for the lines `apple`, `banana`, `cherry` (cursor on line 1). Turn each into `"apple",`, wrapped in double quotes with a comma. Record the macro on line 1 and replay it for the rest. At most 24 keys.

## Task 2
Write `keys()` returning an Ex command that adds `// ` at the start of **lines 2 to 4** of a five-line buffer, with no macro and no count. End with `<CR>`.

## Task 3
Write `keys()` for five lines `a` to `e` (cursor on line 1). Prefix **every** line with `- ` using one recording and one playback, no count: the macro calls itself and stops when `j` fails. At most 18 keys.
