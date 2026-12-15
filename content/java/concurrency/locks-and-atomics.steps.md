## 1
If the rule is `reserved <= stock`, then every read and write of both fields must hold the same lock. Guarding the write but not the check lets two threads both see one item left and both take it. For a single counter, `AtomicLong` or `LongAdder` does the job without a lock.

## 2
Thread A locks account 1 and waits for 2, while B holds 2 and waits for 1. Neither can proceed, CPU use drops and requests pile up. A thread dump from `jstack` or `jcmd <pid> Thread.print` shows the two threads BLOCKED and names the locks each holds and wants.

## 3
Lock the lower account ID first, whichever direction the transfer goes. Both threads then ask for account 1 first, one waits and no cycle exists. Where an order is impossible, `tryLock` with a timeout lets a thread give up, release what it holds and retry after a random delay.
