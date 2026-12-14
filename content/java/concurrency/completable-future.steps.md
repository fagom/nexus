## 1
A product page needs price (100 ms), stock (150 ms) and reviews (200 ms). Start all three with `supplyAsync(..., pool)` before waiting on any. Pass your own executor: the default common pool is sized for CPU work, and a few blocking calls can fill it and stall unrelated parts of the program.

## 2
Combine them with `thenCombine` or `allOf` followed by `join`. The page takes about 200 ms instead of 450. Calling `join` right after creating each future would run them one after another again, the usual mistake. `thenCompose` is for a second call that needs the first one's result.

## 3
Give reviews a limit and a default: `.orTimeout(300, MILLISECONDS).exceptionally(e -> List.of())`. The page still renders if that service is down. Log and count each fallback, or a dependency can stay broken for weeks unnoticed. Note that a timeout completes the future but does not stop the underlying call.
