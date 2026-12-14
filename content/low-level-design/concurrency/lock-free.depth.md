## Decisions and trade-offs

- **Lock-free or locked:** progress under contention against much harder correctness.
- **Library structures over your own.**

## How it fails

A value changes from A to B and back, fooling compare-and-swap; retry loops spin under contention; memory is reclaimed while another thread reads it; ordering assumptions fail on a different processor.

## In production

Use proven implementations, benchmark at realistic contention and keep a locked version to compare against. A clear lock is usually fast enough.
