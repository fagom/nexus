## 1
On an 80 GB GPU with 40 GB of weights, under 40 GB remains for cache after overheads. That figure, divided by cache per request, is your concurrency.

## 2
With 80 layers, 8 key-value heads of 128 and 2 byte numbers, that is 2 × 80 × 8 × 128 × 2 = 328 KB a token. A 10,000 token conversation takes over 3 GB.

## 3
The cache grows until the request ends. Cap the maximum context and output, and allocate in blocks so memory is not reserved for tokens never generated. Without a limit, a few very long requests can starve everyone else.

## 4
This is prefix caching. It works only if the beginning is byte for byte the same, so put fixed instructions first and anything changing, such as the time, last.

## 5
Sharing key-value heads across query heads can cut the cache several times. Offloading idle conversations to CPU memory frees room, at the cost of copying back.
