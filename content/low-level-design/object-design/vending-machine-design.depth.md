## Decisions and trade-offs

- **State pattern or transition table.**
- **Take payment then vend,** with refund on failure.
- **Greedy change** works for some coin sets only.

## How it fails

Money taken and nothing dispensed, no exact change available, a button pressed twice, power lost between charging and dispensing.

## In production

Record each step durably so restart can finish or refund, treat hardware calls as able to fail or time out, reconcile cash and stock and report faults remotely.
