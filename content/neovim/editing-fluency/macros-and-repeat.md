## Record once, play many times

A macro is just keys stored in a register. `qa` starts recording into register `a`, you do the edit once as you normally would, and `q` stops. `@a` replays those keys exactly. Because a macro is text in a register, you can paste it into a buffer, fix it and yank it back.

## Making a macro repeatable

Every run begins wherever the previous one ended. So the first key sequence should reach a fixed position (`0`, `^`) and the last should move to where the next run starts (`j`, `n`). If a command inside the macro fails, such as a search with no match, the macro stops, which makes the self-repeating form possible: end the macro by calling itself.

## Other ways to repeat

`.` repeats the last change. A count repeats a command. `:%normal A;` runs Normal-mode keys on every line. `:s` rewrites by pattern. Picking the simplest is part of the skill.
