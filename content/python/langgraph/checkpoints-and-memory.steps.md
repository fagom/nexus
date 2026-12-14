## 1
The thread ID is the key under which state is saved. The same ID continues the conversation; a new one starts fresh. Derive it from your own session and check ownership, because anyone who can pass another user's thread ID could read that history.

## 2
With a checkpointer, the state is written after each step. A failed run can resume from the last good step instead of starting over, and a follow-up message sees earlier turns. `InMemorySaver` is lost on restart; use a database-backed saver in production.

## 3
`get_state` returns the current values and the next node due to run, and `get_state_history` lists earlier checkpoints. You can inspect why an agent did something, or resume from an earlier point. Long-term facts that span threads belong in a store, not in thread state.
