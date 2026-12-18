## 1
### Two players, standard rules

Imagine two friends at a tea stall in Kolkata with a chessboard between them. They don't need a rulebook open, because they've played for years. But if you asked them to *teach a machine* to referee, you would discover how many tiny rules live in their heads: a pawn moves one square but captures diagonally; a knight jumps; you can't castle through check; a pawn that reaches the far end becomes a queen; a game can be drawn by repeating a position three times. A chess program is mostly the work of writing these rules down precisely.

For a low-level design round, chess is a popular prompt because the objects are obvious (board, pieces, moves) and the traps are subtle. The caption sets the scope: *"Make moves, reject illegal ones, detect check, mate and draw, and undo. No engine and no network."*

### Requirements, written down

```
Players: two, White and Black, alternating; White moves first.
Actions:
  1. move(from, to [, promotion])  → apply it, or reject it with a reason
  2. legal_moves(square)           → where can this piece go?
  3. status                        → in progress, check, checkmate, stalemate, draw
  4. undo()                        → take back the last move
Rules to support:
  standard piece movement, captures, check, checkmate, stalemate,
  castling, en passant, pawn promotion, draw by fifty-move rule and repetition
Out of scope: a computer opponent (engine), clocks, network play, a UI
```

Note what's left out: **an engine** (a program that chooses good moves) is a separate, large problem. Here we build the referee and the board that anyone, human or engine, can play on.

### Clarifying questions worth asking

- Do we need all special rules (castling, en passant, promotion) in the first version?
- Is undo needed? (It shapes how we record history, step 5)
- Do we want to **save and load** games? (Notation such as PGN)
- Will an engine plug in later? (It will need to ask "what are the legal moves?" a million times, so speed matters)

### The cast of objects

```
Game (turn, result)
 ├─ Board                (what stands on which square)
 │    └─ Piece           (kinds know how they move)
 ├─ Rules                (is this move legal? is the king safe?)
 └─ move history         (for undo and for game files)
```

### Why this prompt is a good test of judgement

Two opposite mistakes show up in chess designs:

1. **Too few classes:** one giant `Chess` class with a huge `if piece == "knight"` ladder
2. **Too many classes:** an inheritance tower with `PieceFactory`, `MoveValidatorFactory` and a class per square

The interesting question for this lesson, hinted in the outline, is **where polymorphism helps and where it gets in the way**. Spoiler: it helps for *how each kind of piece generates candidate moves*, and it gets in the way for *deciding whether a move is legal*, which depends on the whole board.

### Reading the diagram

Two boxes: `players` and `Game(turn, result)`, joined by `p1>game`. **Players only ever talk to the game.** The game will own everything else. Before moving on, list three rules of chess that depend on more than just the piece that is moving.

### What an interviewer will push on

*"Design a chess game."* "I'd scope it as the rules referee: moves, legality including check, mate, stalemate and draws, and undo, with no engine or network. The core objects are a Board, Piece kinds that generate candidate moves, a Rules component that decides legality, and a move history."

*"What would you not build?"* "A computer opponent, clocks and a UI. They would sit on top, reading legal moves and submitting moves, without touching the rules."

> **New words**
> - **Referee:** the part that enforces rules and judges the result.
> - **Engine:** a program that chooses moves.
> - **Check:** the king is attacked.
> - **Checkmate:** the king is in check and no legal move escapes it.
> - **Stalemate:** the player to move has no legal move but is not in check (a draw).

### Check yourself

**1. Name a chess rule that depends on more than the piece that moves.**
Castling, en passant, or any move that would leave your own king in check.

**2. Why leave the engine out of scope?**
It's a separate large problem; the rules and board are what any player, human or engine, needs.

## 2
### Board: state in one place

Where do we keep "which piece is on which square"? The caption: *"The board holds what stands where. Pieces do not remember their square, so there is nothing to keep in sync."*

### The two ways to store position

**Option A: pieces know their square.** Each `Piece` has `row` and `col`, and the board has a list of pieces. Now the information "a white knight is on g1" lives in **two places**: the knight's fields and the board's list. Move a piece and you must update both. Forget one and the program believes the knight is in two places, or nowhere.

**Option B: the board is the only record.** The board maps *squares to pieces*. A piece is just "a white knight" (colour and kind). It has no idea where it is. To find out, you ask the board. There is **one place** to update, so nothing can drift out of sync.

Choose B. A good rule of thumb for any design: **store each fact once.**

### The code

