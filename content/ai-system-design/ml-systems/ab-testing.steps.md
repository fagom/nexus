## 1
A model can score better on last month's logs and still lose live, because the logs reflect what the old model showed. A controlled experiment measures the effect on people. Offline metrics are still useful for discarding bad candidates cheaply.

## 2
Hash the user ID with the experiment name into buckets. A user sees one version throughout, and the two groups differ only by chance. Randomising by request would show one person both versions and muddle the result.

## 3
If the change affects search, include only users who searched. Counting everyone dilutes the effect and needs far more traffic to detect it. Attribute outcomes within a fixed window, such as seven days, for both groups.

## 4
Say +1.2% with an interval of −0.3 to +2.7: not yet convincing. To detect smaller effects you need much more data, roughly four times for half the effect. Run at least a full week so weekday and weekend behaviour are both included.

## 5
Checking daily and stopping at the first good day finds wins that are not there. In a marketplace, one group buying stock changes what the other can buy.
