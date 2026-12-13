## Scope

Two humans, one board, standard rules, undo, and detection of check, checkmate and stalemate. Exclude clocks and an AI unless asked, and say that both can be added without changing the rules.

## Responsibilities

The temptation is to put everything on `Piece`. Separate three questions:

1. **How does this kind of piece move?** — the piece.
2. **Is this move legal in this position?** — the rules.
3. **Whose turn is it and is the game over?** — the game.

```python
class Piece:
    def candidates(self, board, square) -> Iterator[Square]: ...

class Rules:
    def legal_moves(self, position, square) -> list[Move]:
        return [m for m in self.candidates(position, square)
                if not self.leaves_king_attacked(position, m)]
```

Rooks, bishops and queens differ only in their directions, so one sliding routine serves all three.

## Position

A position is more than the grid: side to move, castling rights, the en passant target, the half-move clock and, for repetition, the history of positions. Put these together in one object so copying or hashing a position is straightforward. Keeping the square off the piece avoids two sources of truth.

## Check, mate and stalemate

A king is attacked if any opposing piece could capture it. Either generate all opposing moves or, more efficiently, look outwards from the king along each direction and knight offset. A player with no legal moves is checkmated if in check and stalemated otherwise. That one function answers both.

## Moves and undo

```python
@dataclass(frozen=True)
class Move:
    src: Square
    dst: Square
    promotion: Kind | None = None
```

To undo you also need what was destroyed: the captured piece and the previous castling rights, en passant square and clock. Store those with each entry in the history. Copying the whole board per move is simpler and perfectly acceptable for a game played by humans; say so, and mention make/unmake for search engines that visit millions of positions.

## Testing

Chess has an unusually good oracle: counting all legal move sequences to a given depth from standard positions (perft) gives published numbers. A mismatch pinpoints bugs in castling, en passant or pins. Mentioning it shows you think about verification.

## Extensions

A clock and a move logger subscribe to game events. An engine is another kind of player that chooses from legal moves. Online play adds a server that validates every move, since clients cannot be trusted, and reconnect by replaying the history. Variants such as Chess960 change the starting position and castling; inject the rules object and the rest holds.
