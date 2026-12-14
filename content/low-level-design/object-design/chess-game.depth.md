## Decisions and trade-offs

- **Polymorphic pieces or a rules table.**
- **Board array or bitboards:** clarity against speed.
- **Undo by stored moves or copies.**

## How it fails

Forgetting that a legal-looking move may leave the king in check, missing castling, en passant or promotion state, and undo that does not restore those flags.

## In production

The server validates every move and owns the clock. Persist the move list, which rebuilds any position, handle reconnects and test move generation against known position counts.