```python
from dataclasses import dataclass
from enum import Enum

class Color(Enum):
    WHITE = 1
    BLACK = -1

class Kind(Enum):
    PAWN = "P"; KNIGHT = "N"; BISHOP = "B"; ROOK = "R"; QUEEN = "Q"; KING = "K"

@dataclass(frozen=True)
class Piece:
    kind: Kind
    color: Color

Square = tuple[int, int]            # (row, col), 0..7

class Board:
    def __init__(self):
        self._grid: dict[Square, Piece] = {}      # only occupied squares are stored

    def at(self, sq: Square) -> Piece | None:
        return self._grid.get(sq)

    def put(self, sq: Square, piece: Piece):
        self._grid[sq] = piece

    def remove(self, sq: Square) -> Piece | None:
        return self._grid.pop(sq, None)

    def move(self, src: Square, dst: Square) -> Piece | None:
        captured = self._grid.pop(dst, None)
        self._grid[dst] = self._grid.pop(src)
        return captured

    @staticmethod
    def inside(sq: Square) -> bool:
        return 0 <= sq[0] < 8 and 0 <= sq[1] < 8
```

`Piece` is **frozen** (immutable) and tiny: just kind and colour. Because it has no square, the same `Piece(KNIGHT, WHITE)` object can be shared by both white knights. The board is a **dictionary of occupied squares**: an empty square is simply a missing key, so "what's on e4?" is `board.at((3, 4))`, `None` if empty.

### Trace of a move

White's pawn on e2 goes to e4. In `(row, col)` with row 0 as White's back rank, e2 = (1, 4) and e4 = (3, 4):

```
before:  {(1,4): P(white), ...}
board.move((1,4), (3,4))
after:   {(3,4): P(white), ...}      (1,4) is gone; nothing else changed
```

`move` returns the captured piece (or `None`), which we need for undo (step 5).

### Why a dictionary and not an 8×8 list?

| | `dict` of occupied squares | 8×8 list of lists |
|---|---|---|
| Empty square | Missing key | `None` cell |
| Memory | At most 32 entries | 64 cells always |
| Iterate all pieces | Iterate dict values (fast) | Scan 64 cells |
| Bounds check | Explicit `inside()` | Index errors |
| Copy a position | Copy ~32 entries | Copy 64 |

Either works; the dictionary makes "list all white pieces" cheap, which the rules use constantly. For an engine that needs speed, **bitboards** (a 64-bit integer per piece type) are far faster; mention them as the upgrade and move on.

### Starting position

```python
def initial_board() -> Board:
    b = Board()
    back = [Kind.ROOK, Kind.KNIGHT, Kind.BISHOP, Kind.QUEEN, Kind.KING, Kind.BISHOP, Kind.KNIGHT, Kind.ROOK]
    for col, kind in enumerate(back):
        b.put((0, col), Piece(kind, Color.WHITE))
        b.put((7, col), Piece(kind, Color.BLACK))
    for col in range(8):
        b.put((1, col), Piece(Kind.PAWN, Color.WHITE))
        b.put((6, col), Piece(Kind.PAWN, Color.BLACK))
    return b
```

32 pieces, easy to check: `len(board._grid) == 32`.

### The Game on top

```python
class Game:
    def __init__(self):
        self.board = initial_board()
        self.turn = Color.WHITE
        self.result = None            # None while in progress
```

