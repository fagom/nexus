## Decisions and trade-offs

- **Semaphore or pool:** a semaphore limits use without owning resources.
- **Blocking or try-acquire with rejection.**
- **Barrier or join.**

## How it fails

A permit not returned on error, so capacity shrinks until nothing runs; an extra release raising the limit; a barrier waiting for a participant that died.

## In production

Acquire and release in one construct, give waits a timeout, export permits in use and size limits from what the protected resource can take.
