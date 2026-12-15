## 1
Each device has a valid change and neither saw the other's. The system must decide what the note should contain without losing work. Picking one version by timestamp would erase a paragraph the other person typed, with no error and no trace.

## 2
A phone set five minutes ahead wins every conflict. Even synchronised servers differ by milliseconds, enough to misorder writes made close together. For ordering that matters, use a counter from one authority or a version number checked on write.

## 3
These are Lamport clocks. They give an order consistent with cause and effect, but cannot tell whether two events with different numbers were related.

## 4
`{phone: 2, laptop: 1}` and `{phone: 1, laptop: 2}` are concurrent. The application shows both or merges text. The vector grows with the number of writers.

## 5
For a document in the cloud, the server's sequence is usually enough. Offline-first applications cannot wait for it and need vectors or CRDTs.