`Game` holds **turn and result** (the caption's `Game(turn, result)`), plus later the history. The board holds *only* the pieces.

### Keeping Game state versus Board state

A common slip is to store `turn` on the board, or to ask the board to judge check. The board is a **dumb container with a few operations**; the rules (step 4) decide meaning. This keeps the board reusable: you could use it for checkers.

### Reading the diagram

A third box, `Board`, hangs off the game (`game>board`). **The game owns the board; the board knows nothing about rules.** Say which single place changes when a white knight moves, and what you'd have to update under Option A.

### What an interviewer will push on

*"Where do pieces store their position?"* "Nowhere. The board maps squares to pieces and is the single source of truth, so there's no second copy to fall out of sync. A piece is just its kind and colour."

*"How would you make it fast enough for an engine?"* "A dictionary is fine for a referee. An engine would use bitboards, a 64-bit integer per piece type, where move generation becomes bit operations."

> **New words**
> - **Single source of truth:** each fact stored in exactly one place.
> - **Square:** a board position, here a (row, col) pair.
> - **Frozen / immutable:** can't be changed after creation.
> - **Bitboard:** a 64-bit integer where each bit represents one square.
> - **Rank / file:** a row or a column of the board.

### Check yourself

**1. Why do pieces not store their square?**
The board already records it; a second copy could get out of sync.

**2. What does `Board.move` return, and why?**
The captured piece (or None), which undo will need.

## 3
### Pieces: polymorphism earns its place

Each kind of piece moves differently. A rook slides along rows and columns; a knight jumps in an L; a pawn moves forward and captures diagonally. The caption: *"Each kind generates candidate squares its own way. Sliding pieces share one loop over directions."* This is a textbook case for **polymorphism**: the same question ("where could you go?") answered differently by each kind.

### The interface

```python
from abc import ABC, abstractmethod

class Mover(ABC):
    @abstractmethod
    def candidates(self, board: Board, src: Square, color: Color) -> list[Square]:
        """Squares this piece could move to by its own rules, ignoring check."""
```

Keep the word **candidates**: these are moves the piece's rule allows, *before* asking whether they'd expose the king. Step 4 filters them.

### Sliding pieces share one loop

Rook, bishop and queen all **slide along directions** until blocked. They differ only in their list of directions:

```python
ROOK_DIRS   = [(1,0), (-1,0), (0,1), (0,-1)]
BISHOP_DIRS = [(1,1), (1,-1), (-1,1), (-1,-1)]

class Slider(Mover):
    def __init__(self, directions): self._dirs = directions

    def candidates(self, board, src, color):
        out = []
        for dr, dc in self._dirs:
            r, c = src[0] + dr, src[1] + dc
            while Board.inside((r, c)):
                target = board.at((r, c))
                if target is None:
                    out.append((r, c))                 # empty: keep sliding
                else:
                    if target.color != color:
                        out.append((r, c))             # enemy: can capture, then stop
                    break                               # any piece blocks the line
                r, c = r + dr, c + dc
        return out

ROOK   = Slider(ROOK_DIRS)
BISHOP = Slider(BISHOP_DIRS)
QUEEN  = Slider(ROOK_DIRS + BISHOP_DIRS)
```

One class, three pieces: a queen is a rook plus a bishop. That's the "one loop over directions".

### Steppers: knight and king

They move a fixed set of offsets once:

```python
class Stepper(Mover):
    def __init__(self, offsets): self._offsets = offsets

    def candidates(self, board, src, color):
        out = []
        for dr, dc in self._offsets:
            sq = (src[0] + dr, src[1] + dc)
            if Board.inside(sq):
                t = board.at(sq)
                if t is None or t.color != color:
                    out.append(sq)
        return out

KNIGHT = Stepper([(2,1),(2,-1),(-2,1),(-2,-1),(1,2),(1,-2),(-1,2),(-1,-2)])
KING   = Stepper([(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)])
```

The knight's `candidates` doesn't care whether squares in between are occupied, because it jumps; the loop doesn't scan along a line.

### The pawn: its own class

A pawn is irregular: it moves forward but captures diagonally, moves two squares only from its home rank, and promotes at the far end. It earns its own class:

```python
class PawnMover(Mover):
    def candidates(self, board, src, color):
        d = color.value                                  # +1 for white (up), -1 for black
        out = []
        one = (src[0] + d, src[1])
        if Board.inside(one) and board.at(one) is None:
            out.append(one)
            home = 1 if color == Color.WHITE else 6
            two = (src[0] + 2*d, src[1])
            if src[0] == home and board.at(two) is None:
                out.append(two)
        for dc in (-1, 1):                               # diagonal captures
            sq = (src[0] + d, src[1] + dc)
            if Board.inside(sq):
                t = board.at(sq)
                if t is not None and t.color != color:
                    out.append(sq)
        return out
```

(En passant and promotion are handled in step 6.)

### A lookup, not a class tree

Where do these movers live? Not as `Knight(Piece)`, `Rook(Piece)` subclasses with data and behaviour mixed together. Our `Piece` is a tiny immutable record; **behaviour is looked up by kind**:

```python
MOVERS = {
    Kind.PAWN: PawnMover(), Kind.KNIGHT: KNIGHT, Kind.BISHOP: BISHOP,
    Kind.ROOK: ROOK, Kind.QUEEN: QUEEN, Kind.KING: KING,
}

def candidates(board, src):
    piece = board.at(src)
    return MOVERS[piece.kind].candidates(board, src, piece.color)
```

This keeps `Piece` shared and hashable, makes it easy to add a variant (a fairy piece), and avoids the "which class owns the square?" problem from step 2. The `changes` line says `+ Piece subclasses`; in practice the polymorphism is on the movers.

### Trace: a rook in the open

Board: a white rook on d4 = (3, 3), a white pawn on d6 = (5, 3), a black pawn on g4 = (3, 6), nothing else nearby.

```
UP (1,0):    (4,3) empty → add; (5,3) own pawn → stop.            → (4,3)
DOWN (-1,0): (2,3), (1,3), (0,3) empty → all added (edge ends).
RIGHT (0,1): (3,4), (3,5) empty → add; (3,6) enemy → add, stop.   → (3,4),(3,5),(3,6)
LEFT (0,-1): (3,2), (3,1), (3,0) → add all.
```

Candidates: 1 + 3 + 3 + 3 = 10 squares. Notice the captured square is *included* and nothing beyond it.

### Where polymorphism helps, and where it doesn't

The outline's theme: use it for **movement rules** (each kind answers the same question differently, and the list grows if a new piece arrives). It gets in the way for **legality**, which needs to know about the king, the opponent's pieces and history: no single piece knows enough. Pushing "is this move legal?" down into each piece class leads to the circle described in step 4.

### Cost

For each piece, candidate generation is at most 27 squares (a queen in the middle). A whole side has up to 16 pieces: at most ~200 candidates per position. That's cheap for a referee; an engine looks at millions of positions, which is why it uses bitboards.

### Reading the diagram

A fourth box, `Piece`, joins from `board>piece`. **The board holds pieces, and each piece's kind picks a mover.** Say which `Slider` direction list applies to a bishop, and why a queen needs no new loop.

### What an interviewer will push on

*"How do you model different piece movement?"* "A mover per kind that answers one question: which squares could you reach by your own rule, ignoring check. Sliding pieces share one loop over direction lists, steppers share a loop over offsets, and the pawn is special. Behaviour is looked up by kind, so the piece itself stays a tiny shared record."

*"Why not a subclass per piece with a `move` method?"* "I could, and it's reasonable. I prefer a lookup because pieces then have no position or behaviour baked in, and the movers are easy to test alone. The key point is that polymorphism fits movement generation."

> **New words**
> - **Polymorphism:** different classes answering the same call in their own way.
> - **Candidate move:** a move allowed by the piece's own rule, before checking for check.
> - **Slider:** a piece that moves any distance along a direction.
> - **Stepper:** a piece that moves a fixed offset.
> - **Offset:** a (row, column) change from the current square.

### Check yourself

**1. Why can rook, bishop and queen share one class?**
They all slide along directions until blocked and differ only in their direction lists.

**2. Does the knight's candidate generation check squares in between?**
No, a knight jumps, so only the landing square matters.

## 4
### Legality: a candidate is not legal

A pawn can *normally* move forward one square. But what if that pawn is **pinned**, standing between its own king and an enemy rook, so that moving it would leave the king under attack? The pawn's own rule says yes; chess says no. The caption: *"A pinned piece may move by its own rule and still expose the king. Apply the move, test the king, take it back."*

### The rule

A move is **legal** only if, **after making it, your own king is not attacked.** That single sentence covers pins, moving the king into check, and failing to answer a check:

- A **pinned** piece can't move off the line (or the king would be exposed)
- The **king** can't step onto an attacked square
- If you are **in check**, you can only play a move that removes the check (capture the attacker, block, or move the king)

### The "try it" algorithm

Rather than writing a separate rule for each situation, we test the consequence directly:

```python
class Rules:
    def legal_moves(self, board, src) -> list[Square]:
        piece = board.at(src)
        legal = []
        for dst in candidates(board, src):
            captured = board.move(src, dst)                 # 1. apply
            safe = not self.in_check(board, piece.color)    # 2. is my king attacked?
            board.move(dst, src)                            # 3. take it back
            if captured:
                board.put(dst, captured)
            if safe:
                legal.append(dst)
        return legal

    def in_check(self, board, color) -> bool:
        king_sq = next(sq for sq, p in board.items() if p == Piece(Kind.KING, color))
        return self.attacked(board, king_sq, by=Color(-color.value))

    def attacked(self, board, sq, by) -> bool:
        for src, p in board.items():
            if p.color == by and sq in candidates(board, src):
                return True
        return False
```

`attacked` asks every enemy piece, "could you reach this square?", using the same candidate generators. (Pawn attacks differ slightly from pawn moves: they hit diagonals only when a piece is there; a production version adds a dedicated `attacks` method. Say so.)

### Trace: a pinned pawn

```
White king on e1, white pawn on e2, black rook on e8, file e otherwise empty.
Candidate for the pawn: e3, e4 (straight ahead; both are on the e-file, the pin line).
For pawn e2→e3: board after: king e1, pawn e3, rook e8 → the pawn still blocks the file. King safe → LEGAL.
```

Pinned pieces can move *along* the pin line. Now change the case: the rook on e8 and the pawn on e2 *but the pawn wants to capture diagonally* d3 (an enemy piece there):

```
After e2xd3, the e-file is open: rook e8 attacks king e1 → in_check = True → ILLEGAL.
```

The "apply, test, undo" method caught it without a special pin rule.

### The callout: do not make pieces check themselves

*"Pieces that check for check themselves end up calling each other in circles."* Suppose each piece's `legal_moves` asks "would my king be attacked?", and `attacked` asks enemy pieces for *their* `legal_moves`. To know if a rook attacks a square it must ask whether *the rook's own move* is legal, which needs to check whether *its* king is attacked, which asks the other side's pieces for their legal moves... **infinite recursion.** (And in truth, a pinned piece still *gives check*: an attack doesn't need to be legal to threaten a king.)

