## Edits are sentences

Most editors have a "delete word" command, a "delete line" command and a "delete to end of line" command. Neovim has one **delete** command and many ways of saying what to delete. `dw` deletes a word, `d$` to the end of the line, `dap` a paragraph. The first key is the **operator**; the rest is a **motion** or **text object**.

## Text objects

A text object is a named chunk of text. `iw` is a word, `i"` the inside of a double-quoted string, `i(` or `ib` the inside of parentheses, `it` the inside of an HTML tag, `ip` a paragraph. With `a` instead of `i` the object includes its surroundings.

## Shortcuts that follow from the rule

`dd`, `cc`, `yy` work on lines; `D` and `C` are `d$` and `c$`; `x` is `dl`. They are not special cases, only shorter spellings.
