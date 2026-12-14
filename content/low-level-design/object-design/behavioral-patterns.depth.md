## Decisions and trade-offs

- **Strategy or a conditional:** two stable cases need no pattern.
- **Observer** decouples and hides control flow.
- **State objects or a transition table.**

## How it fails

Listeners never removed leak memory, one failing observer stops the rest, events fire in an order someone silently depends on, and a state machine accepts an impossible transition.

## In production

Isolate subscriber failures, decide whether notification is synchronous, log state transitions and reject illegal ones loudly. A queued command needs to be safe to run twice.
