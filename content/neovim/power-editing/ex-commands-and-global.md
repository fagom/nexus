## Ex is a language

Before Vim there was `ex`, a line editor. Its commands are still the way to do things that are about *lines* and *files* rather than the cursor. They share one shape: `:[range]command [arguments]`.

## Ranges

`%` is every line, `.` the current line, `$` the last. `5,10` is lines five to ten, `.,+3` the current line and three more, `'a,'b` from mark `a` to mark `b`, and `/foo/,/bar/` from the next `foo` line to the next `bar` line. A command without a range acts on the current line.

## Line commands

`:d` delete, `:y` yank, `:m {address}` move, `:t {address}` copy, `:j` join, `:>` and `:<` indent, `:sort` sort, `:normal {keys}` run Normal-mode keys, and `:[range]!cmd` pipe the lines through a shell command and replace them with its output.

## Global

`:g/pattern/command` first marks all lines matching the pattern, then runs the command on each. It is the way to say "everywhere this appears, do that".