The fix is the two-level structure we built: **candidates** (cheap, ignore check, per piece) and **legality** (one `Rules` object that filters candidates by trying the move). `attacked` uses *candidates*, never *legal moves*, which ends the circle. This is the answer to "where polymorphism gets in the way": legality is a property of the **whole position**, so it belongs to a rules component that sees the whole board, not to a piece that sees only itself.

### Checkmate and stalemate fall out

```python
def status(self, board, color_to_move) -> str:
    any_move = any(self.legal_moves(board, sq)
                   for sq, p in list(board.items()) if p.color == color_to_move)
    in_check = self.in_check(board, color_to_move)
    if not any_move:
        return "CHECKMATE" if in_check else "STALEMATE"
    return "CHECK" if in_check else "IN_PROGRESS"
```

- No legal move *and* in check → **checkmate**
- No legal move *and* not in check → **stalemate** (a draw)

No new rules needed; they are consequences of legality.

### Cost

`legal_moves` for all pieces: up to ~40 candidates, each requiring an `in_check` scan of up to 16 enemy pieces × ~27 candidates ≈ 40 × 430 = 17,000 steps per position. Fine for a referee, slow for an engine. Optimisations: only re-check king safety if the moved piece could affect it (a pin or the king itself); keep attack maps; use bitboards.

