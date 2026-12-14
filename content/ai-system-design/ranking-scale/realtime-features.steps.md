## 1
Such a count captures intent that a daily batch cannot, but only if training sees the same thing serving does. Decide how stale each value may be before building anything.

## 2
Keep what changes slowly in cheap batch jobs. A stream processor maintains windows for the few values that need it. Both write to the same serving store.

## 3
One is read by key in milliseconds; the other answers what a value was at any past time. The history is what makes correct training sets possible.

## 4
An event counted late in the log but missed live, or zero versus missing, quietly changes what the model learned. Compare served and recomputed values on a sample to catch this.

## 5
This removes the reconstruction problem entirely, at the price of storage and waiting to collect data for a new feature. It is the simplest way to guarantee consistency.

## 6
Test the gain of freshness by experiment; many features are as good an hour old. Every streaming feature is another pipeline to operate.

## 7
A stuck consumer keeps returning yesterday's counts with no error. Monitor age and value distribution. Have a safe default the model knows how to handle.
