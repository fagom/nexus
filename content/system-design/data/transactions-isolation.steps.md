## 1
Atomicity means a crash halfway leaves no partial change. Isolation has levels, from read committed to serializable, and the default in most databases is not the strongest.

## 2
A report reading a balance twice may see two values at read committed. Snapshot isolation fixes that, yet two transactions can each act on data the other is changing.

## 3
Both checks saw two doctors on call, because neither sees the other's uncommitted change. No row was written by both, so ordinary conflict detection does not notice.

## 4
Serializable aborts one of the two, and the application must retry the whole transaction. Explicit locks are cheaper when you know exactly which rows the decision depends on.

## 5
“Stock never below zero” can be a check constraint. “At least one doctor on call” needs locking or serializable. Writing the rule down tells the next person why.
