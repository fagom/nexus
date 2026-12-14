## 1
For example, a puzzle needing several dependent steps leaves no room to check an early guess before the next one builds on it.

## 2
A few thousand hidden tokens can turn a one second answer into thirty, and are billed as output. Many interfaces show only a summary.

## 3
Routing by task type or a small classifier keeps simple lookups cheap. Set a maximum thinking budget so one request cannot run away.

## 4
If the cheap model's code passes the tests, you are done. Only failures pay for the stronger model, which lowers average cost considerably.

## 5
Run both on the same eval set and record accuracy, latency and cost per task. Choose per task type, not once for everything. Revisit the choice when models change, since the gap moves quickly.
