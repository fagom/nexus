---
title: "Exercise: chess"
level: advanced
minutes: 13
summary: "Six pieces that move differently: made for subclasses. And yet the most important rules aren't in the pieces. An exercise in who's allowed to know what."
outcomes:
  - Keep the position in exactly one place
  - Use polymorphism where it helps
  - Separate possible from allowed moves
  - Take moves back, including castling and en passant
key_points:
  - The board knows who stands where. The pieces don't.
  - A piece knows how it moves. The game knows whether it may.
  - Make the move, check the king, take it back. That's the simplest right check.
  - A stored move contains everything needed to reverse it.
  - Some rules depend on the past, not on the board.
references:
  - {kind: docs, title: "python-chess", url: "https://python-chess.readthedocs.io/en/latest/", source: Niklas Fiekas, minutes: 15, why: "A mature library. Look at how small the interface is: legal_moves, push, pop."}
  - {kind: article, title: "Board Representation", url: "https://www.chessprogramming.org/Board_Representation", source: Chess Programming Wiki, minutes: 15, why: "How real chess programs store the board, up to 64-bit numbers."}
  - {kind: article, title: "Command", url: "https://gameprogrammingpatterns.com/command.html", source: Robert Nystrom, minutes: 20, why: "Moves as objects you can take back."}
interview:
  - q: Why doesn't the piece know its own square?
    level: intermediate
    a: "Because then the same information would be in two places, on the piece and on the board. After each move, both would have to be updated, and at some point one gets forgotten. The question of who stands on e4, which I need all the time, would also be a search through all pieces. So only the board knows it, and when a piece has to calculate its moves, I pass it the square and the board."
  - q: How do you test the move rules?
    level: advanced
    a: "With perft. You count all positions that are reachable in n moves, and compare with known numbers. From the starting position it's 20 after one move, 400 after two and 8,902 after three. If it's wrong, I compare the counts per first move with a trusted library and find the piece that's off. It catches castling and en passant mistakes that nobody would think of writing a test for."
---
Two friends at a tea stall in Kolkata, a chessboard in between. They don't need a rulebook.

But if they had to teach the rules to a machine, they'd notice how many they apply without thinking. The pawn moves straight and captures diagonally. The knight jumps. You can't castle through check. **Which class knows which of these?**

## Who knows where the knight is?

:::compare
title: Two places for the same fact
tabs:
  - label: The piece knows it
    text: |
      `knight.row = 7, knight.col = 6`

      "Who's on f3?" means asking all 32 pieces. And the board knows it as well, so it's written down twice. **After every move, two things have to be right.**
  - label: The board knows it
    text: |
      `board = {"g1": Knight(WHITE), "e1": King(WHITE), …}`

      "Who's on f3?" is one lookup. A move is one entry out and one in. There's nothing that could contradict itself.
:::

So the board holds the position, and a piece is only "white knight", without a place. It can therefore be unchangeable.

## Each piece moves in its own way

Here polymorphism is worth it. The same question to all: **where could you go from here?**

```python
class Piece:
    def __init__(self, color): self.color = color
    def targets(self, board, src): raise NotImplementedError

class Slider(Piece):
    dirs = ()
    def targets(self, board, src):
        for dr, dc in self.dirs:
            r, c = src[0] + dr, src[1] + dc
            while on_board(r, c):
                other = board.at((r, c))
                if other is None:
                    yield (r, c)
                else:
                    if other.color != self.color:
                        yield (r, c)          # capture, then stop
                    break
                r, c = r + dr, c + dc

class Rook(Slider):   dirs = ((1, 0), (-1, 0), (0, 1), (0, -1))
class Bishop(Slider): dirs = ((1, 1), (1, -1), (-1, 1), (-1, -1))
class Queen(Slider):  dirs = Rook.dirs + Bishop.dirs
```

Rook, bishop and queen share one loop and differ in **one line of data**. The knight and king have fixed steps, and the pawn is the special case with rules of its own.

:::quiz
questions:
  - q: "Why is the queen three pieces' worth of rules in one line?"
    options: ["Because it's the strongest", "Because Python can do that", "It isn't, something's missing", "Because it moves like rook and bishop together, and moving is described by directions here"]
    answer: 4
    why: "If the difference lies in data, make data out of it. Another class with its own loop would be a copy."
  - q: "Should there be a class `WhitePawn` and a class `BlackPawn`?"
    options: ["Yes, they move differently", "No, one direction depending on the colour is enough", "Yes, for clarity", "No, pawns don't need a class"]
    answer: 2
    why: "The rule is the same, only the sign is different. `step = 1 if white else -1`."
:::

## Possible isn't allowed

A white bishop stands between its king and a black rook. The bishop's rule says: diagonally, please. Chess says: **no, that would put your own king in check.**

Can the bishop know that? It would have to know where its king is and who's attacking. Then every piece would have to know everything.

:::slides
title: Two questions, two responsible
nodes:
  p: doc 0,1.5 Piece | how do I move?
  g: service 5.6,1.5 Game | is it allowed?
  b: db 11.2,1.5 Board | who's where?
