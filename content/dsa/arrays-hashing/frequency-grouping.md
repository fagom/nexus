## Canonical keys

Two items belong together when some function of them is equal. For anagrams it is the sorted letters or the letter counts. For shifted strings it is the gaps between letters. For points on a line it is the reduced slope. Finding the key is the whole problem.

## Counting

When the alphabet is small and known, use an array of size 26 or 256: it is faster than a map and compares cheaply.

## Top k by frequency

1. Count with a map: O(n).
2. Then either sort by count (O(m log m)), keep a heap of size k (O(m log k)), or use **bucket sort** (O(n)): index buckets by frequency, which is at most n, and read from the highest.

## Staff-level extension

With a stream too large to count exactly, use a Count-Min Sketch or Space-Saving to find approximate heavy hitters in fixed memory.
