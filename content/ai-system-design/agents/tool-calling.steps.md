## 1
The answer lives in your order database and changes by the minute, so it cannot come from training. A guess that sounds plausible is worse than saying nothing. With a tool, the answer comes from the same source of truth staff use.

## 2
For example `get_order(order_id: string)` with “Look up status and delivery date”. The model returns the name and `{"order_id": "812"}` as structured data. Nothing has happened yet; your code decides whether to execute it.

## 3
The result, “shipped, due Tuesday”, goes back as a tool message and the model writes the sentence. This is two model calls and one API call, so latency and cost add up with every round.

## 4
The model may ask for another customer's order if the user types its number. Check ownership in your code with the session's identity, never one supplied by the model, and show the return before doing it.

## 5
Three clear tools beat fifteen similar ones. Return the five fields needed, not the whole record, and say “order not found, check the ID” so the model can recover.
