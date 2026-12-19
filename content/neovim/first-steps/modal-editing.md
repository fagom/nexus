## Why a modal editor

Most editors type whatever you press. Neovim asks first: are you typing text, or telling the editor what to do with text? Those are different jobs, and Neovim gives each its own **mode**. In **Normal mode** every key is a command. In **Insert mode** keys are text. **Visual mode** selects text so that a command can act on it. **Command-line mode** begins with a colon and runs an Ex command such as `:write`.

## The loop

You start in Normal mode, move to the place you care about, press a key such as `i`, `a` or `o` to start typing, and press `Esc` to come back. Because you are in Normal mode most of the time, the whole keyboard is available for commands without holding Ctrl or Alt.

## Getting out

`:w` saves, `:q` quits, `:wq` does both, and `:q!` quits and throws away changes. `:help` opens the built-in manual, and `:help {topic}` jumps to a topic.
