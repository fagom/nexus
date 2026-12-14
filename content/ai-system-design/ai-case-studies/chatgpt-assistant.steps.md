## 1
Ten messages a day each is 200 million, about 2,300 a second on average and several times that at peak. Time to the first token matters most to users.

## 2
The history is stored by conversation. Sending all of a long chat each turn is costly, so keep recent turns in full and summarise the rest, keeping the system prompt stable for caching.

## 3
A classifier or rule picks the model. Reusing the computation for an identical prompt prefix saves much of the prefill work, and batching lets one GPU serve dozens of streams.

## 4
A fast model screens the input and the output as it streams. If a chunk violates policy, stop and replace it. Weigh the added delay against the risk.

## 5
A fetched page may contain instructions. Keep tool results marked as data, give tools no access to other users' data and limit what can be sent out. Ask the user to confirm before any action that sends or changes something.

## 6
Write the estimate step by step, then divide by what one replica sustains. The answer justifies routing to smaller models, caching and limits per tier.

## 7
A mobile connection drops and reconnects. Because tokens are buffered under the message ID, the client asks from position 340 and nothing is generated twice.

## 8
Degrade in a planned order: lower limits for free users, a smaller model, a shorter maximum answer and finally a clear “busy” message. Decide the order in advance, so the system can apply it automatically during a spike.
