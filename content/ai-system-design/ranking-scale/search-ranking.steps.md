## 1
The query states intent, so relevance comes first and personal taste second. A popular but irrelevant result is still a failure here.

## 2
Keyword retrieval handles names and codes; vectors handle differently worded intent. Merge the two sets. Each covers queries the other would miss.

## 3
A simple score cuts thousands to hundreds, then a model with many features orders them within the latency budget. Features such as freshness and quality enter at this stage.

## 4
The top result is clicked partly because it is top. Human judgements anchor the model, and shuffling a little measures the bias. Raw clicks alone would simply reinforce the current order.

## 5
Many queries are new each day, so meaning-based matching must work without click data. Frequent queries are served from cache, saving most of the cost.

## 6
Interleaving mixes two rankers' results and sees which get clicked, needing far less traffic than an A/B test. Also watch how often users rephrase, which signals poor results.

## 7
If a good document is missing, the log shows whether retrieval, filtering or ranking lost it. This turns complaints into specific, fixable stages.
