## The object store

`.git/objects` holds every object under its hash. A **blob** is the bytes of one file, with no name. A **tree** lists names, modes and the hashes of blobs and subtrees. A **commit** names one tree, its parents, the author and committer and a message. An **annotated tag** names another object and adds a tagger and message.

## Hashing

The hash of a blob is SHA-1 of `blob <size>` then a zero byte then the content. Trees and commits are hashed the same way with their own headers. Same content, same hash, anywhere.

## References

`refs/heads/<name>` is a branch, `refs/tags/<name>` a tag, `refs/remotes/<remote>/<name>` a remote-tracking branch. `HEAD` normally holds the name of the current branch. Each is just a file containing a hash or a name.
