## The layout

```text
hello.nvim/
  lua/hello/init.lua       the code: require('hello')
  lua/hello/health.lua     :checkhealth hello
  plugin/hello.lua         defines commands and mappings, nothing heavy
  doc/hello.txt            :help hello
  README.md
```

## setup and defaults

A good `setup(opts)` starts from a table of defaults, merges the user's options over it, validates the result, and stores it. It is safe to call twice and works if never called.

## Commands

`nvim_create_user_command` defines `:Hello`. Its callback receives a table with `args`, `bang`, `range` and more. A `complete` function gives Tab completion. Keep the callback tiny and `require` the module inside it.
