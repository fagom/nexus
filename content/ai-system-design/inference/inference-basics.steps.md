## 1
A 2,000 token prompt with a 500 token answer is one large parallel computation followed by 500 small sequential ones. Treating them as the same work leads to bad batching and wrong estimates.

## 2
Time grows with prompt length, so a 100,000 token document can take several seconds before anything appears. Caching an identical prefix skips most of this.

## 3
This cache holds keys and values per layer for each token. It grows with every token, lives in GPU memory and is why long conversations reduce how many users fit.

## 4
Each step reads billions of weights to produce one token, so memory speed sets the pace. At 20 ms a token, a user sees 50 tokens a second and 500 tokens take 10 seconds.

## 5
A batch of 64 may give ten times the total tokens a second of a batch of 1, with each user's tokens arriving more slowly. Fix the latency users accept, then maximise throughput within it.
