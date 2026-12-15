## 1
A layer may have 64 experts and use only a few for each token. Different tokens in one sentence can take different routes. So the model has far more parameters than it uses at any moment.

## 2
All experts must be in memory, so such a model needs many GPUs although each token uses a fraction of the weights. Size hardware by total memory and throughput by the active share.

## 3
Large batches give every expert enough work. At low traffic the same hardware is largely wasted. A dedicated deployment only pays off with steady, high demand.

## 4
Traffic is uneven and shifts with the kind of request, so placement of experts is adjusted from measured load. A capacity limit per expert can also send overflow tokens elsewhere.

## 5
At 300 KB a token, a million token request needs about 300 GB of cache, more than most models' weights. Capping context length per request protects everyone else sharing the machine.

## 6
Separating short and long requests stops one huge context from delaying hundreds of small ones. Each saving needs checking on long documents, where quality losses show first. Apply the cheapest changes first and measure each.

## 7
Failure of one device takes down the whole group, so keep spare groups and load weights quickly. Health checks should replace the whole group, not just the failed device. Route requests away from a group while it restarts.
