## 1
A billion new links a year is about 30 writes a second, with perhaps 3,000 redirects a second. Storage is modest, around a few hundred gigabytes, so read speed is the focus.

## 2
Each server leases a range such as 5,000 IDs and hands them out without coordination. Base62 of seven characters allows about 3.5 trillion codes. Sequential codes are guessable, so shuffle if that matters.

## 3
The lookup is a single key, ideal for a cache and a key-value store. A 95% hit rate leaves the store with about 150 reads a second.

## 4
A redirect answered at the edge takes a few milliseconds worldwide. With `301` a changed or disabled link may persist in browsers, a real problem for malicious URLs.

## 5
Writing a counter row per click would turn reads into writes. Events in a log are aggregated per minute, and losing a few on a crash is usually acceptable.

## 6
One viral link can be most of your traffic; a local in-process cache absorbs it. Anyone can create a link, so scan targets, limit rates and allow immediate takedown.

## 7
When the cache entry for a popular code expires, coalesce requests so one reads the store. Caching “not found” for a short time stops random codes reaching it.

## 8
Creation goes to one region so codes stay unique; reads are local. A new code may not have replicated yet, so a miss checks home before returning 404.