### Reading the diagram

A new box, `Rules`, joins with `game>rules` and `rules>board`. **The rules read and temporarily change the board; the game consults the rules.** The piece box stays beneath the board. Say why the rules component rather than a piece should decide whether the king is exposed.

### What an interviewer will push on

*"How do you find the legal moves?"* "Generate candidates by each piece's own rule, then for each one apply it on the board, test whether my own king is attacked, and take it back. That covers pins, moving into check and answering a check with no special cases."

*"Why not let each piece check legality itself?"* "Legality depends on the whole position, and attack detection would call back into legality, creating circular recursion. Separating cheap candidates from a Rules component that filters them breaks the cycle."

*"How do you detect checkmate?"* "The side to move has no legal moves and its king is attacked. If it's not attacked, that's stalemate."

> **New words**
> - **Legal move:** a candidate that doesn't leave your own king attacked.
> - **Pin:** a piece that can't move off a line without exposing its king.
> - **Attacked square:** a square an enemy piece could capture on.
> - **Apply-test-undo:** try a move, check the result, and revert.
> - **Circular dependency:** A needs B and B needs A.

### Check yourself

**1. Why does `attacked` use candidates and not legal moves?**
Using legal moves would require checking king safety again, producing endless recursion.

**2. How is stalemate distinguished from checkmate?**
Both have no legal moves; checkmate has the king attacked, stalemate does not.

## 5
### History: moves as commands

The caption: *"Store from, to, the captured piece and the changed flags. Undo replays that backwards; a game file is the list."* This is the **command pattern** from the behavioural lesson, applied to chess.

### What a move record needs

To both **apply** a move and **reverse** it, store everything that changed:

```python
@dataclass(frozen=True)
class MoveRecord:
    src: Square
    dst: Square
    piece: Piece                    # what moved (before promotion)
    captured: Piece | None          # what was taken (None if nothing)
    captured_sq: Square | None      # differs from dst for en passant
    promotion: Kind | None
    # state that the move changed, so undo can restore it:
    prev_castling: frozenset[str]
    prev_en_passant: Square | None
    prev_halfmove_clock: int
```

The last three fields are the "changed flags": a move can **change the game's extra state** (castling rights, en passant square, fifty-move counter; step 6 covers them), and undo must put those back too. Without them, undoing a rook move would leave castling rights wrongly lost.

### Making and undoing a move

```python
class Game:
    def __init__(self):
        ...
        self.history: list[MoveRecord] = []

    def play(self, src, dst, promotion=None):
        if dst not in self.rules.legal_moves(self.board, src):
            raise IllegalMove(f"{src}→{dst} is not legal")
        piece = self.board.at(src)
        if piece.color != self.turn:
            raise IllegalMove("not your turn")
        record = self._apply(src, dst, promotion)       # builds a MoveRecord while moving
        self.history.append(record)
        self.turn = Color(-self.turn.value)

    def undo(self):
        record = self.history.pop()
        self._revert(record)
        self.turn = Color(-self.turn.value)
```

`_revert` does the inverse: put the piece back on `src`, restore the captured piece on `captured_sq` (not necessarily `dst`), un-promote, and restore the three saved flags.

### Trace: a capture and its undo

```
Start: white knight f3, black pawn e5. White plays Nxe5 (f3→e5).
record = MoveRecord(src=f3, dst=e5, piece=N, captured=P(black), captured_sq=e5, ...)
board:  knight on e5, f3 empty, black pawn gone.
undo:   knight returns to f3; board.put(e5, black pawn) from record.captured.
```

The board looks as it did before, and `history` is shorter by one.

### Undo for free, plus more

A history of commands gives:

| Feature | How |
|---|---|
| **Undo / redo** | Pop and revert; keep popped records on a redo stack |
| **Game file (PGN)** | Print each record as algebraic notation ("Nxe5") |
| **Replay / load a game** | Apply the list of moves in order to a fresh game |
| **Draw by repetition** | Count how many times each position occurred in the history |
| **Analysis** | Step backwards and forwards through any position |
| **Testing** | A game is just a list; regress with recorded games |

