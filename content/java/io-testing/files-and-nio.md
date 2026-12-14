## Paths and files

`Path` names a file; `Files` does the work: `readString`, `lines`, `newBufferedReader`, `newBufferedWriter`, `walk`, `createTempFile`, `move`. Close anything that holds a file with try-with-resources, including the stream from `Files.lines`.

Bytes and text are different things: name the charset when converting.

## Durability

A successful write sits in the operating system's cache. A power failure can lose it, or leave a file half written if you overwrite in place. Writing elsewhere, forcing to disk and atomically renaming avoids the half-written state.

## Decisions and trade-offs

- **Read whole or stream?** Whole is simpler for small, bounded files. Stream anything a user can make large.
- **fsync every write** is safe and slow. Databases group commits for this reason.
- **Local disk or object storage?** In containers local disk disappears on restart.

## How it fails

- `readAllBytes` on an unexpected 4 GB upload ends the process.
- A path built from user input escapes the intended directory (`../../etc/passwd`). Resolve, normalise, then check it still starts with the base.
- File descriptors run out because streams are not closed.
- Disk full: writes fail part-way, and logging may fail too.

## In production

Limit upload size at the edge and in code. Put temporary files on a volume with monitored space and clean them up on startup. Treat file names from users as data, not as paths: generate your own names and keep the original as metadata.
