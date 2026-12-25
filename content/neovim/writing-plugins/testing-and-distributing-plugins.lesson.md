---
title: Before others rely on it
level: advanced
minutes: 11
summary: "At home, the self-built shelf holds. Would you put your neighbour's vase on it? Neovim can run without a screen, and that makes testing astonishingly easy. Plus: a brake for functions that run too often, a version number that says something, and what makes a stranger trust your plugin."
outcomes:
  - Test Lua code without a screen
  - Write a debounce
  - Give a version number that's a promise
  - Set up a pipeline with several Neovim versions
key_points:
  - "nvim --headless -l runs a script and returns an exit code."
  - Separate computing from showing, then most of it's easy to test.
  - "Debounce means wait until it's quiet."
  - Semantic versions, tags, CHANGELOG.
  - "Test on the oldest supported version, stable and nightly."
references:
  - {kind: docs, title: "Starting: -l and --headless", url: "https://neovim.io/doc/user/starting/", source: Neovim, minutes: 5, why: "How Neovim runs as a Lua interpreter without a screen."}
  - {kind: docs, title: "Semantic Versioning", url: "https://semver.org/", source: Tom Preston-Werner, minutes: 8, why: "What the three numbers promise. Both vim.pack and lazy.nvim use this."}
  - {kind: code, title: "mini.nvim, module mini.test", url: "https://github.com/nvim-mini/mini.nvim", source: Evgeni Chasnovski, minutes: 15, why: "Test tool that starts a second Neovim and controls it, so real keys and screenshots."}
interview:
  - q: How do you test a Neovim plugin?
    level: advanced
    a: "In three layers. Pure functions, text in, table out, simply with nvim headless and assert. Functions with buffers in the same way, since buffers also exist without a screen. For what the user sees, a second Neovim as a child process, to which I send keys and whose screen I compare, mini.test does that. And the whole thing in CI against the oldest supported version, stable and nightly."
  - q: What's the difference between debounce and throttle?
    level: advanced
    a: "Debounce waits until it's been quiet for a certain time, and runs once. Good for linting while typing. Throttle runs at most once per interval, but does run during the activity as well. Good for something that should be continuously updated, such as when scrolling."
---
The shelf in your own cellar holds. If it falls down, it's your jam jars. But now the neighbour wants to put her **vase** on it.

What's different then? You shake it before. You say how much it holds. And you don't change it without telling her.

## Shaking: tests

Neovim can run **without a screen**. Buffers, windows, commands, everything's there, you just don't see it:

```lua
local function find_todos(lines)
  local found = {}
  for number, line in ipairs(lines) do
    local text = line:match('TODO:%s*(.+)')
    if text then found[#found + 1] = { line = number, text = text } end
  end
  return found
end

local tests = {
  finds_one = function()
    assert(vim.deep_equal(find_todos({ 'a', '# TODO: tax' }), { { line = 2, text = 'tax' } }))
  end,
  nothing_there = function()
    assert(#find_todos({ 'a', 'b' }) == 0)
  end,
  word_in_a_longer_one = function()
    assert(#find_todos({ 'MASTODO: x' }) == 0, 'MASTODO is not a TODO')
  end,
}
for name, test in vim.spairs(tests) do
  local ok, err = pcall(test)
  print((ok and 'ok   ' or 'FAIL ') .. name, ok and '' or err:match('MASTODO.*'))
end
--> ok   finds_one 
--> ok   nothing_there 
--> FAIL word_in_a_longer_one MASTODO is not a TODO
```

20 lines, without any plugin, and it's already found something: `MASTODO:` contains `TODO:`. (Solution: `line:match('%f[%w]TODO:%s*(.+)')`. `%f` is a word boundary in Lua.)

Start it: `nvim --headless -u NONE -l tests/run.lua`. If at the end `os.exit(1)` is called on a failure, every pipeline recognises it.

:::slides
title: Three layers
nodes:
  a: tool 0,1.4 Pure functions | text in, table out
  b: panel 6,1.4 With buffers | headless
  c: client 12,1.4 With a screen | second Neovim
frames:
  - title: "Most of it here"
    text: "Milliseconds, never flickers. Works if you've separated computing from showing."
    hot: [a]
  - title: "Some here"
    text: "Create a buffer, call the function, compare the lines."
    links: ["a -> b"]
    hot: [b]
  - title: "A few here"
    text: "Send real keys, compare the picture on the screen. mini.test can do that."
    links: ["a -> b", "b -> c"]
    hot: [c]
:::

:::quiz
questions:
  - q: "Why `-u NONE` or `--clean` in the test?"
    options: ["It's quicker", "Otherwise it doesn't start", "Because of the colours", "Otherwise your own configuration's loaded, and the test's only green on your computer"]
    answer: 4
    why: "The most common reason for \"works for me\"."
  - q: "Your test waits with `vim.wait(500)` for an answer. Once in 20 it's red. What's better?"
    options: ["Wait for 5,000", "Delete the test", "Wait for the condition: vim.wait(5000, function() return result ~= nil end)", "Run it three times"]
    answer: 3
    why: "Goes on as soon as it's ready, and only gives up after 5 s. Quicker **and** more reliable."