### Position keys for repetition

To detect "the same position three times", compute a **position key** after every move: board contents, side to move, castling rights and en passant square.

```python
def position_key(self) -> tuple:
    return (frozenset(self.board.items()), self.turn, self.castling, self.en_passant)

self.seen[key] = self.seen.get(key, 0) + 1
if self.seen[key] >= 3: result = "DRAW_REPETITION"
```

When undoing a move, **decrement** the count for the key you undo. (Real engines use Zobrist hashing, a fast incremental hash of the position, but a tuple key is fine to explain.)

### Alternative: snapshot per move

Another way to undo: save a **full copy** of the board before each move. It's simple and robust; memory use is tiny for chess (about 32 entries × a few hundred moves). The command-record approach is more elegant and compact; snapshots are easier to get right. Say both; be ready to justify choosing records: "the information is small, and we need the list as a game file anyway".

### Immutability option

Another design: make the whole position **immutable**, and `apply(position, move)` returns a *new* position. Undo is then "go back to the previous object". It's clean for engines (search trees) and removes mutation bugs, at the cost of allocating a new position per move. Mention it as the functional alternative.

### Reading the diagram

A new box, `move history`, joins from the game (`game>hist`). **Every move the game accepts is appended there, and undo reads it backwards.** Say which fields of `MoveRecord` you'd need to restore the position after undoing a castling move.

### What an interviewer will push on

*"How do you implement undo?"* "Each move is stored as a record with source, destination, the captured piece and where it stood, any promotion, and the previous values of castling rights, en passant square and the fifty-move counter. Undo pops the record and applies it backwards. The same list is the game file."

*"How do you detect threefold repetition?"* "I compute a key from the board, side to move, castling rights and en passant square after each move, and count occurrences, decrementing when a move is undone."

> **New words**
> - **Command pattern:** representing an action as an object that can be applied and reversed.
> - **Move record:** the data needed to redo or undo a move.
> - **PGN:** a standard text format for recording chess games.
> - **Position key:** a value identifying a position for repetition checks.
> - **Zobrist hashing:** a fast incremental hash of a chess position.

### Check yourself

**1. Why does a `MoveRecord` store the previous castling rights?**
A move can change them, and undo must restore them exactly.

**2. Why `captured_sq` as well as `dst`?**
In en passant the captured pawn is not on the destination square.

## 6
### Special cases: state beyond the board

Everything so far depended only on where the pieces stand. Several chess rules don't. The caption: *"Castling rights, the en passant square, the fifty-move counter and repeated positions belong to the game state."* Two identical-looking boards can allow different moves, depending on history.

### Why the board alone isn't enough

Take a position with the white king on e1 and rook on h1, f1 and g1 empty. Can White castle? **It depends on whether the king or that rook has ever moved.** A board snapshot can't tell you. So the *game* carries extra state:

```python
class Game:
    def __init__(self):
        self.board = initial_board()
        self.turn = Color.WHITE
        self.castling = frozenset({"K", "Q", "k", "q"})   # who may still castle on which side
        self.en_passant: Square | None = None             # square a pawn skipped over last move
        self.halfmove_clock = 0                           # moves since a capture or pawn move
        self.seen: dict = {}                              # position counts for repetition
```

### Castling

Conditions for White to castle king-side:

1. King and that rook **have never moved** (the right is still in `castling`)
2. Squares **between** them are empty
3. The king is **not in check**
4. The king does **not pass through** or **land on** an attacked square

```python
def castle_moves(self, color):
    moves = []
    row = 0 if color == Color.WHITE else 7
    if ("K" if color == Color.WHITE else "k") in self.castling:
        if self.board.at((row, 5)) is None and self.board.at((row, 6)) is None:
            if not any(self.rules.attacked(self.board, (row, c), by=opponent(color)) for c in (4, 5, 6)):
                moves.append(((row, 4), (row, 6)))        # king moves two squares; rook follows
    # similarly for the queen side with squares (row,1..3) empty and (row,2..4) safe
    return moves
```

When the king moves two squares, `_apply` also moves the rook (h1→f1). The `MoveRecord` notes this so undo can reverse both. **Rights are lost** when the king moves, a rook moves, or a rook is captured on its home square: update `self.castling` in `_apply` and save the old value in the record.

### En passant

If a pawn advances **two squares** from its home rank and lands **beside an enemy pawn**, that enemy pawn may, on the very next move only, capture it as if it had advanced one square. We remember the skipped square:

```python
# in _apply, after moving a pawn two squares:
self.en_passant = (src[0] + d, src[1])      # the square it passed over
# otherwise: self.en_passant = None  (the chance lasts one move)
```

The pawn mover adds a candidate diagonal capture onto `self.en_passant` if set. When played, the **captured pawn is removed from a different square** than the destination (the square beside the mover). That's why `MoveRecord.captured_sq` exists.

