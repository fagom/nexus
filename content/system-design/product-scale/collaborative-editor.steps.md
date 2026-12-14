## 1
Each client applies its own keystroke at once, without waiting for the server, so two copies diverge for a moment. They must converge afterwards to identical text. Say also what happens offline, since that changes which approach fits.

## 2
Both edits were made against the same version. Applying Bo's positions after Ana's insert without adjustment deletes the wrong character, silently. Every concurrent editing method exists to solve exactly this case.

## 3
A single sequencer per document gives every operation a place in one order. Routing by document ID spreads millions of documents across many servers. If that server is busy, only its documents are affected.

## 4
The acknowledgement means the edit is durable. A new server loads the latest snapshot and replays the operations after it, instead of from the beginning. Without snapshots a long-lived document would take minutes to open.

## 5
With operational transformation the server rewrites Bo's “delete 2” to “delete 3”. CRDTs avoid positions altogether at the cost of metadata per character.

## 6
A paused old owner could still write. The log accepts only the current epoch, so its late writes are refused. This turns a subtle corruption into a visible, harmless error. The new owner takes a higher epoch before accepting any edits.

## 7
Clients keep operations until acknowledged and send them again; IDs let the server ignore ones already applied. The user sees a short pause rather than lost typing.

## 8
Presence changes many times a second and is worthless a moment later. Sending it a few times a second is plenty. Keeping it out of the log also keeps document history readable.
