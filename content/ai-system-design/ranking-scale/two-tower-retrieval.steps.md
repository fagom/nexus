## 1
This stage aims for recall: the good items should be somewhere in the few hundred, in any order. The expensive ranking model then orders only these. Anything it misses can never be shown, so measure recall at this stage.

## 2
Keeping the towers separate allows a nearest neighbour search, at the price of no direct interaction between user and item features. The score is usually a simple dot product of the two vectors.

## 3
Without the correction the model learns to push popular items away, simply because it sees them as negatives so often.

## 4
User and item vectors from different model versions are not comparable, so a half switched system returns nonsense. Keep the previous pair ready for a quick rollback. Version both together and refuse a mismatched pair at startup.

## 5
No single source covers new users, new items and fresh trends. Merge and deduplicate before ranking. Track which source supplied the items users actually engaged with. A source that never wins can be dropped to save latency.

## 6
Title, category and creator give a new item a sensible vector before anyone has interacted with it. Once it has interactions, its own learned signal takes over. Without this, new items would never gather any data.

## 7
Logged data only contains what was shown, so a model that finds genuinely new items can look worse offline. So confirm gains online before trusting offline numbers.
