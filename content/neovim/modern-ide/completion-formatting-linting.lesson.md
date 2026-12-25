---
title: Suggest, tidy up, warn
level: intermediate
minutes: 11
summary: "Three assistants stand next to you while you write. One finishes your words, one straightens the page, one says \"there's a mistake\". All three are simple at heart: text in, something out. Whoever knows that can set them up in ten lines and doesn't need a mystery."
outcomes:
  - Set up completion, built in or with a plugin
  - Format on saving, without losing the cursor
  - Turn the output of any tool into diagnostics
  - Decide what belongs in the editor and what in the pipeline
key_points:
  - Completion's a function from context to suggestions.
  - A formatter's a program, text in, text out.
  - A linter prints lines. They become diagnostics.
  - "If a formatter fails, the text must remain untouched."
  - Editor and pipeline have to use the same rules.
references:
  - {kind: docs, title: "Insert completion", url: "https://neovim.io/doc/user/insert/", source: Neovim, minutes: 15, why: "All the built-in kinds, and the option autocomplete."}
  - {kind: code, title: "conform.nvim", url: "https://github.com/stevearc/conform.nvim", source: Steven Arcangeli, minutes: 10, why: "Formatting done right: several tools, a time limit, only the changed lines."}
  - {kind: docs, title: "Diagnostics", url: "https://neovim.io/doc/user/diagnostic/", source: Neovim, minutes: 15, why: "The common display for everything that finds problems."}
interview:
  - q: How would you build formatting on save?
    level: intermediate
    a: "In BufWritePre, send the buffer's text to the formatter via stdin, with a time limit. Only if the exit code is 0 and the output's different do I replace the text, ideally only the changed lines, so that marks and cursor remain. In practice I take conform.nvim, it does exactly that. And the same version of the tool runs in the pipeline."
  - q: What's the difference between a linter and a type checker?
    level: beginner
    a: "A linter looks for patterns that are usually wrong or ugly, for example unused variables, and mostly looks at one file. A type checker works out whether the types fit together across the entire project. Many language servers do both. A formatter doesn't judge anything, it only puts it in order."
---
Three assistants are standing next to your desk.

- One reads along: "You surely mean `calculate_total`?" **Completion.**
- One straightens the page when you're done. **Formatting.**
- One taps you on the shoulder: "You never use this." **Linting.**

They sound like magic. All three are simple:

:::slides
title: Text in, something out
nodes:
  c: panel 0,0 Text before the cursor
  s: queue 9,0 List of suggestions
  t: panel 0,1.7 The whole text
  f: panel 9,1.7 The same, tidied up
  u: panel 0,3.4 The whole text
  d: note 9,3.4 Line 12, unused
frames:
  - title: "Completion"
    text: "A few letters → a list."
    links: ["c ~> s"]
    hot: [s]
  - title: "Formatting"
    text: "Text → text."
    links: ["c -> s", "t ~> f"]
    hot: [f]
  - title: "Linting"
    text: "Text → a list of places."
    links: ["c -> s", "t -> f", "u ~> d"]
    hot: [d]
:::

## Completion

Built in, without a plugin:

```lua
-- Neovim 0.12+
vim.o.autocomplete = true                       -- the list comes while typing
vim.o.complete = 'o,.,w,b'                      -- first the language server, then words
vim.o.completeopt = 'menuone,noselect,popup'
```

`o` stands for the `omnifunc`, and Neovim fills that with the language server as soon as one's connected.

:::compare
title: Built in or a plugin?
tabs:
  - label: Built in
    text: |
      Zero dependencies. Words, files, language server. Suggestions appear, `Ctrl-n`, `Ctrl-y`. For many that's enough.
  - label: blink.cmp
    text: |
      The most widespread choice today: tolerates typing errors (`clctot` finds `calculate_total`), mixes several sources, snippets, documentation next to it, a preview.
  - label: AI suggestions
    text: |
      A different thing: entire lines or blocks from a model. From 0.12, Neovim can display them through the language server protocol (`vim.lsp.inline_completion`), or plugins do it.
:::

:::quiz
questions:
  - q: "When you press Enter in order to begin a new line, a suggestion's accepted instead. What helps?"
    options: ["Uninstall it", "noselect: nothing's chosen in advance. And accept with Ctrl-y instead of Enter", "Type more slowly", "A larger list"]
    answer: 2
    why: "Accepting and new line on the same key is a permanent source of annoyance."
  - q: "Your formatter crashes because of a syntax error and outputs nothing. What mustn't happen?"
    options: ["A message", "That it's saved", "That it takes a long time", "That the buffer's replaced by the empty output"]
    answer: 4
    why: "First look at the exit code. Has happened to many a home-made script."
:::

## Formatting

By hand it looks like this, and that's the whole principle:

```lua
local function format(cmd)
  local before = table.concat(vim.api.nvim_buf_get_lines(0, 0, -1, false), '\n') .. '\n'
  local result = vim.system(cmd, { stdin = before, timeout = 2000 }):wait()
  if result.code ~= 0 then return 'failed' end          -- change nothing!
  if result.stdout == before then return 'unchanged' end
  local view = vim.fn.winsaveview()
  vim.api.nvim_buf_set_lines(0, 0, -1, false, vim.split(vim.trim(result.stdout), '\n'))
  vim.fn.winrestview(view)
  return 'formatted'
end

vim.api.nvim_buf_set_lines(0, 0, -1, false, { 'rice', 'salt', 'cumin' })
print(format({ 'sort' }))                                --> formatted
print(vim.api.nvim_buf_get_lines(0, 0, -1, false))       --> { "cumin", "rice", "salt" }
print(format({ 'sort' }))                                --> unchanged
print(format({ 'false' }))                               --> failed
```

(`sort` as the "formatter" here, since everybody has it.)

For everyday life take **conform.nvim**. It only replaces the changed lines, so marks and folds stay put, and knows all the usual tools:

```lua
-- not run here: needs conform.nvim
require('conform').setup({
  formatters_by_ft = {
    python = { 'ruff_format' },
    javascript = { 'prettier' },
    go = { 'goimports', 'gofmt' },
  },
  format_on_save = { timeout_ms = 1000, lsp_format = 'fallback' },
})
```

:::cards
title: Three rules for formatting on save
items:
  - {front: "The project decides", back: "No configuration in the project? Then don't format. Otherwise you'll change 400 lines in somebody else's file."}
  - {front: "Quickly or not at all", back: "A time limit of one second. Saving mustn't get stuck."}
  - {front: "A way out", back: "`:noautocmd w` saves without it."}
:::

## Linting

A linter prints lines such as `app.py:3:1: F401 os imported but unused`. Neovim has a common display for this, no matter who found the problem:

```lua
local output = 'app.py:3:1: F401 os imported but unused'
local line, col, text = output:match(':(%d+):(%d+): (.+)')
local ns = vim.api.nvim_create_namespace('my_linter')
vim.diagnostic.set(ns, 0, { {
  lnum = tonumber(line) - 1, col = tonumber(col) - 1,      -- here it counts from 0
  message = text, severity = vim.diagnostic.severity.WARN,
} })
print(vim.diagnostic.get(0)[1].message)                    --> F401 os imported but unused
```

More than that a lint plugin doesn't do either (nvim-lint, for example). But often you no longer need one: many linters are **language servers themselves** nowadays. `vim.lsp.enable('ruff')`, and it's finished, including `gra` for repairing.

:::sort
prompt: "Editor, pipeline, or both?"
buckets: [Only the editor, Both, Only the pipeline]
items:
  - {text: "Suggestions while typing", into: Only the editor, why: "Convenience."}
  - {text: "Formatting", into: Both, why: "The editor does it, the pipeline checks it."}
  - {text: "Linter rules", into: Both, why: "The same configuration, the same version!"}
  - {text: "All tests on three operating systems", into: Only the pipeline, why: "Takes too long."}
:::

:::order
prompt: "Set it up for a new language"
items:
  - "Switch on the language server: diagnostics, perhaps already formatting"
  - "Does it also format? If not, a formatter in conform"
  - "Is a linter missing? First look whether it's available as a server"
  - "Put the settings in the **project**, not in the editor"
  - "The same commands in the pipeline"
why: "Step 4 is the most important: `pyproject.toml`, `.prettierrc`, `.editorconfig`. Then it also applies for colleagues with a different editor, and for agents."
:::

:::note
kind: insight
title: Tidy code before a person reads it
text: "Whoever discusses commas in a review is wasting two people's time. Let a machine decide that, without debate, for everybody the same. What's left over for people are the questions no program can ask: is this the right thing at all?"
:::

:::video
youtube_id: sBbplGeFffY
title: "What is blink.cmp and how to configure it | Neovim tutorial"
channel: linkarzu
minutes: 9
why: "The completion plugin that most people use today, with its most important settings."
:::

:::think
prompt: |
  You correct one line in an old file and save. Your formatter changes 380 lines. In the pull request nobody finds your correction any more. How do you solve it for today, and how for good?
answer: |
  **Today:** `u`, then `:noautocmd w`. The formatting's undone, your one line's saved. If it's already committed: two commits, first only the formatting, then the correction. Then a reader can look at the second.

  **For your editor:** format only what you've changed. conform can do that with a range, and some formatters by themselves (`darker` for Python). Or: format on save only if the project has a configuration for it. An old project without one evidently doesn't want to.

  **For good, for the team:** the actual problem is that the file has **never** been formatted. That's going to happen to everybody who touches it. So:

  1. Agree on the tool and the version. No debate about details, take the defaults.
  2. A quiet day with few open branches. Announce it.
  3. **One** commit that formats everything. Nothing else in it. The tests must be the same before and after.
  4. Its hash into `.git-blame-ignore-revs`, so that `git blame` skips it.
  5. From then on the pipeline checks the format. Then it can never drift apart again.

  That's half an hour of work, and never again a discussion about it. For open branches: first run the formatter over them as well, then merge, that gives far fewer conflicts.

  If the team doesn't want that: respect it, and configure your editor so that it leaves foreign files as they are. Being right in 380 lines isn't what the pull request was about.
:::
