## 1
Write the use cases: start a game, move, get a rejection with a reason, detect the end and undo. Saying what is out of scope early keeps the hour on the rules.

## 2
An 8 by 8 array, or a map from square to piece, is the only record of positions. Taking a move back restores two squares. A piece that also stored its square could disagree with the board.

## 3
`Knight.moves(board, sq)` returns fixed jumps; rook, bishop and queen loop along direction vectors until blocked. Capturing is allowed only on an opponent's piece. No central `switch` on piece type is needed.

## 4
Generate candidates, then for each: apply it, ask whether your king is attacked, undo. Checkmate is simply no legal move while in check; stalemate is no legal move otherwise. One routine serves all three questions.

## 5
A `Move` records what changed, including the captured piece, promotion and previous castling rights. Keep a list of them. Replaying from the start reconstructs any position, which also gives save and load.

## 6
The same arrangement of pieces is a different position if castling is no longer allowed. Keep these flags with whose turn it is, and count position hashes for the threefold repetition rule.

## 7
A clock listens for moves and switches sides. A computer player asks the board for legal moves and picks one. If a new feature requires editing piece classes, the boundary is in the wrong place.
