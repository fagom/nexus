## 1
The two callers differ in what they can change and tolerate. A partner integrates once and expects years of stability; your app ships weekly over a mobile network. One style rarely suits both.

## 2
A new optional field is safe; renaming one breaks partners silently. Use standard status codes, pagination and idempotency keys for creating orders, and announce deprecations months ahead.

## 3
Three sequential calls at 100 ms is 300 ms before anything renders. Fetching everything each endpoint offers also wastes data on fields the screen never shows.

## 4
The phone makes one call of 100 ms, and the BFF's five internal calls take a few milliseconds each. Protect it with query depth and cost limits, and batch lookups to avoid N+1.

## 5
A protobuf message is often a fraction of the JSON size and parses faster, and the schema generates client code in each language. Field numbers, not names, give compatibility, so never reuse one.
