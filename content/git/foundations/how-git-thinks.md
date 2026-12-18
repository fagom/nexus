## Snapshots, not differences

Every commit records the full state of the tracked files. Files that did not change are not stored again: the commit simply points at the same stored content.

## Three places

The **working folder** holds your files. The **staging area** (also called the index) holds what the next commit will contain. The **repository** holds the commits you have made. `git add` copies from the first to the second; `git commit` turns the second into a new commit.

## Names

A commit's **hash** is computed from its content, its parent and its message. Change anything and the hash changes, which is how Git notices tampering and corruption.
