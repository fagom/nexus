## 1
A naive check joins many tables on every request, and each product reimplements it differently. A central service answers one question: may this user do this to this object?

## 2
Each fact is one tuple: object, relation, user or group. Permissions are derived from them, so sharing a folder is a single write rather than one per document.

## 3
Is Bo a viewer directly, or through the folder, or through a group? These run at once. Depth limits and caching of common groups keep it fast.

## 4
Replicas lag by a little. Checking against old data is fine for old content, and dangerous for content created after access was removed.

## 5
The document stores the token from its last write. A replica that has not caught up waits or forwards, so most checks stay local and still correct.

## 6
A company-wide group nested five deep is expensive to walk on every check. The precomputed set must be updated as memberships change, and lags briefly.

## 7
Checking a million documents one by one is impossible, so search narrows first. Request extra results, since some will be filtered out on the final check.

## 8
Every request in every product depends on it, so it needs very high availability, deadlines and protection against one caller's expensive queries. Callers should also cache recent allow decisions briefly, accepting that revocation takes those few seconds longer.
