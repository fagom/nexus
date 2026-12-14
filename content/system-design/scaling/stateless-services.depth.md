## Decisions and trade-offs

- **Session store or signed token:** a store can revoke at once and adds a lookup on every request; a token needs no lookup and stays valid until it expires.
- **Local cache or none:** a per-instance cache is fast and makes instances disagree.
- **Uploads:** through your servers for control, or directly to object storage with a signed link to save bandwidth and memory.

## How it fails

The shared session store becomes the single point of failure that the sticky servers used to be. State sneaks back: a temporary file needed by the next request, an in-memory rate counter, a timer in each instance that runs the same job several times. Deploys that replace instances then lose work or log users out, usually only under real traffic.

## In production

Treat instances as disposable and prove it by terminating them routinely. Replicate the session store and decide what happens if it is down: fail closed for account actions, perhaps serve public pages anyway. Set expiry on everything stored there. Move scheduled work to a queue or a leader-elected scheduler, and make handlers safe to repeat.
