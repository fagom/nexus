## What loading a plugin means

A plugin is a directory with the same layout as your configuration: `plugin/`, `lua/`, `ftplugin/`, `doc/`. Neovim loads it by adding the directory to the `runtimepath`. Packages do this for you. Anything in `pack/<group>/start/<name>` is added at startup. Anything in `pack/<group>/opt/<name>` waits until you run `:packadd <name>`.

## A plugin manager

lazy.nvim is the common manager. You list plugins as specs. It clones them, writes `lazy-lock.json`, and loads each one when its trigger fires.

## Lazy loading

`event`, `cmd`, `ft` and `keys` are triggers. With one of them a plugin is skipped at startup and loaded on first use.
