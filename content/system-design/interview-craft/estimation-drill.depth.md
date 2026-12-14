## Decisions and trade-offs

- **Round to powers of ten** for speed, and keep one significant figure.
- **Estimate peak and storage** when they drive the design; skip what does not.
- **State assumptions** so they can be corrected.

## How it fails

Silent arithmetic the interviewer cannot follow, unit errors, and a number that never influences a choice. Check by reversing it: does the daily figure imply a believable action per user?

## In production

After launch, compare estimates with measurements and note where you were wrong; it is the fastest way to improve. Keep a short table of figures you have measured yourself.