Trace: white pawn e2→e4 (two squares), black pawn on d4. `en_passant = e3`. Black plays d4×e3: the black pawn lands on e3, and the white pawn on **e4** is removed. If Black plays something else, the right vanishes.

### Promotion

A pawn reaching the last rank becomes a queen, rook, bishop or knight, chosen by the player:

```python
def play(self, src, dst, promotion=None):
    ...
    if piece.kind == Kind.PAWN and dst[0] in (0, 7):
        if promotion not in (Kind.QUEEN, Kind.ROOK, Kind.BISHOP, Kind.KNIGHT):
            raise IllegalMove("promotion piece required")
```

The record stores `promotion` so that undo turns the piece back into a pawn.

### Draws

| Draw rule | State needed |
|---|---|
| **Stalemate** | Computed from legal moves (step 4) |
| **Fifty-move rule** | `halfmove_clock`: reset to 0 on a capture or pawn move, else +1; at 100 half-moves a player may claim a draw |
| **Threefold repetition** | Position keys counted in `seen` (step 5) |
| **Insufficient material** | King vs king; king and a single minor piece vs king |
| **Agreement** | Players agree: a request that doesn't need rules |

```python
def _check_draws(self):
    if self.halfmove_clock >= 100:                    self.result = "DRAW_50"
    elif max(self.seen.values()) >= 3:                self.result = "DRAW_REPETITION"
    elif self._insufficient_material():               self.result = "DRAW_MATERIAL"
```

### Where this state lives

All of these (castling set, en passant square, clock, repetition counts) are **game state**, not board state. A clean way to bundle them is a small immutable `Position` value: board + turn + castling + en passant + clock. Then a *position key*, a **FEN** string (the standard text description of a position), and a save/load function all work from one object:

```
rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq e3 0 1
board           turn castling ep clock fullmove
```

FEN is worth naming: it is the standard way to write a position as one line, and it carries exactly these extra fields.

### Reading the diagram

The picture is the same as in step 5: `players`, `Game(turn, result)`, `Board`, `Piece`, `move history` and `Rules`. **The extra state hangs off the game box**, which is why the game, not the board, holds turn, castling, en passant and the clock. Say which of these four values changes on every single move.

### What an interviewer will push on

*"What state besides the board does a chess game need?"* "Whose turn it is, castling rights, the en passant target square, the halfmove clock for the fifty-move rule, and position counts for repetition. Two identical boards can allow different moves depending on them."

*"How do you implement en passant?"* "After a two-square pawn advance I record the square it skipped. For the next move only, an enemy pawn may capture onto that square, and the captured pawn is removed from the square beside it. The move record stores that captured square so undo works."

> **New words**
> - **Castling rights:** whether the king and rooks have never moved.
> - **En passant:** a special pawn capture available for one move.
> - **Halfmove clock:** half-moves since the last capture or pawn move.
> - **FEN:** a one-line text description of a chess position.
> - **Promotion:** a pawn reaching the last rank becomes a stronger piece.

### Check yourself

**1. Name two reasons castling can be illegal even if the squares between are empty.**
The king or rook has moved before, or the king is in check or would pass through or land on an attacked square.

**2. How long does the en passant chance last?**
One move only; it is cleared on the next move.

## 7
### Recap: keep the core small

Now the whole design can be viewed at once. The caption: *"Timers, spectators and an AI opponent subscribe to moves or choose them. None of them edits the rules."* A good design is judged by how easily it takes new features **without touching the core**.

### The core, in one picture

```
Game (turn, castling, en passant, clock, result)
 ├─ Board   (square → Piece, single source of truth)
 ├─ MOVERS  (candidates per kind; sliders, steppers, pawn)
 ├─ Rules   (legal_moves by apply-test-undo; in_check; status)
 └─ history (MoveRecord list: undo, PGN, repetition)
```

About 400 lines of Python, no I/O, no threads, no UI. That's the point: the **rules core is pure**, easy to test and to reuse.

### Extensions plug in at the edges

| Feature | How it connects |
|---|---|
| **Clock / timers** | A `Clock` object that listens to "move played" events and publishes "time out"; the game sets `result = "TIMEOUT"` when told |
| **Spectators / live viewers** | Subscribe to moves (observer pattern); each move event carries the `MoveRecord` |
| **AI opponent** | A `Player` interface with `choose_move(game) -> (src, dst)`; the AI reads `legal_moves` and picks; it **chooses** moves but never edits rules |
| **Network play** | A `RemotePlayer` that sends and receives moves; the server authoritative-validates each move with the same `Game` |
| **UI** | Reads the board, calls `legal_moves` to highlight, calls `play` |
| **Opening book / analysis** | Reads positions through the public API |
| **Variants (Chess960, etc.)** | A different `initial_board` and castling rule; the rest unchanged |

