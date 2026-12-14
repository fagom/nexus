## 1
Perhaps one payment in a thousand is fraud. The check sits inside the payment, so it must be fast and always return a decision. Because positives are so rare, accuracy is meaningless; judge precision and recall in money.

## 2
“Cards used on this device in the last hour” or “amount against this user's usual” are computed continuously and read in a few milliseconds. The same definitions must be used in training, or the model sees different numbers live.

## 3
A rule blocks a known stolen card instantly and can be added in minutes during an attack. A tree model combines hundreds of weaker signals. Rules are also easy to explain to a customer or a regulator.

## 4
For a ₹500 payment, friction may cost more than the risk; for ₹50,000, ask for a one-time code. Thresholds vary with amount and merchant. Offering a challenge instead of a block recovers most honest customers.

## 5
Analysts review a queue of borderline cases. Their decisions and later chargebacks become training labels, though chargebacks arrive weeks late. Also review a few approved payments at random, or you never learn what was missed. Give analysts the signals behind each score so they decide quickly.

## 6
Never leave payments hanging. Allow small ones, challenge larger ones and raise an alert, and test this fallback regularly. Recording that the fallback was used lets you review those payments later. Alert if the fallback rate rises above its usual level.

## 7
Missed fraud costs the amount plus fees; a false block costs a sale and perhaps a customer. Choose the threshold that minimises the sum. Recompute the threshold as fraud patterns and margins change.

## 8
Run a new model in shadow mode, logging what it would have done. Read the cases where it differs from the current one before switching. Then enable it for a small share first, watching the block rate closely.
