## 1
One sequence alone leaves most of the hardware idle, since loading the weights costs the same for one request or sixty. Batching shares that cost, but arrivals are random and one answer may be 10 tokens and the next 2,000.

## 2
With a batch of 8, seven users may finish in two seconds while one essay runs for thirty. New requests queue although most slots are doing nothing, which wastes GPU time and raises waiting time.

## 3
This is continuous batching. After each decode step, finished sequences leave and waiting ones join. It can raise throughput several times over fixed batches, and new requests start sooner.

## 4
Nobody knows an answer's length in advance, so memory is allocated in small blocks as it grows. When blocks run out, the latest request is set aside, and its cache is rebuilt or swapped back later.

## 5
A 30,000 token prompt processed in one go can pause everyone else's output for a second or more. Chunking limits each pause; separate prefill machines remove it but must transfer the cache.
