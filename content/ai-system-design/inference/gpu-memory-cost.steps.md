## 1
For example, 50 requests a second with 2,000 input and 400 output tokens means 100,000 input and 20,000 output tokens a second. Separate the two, since they cost the hardware very differently.

## 2
A 70B model in 8 bits needs about 70 GB for weights. At roughly 0.3 MB per token, 100 requests holding 4,000 tokens each add about 120 GB, so several GPUs are needed.

## 3
If one node sustains 4,000 output tokens a second within your latency target, 20,000 needs five. A node at ₹2,000 an hour producing 14 million tokens an hour costs about ₹140 per million.

## 4
Run at perhaps 70% of measured capacity, keep at least one spare and balance on queue depth or cache use rather than request count. Starting a new node takes minutes. Autoscale early on queue growth for this reason.

## 5
Try the cheapest first: shorter prompts and caching, then a smaller model for easy requests, then quantisation. Measure quality at each step, since a saving that hurts answers is not one.
