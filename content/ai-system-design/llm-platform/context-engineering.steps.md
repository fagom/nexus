## 1
A 200,000 token window sounds large, yet a few big files and tool results fill it, and you pay for every token again on each turn.

## 2
Models miss details buried in long, irrelevant material. Ten relevant pages often give better answers than a hundred loosely related ones. Put the question near the material it refers to. More context also means a slower, costlier call.

## 3
Put what never changes at the start in the same order every call, and put timestamps and the new question at the end, so the cached prefix survives. Even a changed date at the top breaks the cache for everything after it.

## 4
Keep `src/billing.py` rather than its contents, and let the agent read the function when it needs it. The same applies to documents and query results. This keeps each call small while nothing is truly lost.

## 5
A summary loses detail, so record decisions, files changed and what failed. The full log stays on disk in case something must be looked up. Summarise at natural breaks, such as after a task completes.

## 6
A search that reads forty files returns three relevant lines to the main agent, whose window stays clear for the actual task. Give it a precise question and ask for file paths as evidence.

## 7
Remove a section and run the evals. If nothing changes, it was only costing money. Token counts per section show where to look first. Then cut the largest section that does not earn its place.
