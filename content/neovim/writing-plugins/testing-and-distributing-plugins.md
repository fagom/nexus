## Headless Neovim

`nvim --headless -u NONE -l test.lua` starts the real editor with no UI and no configuration, runs the script, and exits. Everything the API offers is available, so a test can create buffers, call your functions and assert on the result.

## Cheap to load

Startup cost is paid by every user on every launch. Keep `plugin/` files tiny, `require` lazily, and debounce handlers for events that fire often.

## Releases

Tag versions, write the help file, add a health check, and run the tests in CI on the Neovim versions you support.
