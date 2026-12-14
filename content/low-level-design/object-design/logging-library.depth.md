## Decisions and trade-offs

- **Synchronous or asynchronous writing:** async is fast and can lose the last records on a crash.
- **When the buffer fills,** block or drop.
- **Text or structured output.**

## How it fails

Logging stalls the application on a slow disk, an exception inside logging crashes the caller, concurrent lines interleave, files fill the disk and secrets are written.

## In production

Never let logging throw, bound buffers and count drops, rotate and retain deliberately, make levels changeable without restart, include a request id and provide redaction.
