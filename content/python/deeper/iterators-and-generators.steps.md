## 1
`iter(items)` returns an object that remembers its position, and each `next` gives one value. This protocol is why `for` works on lists, files and database cursors alike. An iterator is used up after one pass; looping over it again yields nothing.

## 2
Each `yield` hands out a value and freezes the function, keeping its local variables, until the next is requested. Reading a 10 GB log this way holds one line at a time. Nothing in the body runs when you call the function, only when you start consuming.

## 3
`errors = (l for l in lines if "ERROR" in l); codes = (l.split()[1] for l in errors)` builds a pipeline without reading anything. Asking for the first code reads just enough lines to find one. Exceptions also surface only then, which can make the source confusing.
