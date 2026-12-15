## 1
Prefill is limited by computation and decode by memory bandwidth, so mixing them carelessly makes both worse. A scheduler that decides what runs in each step is where most serving gains come from.

## 2
At perhaps half a second for that prompt, every other user sees their stream stop, which shows up in the worst percentiles. One customer pasting a long document should not slow everyone else.

## 3
The chunk size sets the trade: larger finishes new prompts sooner, smaller keeps existing streams smooth. Tune it by measuring time to first token and time per token together. Long prompts then take several steps to start, which is usually acceptable.

## 4
Admitting too many and running out mid-answer forces recomputation, which costs more than waiting at the door. Preempted requests should not be chosen repeatedly, or they never finish.

## 5
Each pool can be sized and tuned for its own bottleneck, provided the network moves the cache quickly. It is worth the complexity mainly at large scale with long prompts.

## 6
A 3,000 token system prompt reused on every request is computed once, then read from cache. Too much affinity creates hot replicas, so cap it by load. Keeping the fixed text first is what makes this reuse possible.

## 7
Raw tokens a second can look excellent while users wait ten seconds. Count only requests that met the target. State the target, for example TTFT under 500 ms at the 99th percentile.