```python
class Player(ABC):
    @abstractmethod
    def choose_move(self, game: Game) -> tuple[Square, Square, Kind | None]: ...

def run(game, white: Player, black: Player):
    while game.result is None:
        mover = white if game.turn == Color.WHITE else black
        src, dst, promo = mover.choose_move(game)
        game.play(src, dst, promo)                # the only way a move enters the game
```

Humans, scripted bots, engines and network clients are all `Player`s. **The game accepts moves from any of them through the same checked door**, `play`.

### Where concurrency appears

Single-game logic is single-threaded: moves alternate. Concurrency enters in **many games at once** (a server). Each game is an independent object; protect each with its own lock or run it on a single owner thread, and never share a board between games. For network play, the server validates every move with `legal_moves`: **never trust a client** to say a move is legal.

### The callout: test with perft

*"Offer a test strategy: compare move counts from known positions against published perft numbers."* **Perft** ("performance test") counts all the sequences of legal moves of a given length from a position. The numbers are published and well known, for example from the starting position:

```
depth 1:           20 positions
depth 2:          400
depth 3:        8,902
depth 4:      197,281
depth 5:    4,865,609
```

```python
def perft(game, depth):
    if depth == 0:
        return 1
    total = 0
    for src, piece in list(game.board.items()):
        if piece.color != game.turn:
            continue
        for dst in game.rules.legal_moves(game.board, src):
            for promo in promotion_choices(src, dst, piece):
                game.play(src, dst, promo)
                total += perft(game, depth - 1)
                game.undo()
    return total

assert perft(Game(), 3) == 8902
```

Why it is powerful: a single bug in castling, en passant, pins or promotion makes **some** count wrong, and comparing at several depths and several standard positions (the famous "Kiwipete" position is full of special cases) tells you *which* depth first diverges. It also tests your **undo**, since every branch is played and reverted. A passing perft at depth 4 or 5 on the standard test positions is strong evidence the rules are right.

### Other tests

- **Unit:** each mover on small boards; each special rule in isolation
- **Scenario:** famous short games (Scholar's mate: checkmate in four moves), known stalemates, fool's mate
- **Round trip:** play random legal moves for N turns, undo all, assert the starting position is restored exactly
- **FEN/PGN:** load, play, export, compare

### A tidy summary

```
Pure core: Board (dict) + MOVERS (candidates) + Rules (apply-test-undo) + Game state + MoveRecord history
Edges:     Player (human / AI / network), Clock, Spectators, UI — all call play() and read legal_moves()
Testing:   perft counts, scenario games, play-and-undo round trips
```

### The whole answer, in one minute

> "I scope chess as the referee, moves, legality, check, mate, stalemate, draws and undo, without an engine or network. The board is a map from square to piece and the only record of position, so pieces store no square. Each kind generates candidate moves by its own rule: sliders share a loop over directions, steppers over offsets, and the pawn is special. Candidates aren't legal until the move is applied and my own king is found safe, so a Rules component applies, tests and takes back each one, which also gives pins, check, mate and stalemate without special cases, and avoids pieces calling each other in circles. Moves are stored as records with from, to, captured piece, promotion and the previous flags, so undo, repetition counts and a game file all come from the list. Castling rights, the en passant square and the fifty-move counter live in the game state. Clocks, spectators and an AI player attach at the edges through the same `play` call. To test it I'd compare perft node counts against published numbers."

### Reading the diagram

The finished diagram: `players`, `Game(turn, result)`, `Board`, `Piece`, `move history` and `Rules`. **New features such as clocks and AI would attach to the players box and the game box, not to the rules or board.** Pick two extensions and say which single existing box each connects to.

### What an interviewer will push on

*"How would you add a computer opponent?"* "Behind a Player interface with `choose_move(game)`. The AI reads the legal moves through the public API and picks one; it submits the move through `play` like a human. The rules aren't edited."

*"How do you know your move generator is correct?"* "I'd compare perft counts from known positions at several depths against the published numbers. A bug in any special rule changes some count, and the first depth that disagrees points at the cause. It also exercises undo."

*"How would you scale it to many concurrent games?"* "Each game is an independent object with its own owner thread or lock. The server validates every submitted move with the legal-move generator rather than trusting the client."

> **New words**
> - **Perft:** a test that counts all legal move sequences to a given depth.
> - **Player interface:** an abstraction for anything that can choose a move.
> - **Authoritative server:** the server's validation is the one that counts.
> - **Round trip test:** do and undo, then check you're back where you started.
> - **Variant:** a chess-like game with changed rules, such as Chess960.

### Check yourself

**1. How does an AI opponent connect without changing the rules?**
As a Player that reads legal moves and submits its choice through `play`.

**2. Why is perft such a strong test?**
Any bug in a special rule alters some move count, and comparing with published numbers at each depth shows where it first goes wrong.

**3. From the start position, how many positions are there after two plies (one move each)?**
400.
