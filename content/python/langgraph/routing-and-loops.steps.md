## 1
The function `route(state)` returns the name of the next node, for example `"revise"` or `END`. The decision is ordinary code over the state, so it can be tested without a model. Listing the possible targets keeps the graph's drawing accurate.

## 2
A draft node writes, a check node scores, and the route sends it back to draft with the feedback until the score passes. Always bound it with a counter in the state. LangGraph also stops after a recursion limit, 25 steps by default, with an error.

## 3
`Send` creates one run of `work` per item, decided at run time, each with its own input. The results merge through a reducer on a list. It is map and reduce inside a graph. Many items mean many model calls at once, so limit concurrency.
