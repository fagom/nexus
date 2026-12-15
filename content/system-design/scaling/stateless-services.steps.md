## 1
Nothing errored in the logs; the data was simply in the wrong place.

## 2
Search for anything written to local memory or disk that a later request reads.

## 3
Use it briefly while moving the state out, not as the design.

## 4
The session store now matters greatly, so replicate it and watch its latency.

## 5
Test it by killing a random instance during load.