frames:
  - title: "Possible"
    text: "The piece lists where it could go. It doesn't think of the king."
    links: ["p ~> g: 7 squares"]
    hot: [p]
  - title: "Try it"
    text: "For each square, the game simply makes the move on the board."
    links: ["g ~> b: Bishop to d5"]
    hot: [b]
  - title: "Is the king attacked?"
    text: "Can any black piece reach the king's square? The rook can. **So not allowed.**"
    links: ["b ~> g: rook hits e1"]
    hot: [g]
  - title: "Take it back"
    text: "Everything back to how it was, next square. What's left are the allowed moves."
    links: ["g ~> b: undo"]
    hot: [g, b]
:::

```python
def legal_moves(self):
    for src, piece in list(self.board.pieces(self.turn)):
        for dst in list(piece.targets(self.board, src)):
            record = self.board.apply(src, dst)
            if not self.in_check(self.turn):
                yield (src, dst)
            self.board.revert(record)
```

And as a gift: **no** allowed move and in check is **checkmate**. No allowed move and not in check is **stalemate**. Two rules, two lines.

## A move that can be taken back

To reverse "bishop takes on d5", you need to know what stood on d5. So a move record contains **everything that changed**:

```python
@dataclass(frozen=True)
class MoveRecord:
    src: tuple
    dst: tuple
    captured: Piece | None
    captured_at: tuple | None      # differs from dst only for en passant
    old_castling: frozenset        # rights BEFORE the move
    old_en_passant: tuple | None
```

The list of these records is the history. Undo takes the last one off. Replaying a game means going through the list from the beginning.

:::order
prompt: "Undo 'rook a1 takes a8'. What happens?"
items:
  - "Take the last record off the history"
  - "Move the rook from a8 back to a1"
  - "Put the captured piece back on a8"
  - "Restore the old castling rights"
  - "It's the other side's turn again"
why: "The rook on a1 had moved, so White had lost the right to castle on that side. If you forget the fourth point, the position looks right, and three moves later castling is refused."
:::

## What the board can't see

Look at a photo of the board: king on e1, rook on h1, free squares in between. May White castle?

**You can't tell from the photo.** If the king had moved earlier and returned, no.

:::sort
prompt: Is the position enough, or do you need the past?
buckets: [The position is enough, Needs the past]
items:
  - {text: "Is the king in check?", into: The position is enough, why: "Who attacks whom can be seen on the board."}
  - {text: "Castling", into: Needs the past, why: "King and rook must never have moved."}
  - {text: "Capturing en passant", into: Needs the past, why: "Only directly after the other pawn's double step."}
  - {text: "Draw by threefold repetition", into: Needs the past, why: "You have to know which positions there have been."}
  - {text: "Checkmate", into: The position is enough, why: "In check, and no move helps."}
:::

These things don't belong to a piece and not to the board but to the **game**: whose turn, castling rights, en passant square, move counter.

## What's around it

Clock, spectators, computer opponent, saving: none of that may change the rules.

:::diagram
title: The core knows nobody
nodes:
  g: service 6,1.5 Game | legal_moves, push, undo
  c: clock 0,0 Clock
  s: crowd 0,3 Spectators
  a: agent 12,0 Computer
  f: doc 12,3 Game file
links: ["c -> g: time's up", "g ~> s: move made", "a -> g: chooses from legal_moves", "g ~> f: history"]
hot: [g]
caption: "The computer opponent is a player who picks a move from the list. It needs no special rights. If it did, something would be wrong with the interface."
:::

:::note
kind: tip
title: The best test for chess
text: "**Perft:** count how many sequences of moves there are. From the starting position 20 after one move, 400 after two, **8,902** after three. If yours counts 8,901, one rule is wrong. Hardly any other exercise has such a merciless test."
:::

:::video
youtube_id: Mmw-sEUuCNs
title: "Chess Full System Design + LLD | OOP Design + Coding Explained"
channel: codeWithAryan
minutes: 39
why: "A complete run with diagram and code. Compare who knows the position there."
:::

:::think
prompt: |
  A games company wants a platform for several board games: chess, draughts, Reversi. A colleague suggests a base class `BoardGame` with `Piece`, `Board` and `Move`, from which all games inherit. What do you think of it?
answer: |
  I'd be careful. **What do they really have in common?** Two players, one after another, a list of moves, at some point it ends. That's the interface to the outside:

  `legal_moves()`, `play(move)`, `undo()`, `result()`

  Clock, spectators, computer opponent and saving work with these four. **That's where sharing is worth it.**

  And inside? In chess, a piece moves from A to B. In Reversi nothing moves, you place something, and others change colour. In draughts, one turn can capture several pieces. A common `Move(src, dst)` doesn't fit Reversi, and then the special cases begin: `src` is empty, except when…

  So: a small common interface, and inside each game builds itself the way that suits it. If after three finished games there's code that's really the same, I pull it out. **Then I know what's the same. Today I'd be guessing.**
:::
