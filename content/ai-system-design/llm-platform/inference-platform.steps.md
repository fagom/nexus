## 1
Without a shared platform, each team reserves its own GPUs, mostly idle. Pooling them needs isolation and fairness. Ask which workloads need answers in seconds and which can wait until morning.

## 2
Capacity is stated as input and output tokens a second at a target time to first token. Limits and billing use the same unit.

## 3
Teams call a name such as `summarise-default`, so the platform can upgrade or reroute the model behind it after evaluation. Every request is attributed to a team, so quotas and bills follow.

## 4
This keeps the batch near full although answers differ greatly in length, and avoids reserving memory for tokens never produced. Admission is limited by free cache blocks rather than a fixed batch size.

## 5
Routing by prompt prefix raises cache hits, but one popular prefix must not overload a single replica, so overflow to others. Prefix caching saves the most for long, fixed system prompts.

## 6
Scaling reacts too slowly if it starts from nothing. Watch the queue of waiting tokens and start early. Smaller and quantised models start faster, which helps with sudden demand.

## 7
Interactive requests can preempt batch ones. The batch job finishes overnight and the hardware stays busy. Without priorities, one large offline job can slow every chat user. Set a deadline on batch jobs so they are not starved for ever.

## 8
A half streamed answer cannot be silently restarted. Decide beforehand what is shed first and tell callers clearly. Health checks should test actual generation, not just that the process is alive.
