## 1
A large cluster costs tens of thousands of rupees an hour per few nodes, so every idle percent is money. Fairness between teams matters as much. Teams want guarantees, while the owner wants no card sitting idle.

## 2
A 64 GPU job given 32 does nothing while holding them. Gang scheduling starts it only when all are free. Deadlock of this kind is avoided only by allocating everything at once.

## 3
Reserving a start time for the big job stops it waiting for ever, and short jobs run in the gap without delaying it.

## 4
GPUs communicate constantly during training, and links across racks are slower than within one. The scheduler therefore needs to know which GPUs sit close to each other. A badly placed job can run much slower while costing the same.

## 5
Borrowing beyond quota is allowed, on the understanding that the job can be stopped and resumed from a checkpoint. Frequent checkpoints keep the work lost to preemption small.

## 6
Serving must keep its latency promises, so its capacity is held back and lent only when traffic is low. The borrowed share shrinks automatically as user traffic rises. Publish the schedule, so teams can plan long runs around it.

## 7
Track errors by node, take suspects out, test them and move the job elsewhere without a person waking up. A spare pool lets jobs restart at once while the node is repaired.