:::

## Not at every key press

Your function checks the text after each change. Someone types 8 letters per second. Eight times all the work, seven for nothing.

**Debounce**: wait until it's been quiet for a moment.

```lua
local function debounce(ms, fn)
  local timer = assert(vim.uv.new_timer())
  return function(...)
    local args = { ... }
    timer:stop()                                       -- forget the previous one
    timer:start(ms, 0, vim.schedule_wrap(function() fn(unpack(args)) end))
  end
end

local runs = 0
local check = debounce(50, function() runs = runs + 1 end)
for _ = 1, 8 do check() end                            -- eight key presses
vim.wait(150)
print(runs)                                            --> 1
```

:::compare
title: Two brakes
tabs:
  - label: Debounce
    text: |
      Wait until it's **quiet**, then once. Linting, searching while typing.
  - label: Throttle
    text: |
      At most **every x ms**, but regularly. Something that should move along when scrolling.
:::

## The label on the shelf

:::cards
title: "Version 2.3.1: a promise in three numbers"
items:
  - {front: "The 1 goes up", back: "Bug fixed. Nobody has to do anything."}
  - {front: "The 3 goes up", back: "Something new. Everything that was there works as before."}
  - {front: "The 2 goes up", back: "**Something breaks.** Read the CHANGELOG first."}
  - {front: "0.x", back: "\"Still trying things out.\" Everything may change."}
:::

`git tag v1.2.0 && git push --tags`. The managers understand this: `version = vim.version.range('1.*')` fetches everything new, but no 2.0.

```lua
local range = vim.version.range('1.*')
print(range:has('1.9.3'), range:has('2.0.0'))          --> true false
```

:::sort
prompt: "Which number goes up?"
buckets: [first, second, third]
items:
  - {text: "Crash with an empty file fixed", into: third, why: "Repair."}
  - {text: "New option `sort`, off by default", into: second, why: "New, but nothing changes for anybody."}
  - {text: "The default key's different", into: first, why: "Somebody's finger memory breaks."}
  - {text: "Neovim 0.10 is no longer supported", into: first, why: "For these users it's the end."}
:::

## The pipeline

```text
strategy:
  matrix:
    nvim: ['v0.11.0', 'stable', 'nightly']
steps:
  - uses: actions/checkout@v5
  - uses: rhysd/action-setup-vim@v1
    with: { neovim: true, version: ${{ matrix.nvim }} }
  - run: nvim --headless -u NONE -l tests/run.lua
```

Three versions, three reasons: the **oldest** that you promise. **stable**, which most have. And **nightly**, so that you learn of a break weeks before your users.

:::order
prompt: "Publish"
items:
  - "Tests green on all versions"
  - "README: what is it, a **picture** or a short film, installation, all the options"
  - "`doc/todos.txt`, so that `:help todos` works"
  - "LICENSE. Without one, strictly speaking nobody may use it"
  - "CHANGELOG and tag `v0.1.0`"
  - "Tell people"
why: "Most look at the picture for five seconds and decide. It's the most important part of the README."
:::

:::note
kind: insight
title: "\"Done\" doesn't exist"
text: "After publishing come questions, wishes, and a new Neovim version every few months. It's fine to write in the README: \"I use this myself, bug fixes yes, new features rarely.\" An honest limit is better than a full inbox and a bad conscience."
:::

:::video
youtube_id: zwEZJIXYnwI
title: "Neovim Plugin From Scratch: Testing + CI (Part 5)"
channel: TJ DeVries
minutes: 12
why: "Tests and pipeline for the plugin from the earlier video."
:::

:::think
prompt: |
  A stranger sends you a pull request: 600 lines, a feature you don't need, well written, no tests. It's friendly, and you have 300 users. What do you do?
answer: |
  First, today: **thank them**, and say when you'll look. Somebody's given you an evening of their life. A week of silence hurts more than a no.

  Then the actual question. It isn't "is the code good?" but: **"do I want to look after this for the next three years?"** The person who wrote it will probably be gone in two months. The bugs in it will be yours, with every new Neovim version.

  Three possible answers:

  1. **Yes**, because it fits and more people have wished for it. Then ask: tests for the main cases, the documentation, and please in two parts, 600 lines in one go can't be reviewed properly. Off by default.
  2. **Not here, but possible.** Often the best way: "I'd like to keep the core small. If I give you a hook here (`on_open`, or `require('todos').get()`), you can build that as your own plugin, and I'll link to it." They get what they want, and you look after 10 lines instead of 600.
  3. **No**, with a reason, short and friendly. "I want the plugin to only do X." That's allowed. It's your project.

  What you shouldn't do: merge it out of politeness. That feels nice today. In a year you have a plugin that you don't completely understand yourself, and then you stop altogether, and that harms all 300.

  And prevent it: in the CONTRIBUTING one sentence: "Before you write more than 50 lines: open an issue, and let's talk about it briefly." That would've saved both of you the evening.
:::
